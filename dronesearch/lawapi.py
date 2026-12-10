"""국가법령정보 공동활용 Open API로 드론 관련 법령 조문을 검색한다.

사용하려면 open.law.go.kr 에서 신청해 받은 OC 값(보통 가입 이메일의 @ 앞부분)을
환경변수 LAW_OC 에 넣고, 신청 화면에 이 PC의 공인 IP(또는 도메인)를 등록해야 한다.
OC가 없으면 이 모듈은 조용히 건너뛴다.
"""
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .catalog import expand_terms, normalize
from .models import Result

API_BASE = "https://www.law.go.kr/DRF"
CACHE_DIR = Path(__file__).resolve().parent.parent / ".cache"
CACHE_TTL = 7 * 24 * 3600  # 법령 원문은 7일 동안 다시 받지 않는다

# 무인멀티콥터 자격·법규 공부에 필요한 법령
TARGET_LAWS = [
    "항공안전법",
    "항공안전법 시행령",
    "항공안전법 시행규칙",
    "드론 활용의 촉진 및 기반조성에 관한 법률",
]


class LawApiError(Exception):
    pass


def get_oc():
    return os.environ.get("LAW_OC", "").strip()


def _get_json(endpoint, params, timeout=20):
    url = f"{API_BASE}/{endpoint}?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "drone-search/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            text = resp.read().decode("utf-8", errors="replace")
    except urllib.error.URLError as e:
        raise LawApiError(f"법령 API 연결 실패: {e}") from e
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise LawApiError("법령 API가 JSON이 아닌 응답을 보냈습니다: " + text[:200]) from e
    if isinstance(data, dict) and "result" in data and "msg" in data:
        raise LawApiError(f"법령 API 오류: {data['result']} {data['msg']}")
    return data


def _as_list(x):
    if x is None:
        return []
    return x if isinstance(x, list) else [x]


def find_mst(oc, law_name):
    """법령 이름으로 법령일련번호(MST)를 찾는다."""
    data = _get_json("lawSearch.do", {"OC": oc, "target": "law", "type": "JSON", "query": law_name})
    laws = _as_list(data.get("LawSearch", {}).get("law"))
    want = normalize(law_name)
    for law in laws:
        if normalize(law.get("법령명한글", "")) == want:
            return law.get("법령일련번호")
    return laws[0].get("법령일련번호") if laws else None


def _cache_path(law_name):
    return CACHE_DIR / (re.sub(r"\s+", "_", law_name) + ".json")


def load_law(oc, law_name, refresh=False):
    path = _cache_path(law_name)
    if not refresh and path.exists() and time.time() - path.stat().st_mtime < CACHE_TTL:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    mst = find_mst(oc, law_name)
    if not mst:
        raise LawApiError(f"'{law_name}'을(를) 법령 목록에서 찾지 못했습니다.")
    data = _get_json("lawService.do", {"OC": oc, "target": "law", "type": "JSON", "MST": mst})
    CACHE_DIR.mkdir(exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    return data


def _flatten(node):
    """조문 안의 항·호·목 내용을 모두 이어 붙인다(응답 구조가 조금 달라도 동작)."""
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(v, str) and k.endswith("내용"):
                out.append(v)
            elif isinstance(v, (dict, list)):
                out.extend(_flatten(v))
    elif isinstance(node, list):
        for item in node:
            out.extend(_flatten(item))
    return out


def iter_articles(law_json):
    law = law_json.get("법령", law_json)
    name = law.get("기본정보", {}).get("법령명_한글", "")
    for art in _as_list(law.get("조문", {}).get("조문단위")):
        if art.get("조문여부") and art.get("조문여부") != "조문":
            continue  # 장·절 제목(전문)은 건너뜀
        no = str(art.get("조문번호", "")).strip()
        branch = str(art.get("조문가지번호", "") or "").strip()
        label = f"제{no}조" + (f"의{branch}" if branch and branch != "0" else "")
        text = re.sub(r"\s+", " ", " ".join(_flatten(art))).strip()
        yield name, label, art.get("조문제목", ""), text


def _snippet(text, terms, width=90):
    low = text.lower()
    for t in terms:
        i = low.find(t)
        if i >= 0:
            start = max(0, i - width // 3)
            s = text[start:start + width]
            return ("…" if start else "") + s + ("…" if start + width < len(text) else "")
    return text[:width] + ("…" if len(text) > width else "")


def search_articles(query, law_jsons):
    """law_jsons: {법령이름: lawService JSON}. 모든 검색어(동의어 포함)가 들어간 조문을 찾는다."""
    groups = expand_terms(query)
    if not groups:
        return []
    results = []
    for law_name, data in law_jsons.items():
        for name, label, title, text in iter_articles(data):
            name = name or law_name
            hay = normalize(title + text)
            score, hit_terms = 0.0, []
            for group in groups:
                hits = [t for t in group if t in hay]
                if not hits:
                    break
                score += 1 + (2 if any(t in normalize(title) for t in hits) else 0)
                hit_terms.extend(hits)
            else:
                url = f"https://www.law.go.kr/법령/{normalize(name)}/{label}"
                summary = _snippet(text, [h for h in hit_terms])
                results.append(Result(f"{name} {label} ({title})" if title else f"{name} {label}",
                                      url, "국가법령정보센터 Open API", "법령", summary,
                                      score=score, origin="law-api"))
    seen, unique = set(), []
    for r in sorted(results, key=lambda r: r.score, reverse=True):
        if r.url not in seen:
            seen.add(r.url)
            unique.append(r)
    return unique


def search(query, limit=10, refresh=False):
    """OC가 있으면 대상 법령을 받아(캐시) 조문 검색. 반환: (결과, 경고메시지 목록)"""
    oc = get_oc()
    if not oc:
        return [], ["법령 API: LAW_OC 환경변수가 없어 조문 검색을 건너뜁니다 (README 참고)."]
    laws, warnings = {}, []
    for name in TARGET_LAWS:
        try:
            laws[name] = load_law(oc, name, refresh=refresh)
        except LawApiError as e:
            warnings.append(str(e))
            if "사용자" in str(e) or "검증" in str(e):
                break  # 인증 문제면 나머지도 실패하므로 중단
    return search_articles(query, laws)[:limit], warnings
