"""내장 공공 출처 목록(data/sources.json)에서 키워드로 찾기."""
import json
import re
from pathlib import Path
from urllib.parse import quote

from .models import Result

DATA_FILE = Path(__file__).parent / "data" / "sources.json"

# 같은 뜻으로 쓰이는 말 묶음: 하나로 검색하면 나머지도 함께 찾는다.
SYNONYMS = [
    {"드론", "무인멀티콥터", "멀티콥터", "무인비행장치", "초경량비행장치", "무인동력비행장치"},
    {"자격증", "자격", "조종자 증명", "조종자증명", "면허"},
    {"필기", "학과시험", "이론시험"},
    {"기출", "기출문제", "문제", "시험"},
    {"승인", "비행승인", "허가"},
    {"준수사항", "금지행위", "금지"},
    {"기상", "항공기상", "날씨"},
    {"법", "법령", "법규", "항공법규"},
]


def normalize(text: str) -> str:
    return re.sub(r"\s+", "", text or "").lower()


def expand_terms(query: str):
    """검색어를 단어로 나누고 동의어를 붙인다. [[원래단어, 동의어...], ...]"""
    groups = []
    for word in query.split():
        w = normalize(word)
        if not w:
            continue
        group = {w}
        for syn in SYNONYMS:
            if w in {normalize(s) for s in syn}:
                group |= {normalize(s) for s in syn}
        groups.append(group)
    return groups


def load_sources():
    with open(DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


def _score(entry, groups):
    title = normalize(entry["title"])
    kws = [normalize(k) for k in entry.get("keywords", [])]
    body = normalize(entry.get("summary", "")) + normalize(entry.get("source", ""))
    total = 0.0
    for group in groups:
        best = 0.0
        for term in group:
            s = 0.0
            if term in title:
                s += 3
            if any(term == k for k in kws):
                s += 2.5
            elif any(term in k or k in term for k in kws if len(k) >= 2):
                s += 1.5
            if term in body:
                s += 1
            best = max(best, s)
        if best == 0:
            return 0.0  # 모든 단어가 어딘가에는 걸려야 한다(AND)
        total += best
    return total


def search(query: str, category: str | None = None):
    groups = expand_terms(query)
    if not groups:
        return []
    results = []
    for e in load_sources():
        if category and e["category"] != category:
            continue
        s = _score(e, groups)
        if s > 0:
            results.append(Result(e["title"], e["url"], e["source"], e["category"],
                                  e["summary"], score=s, origin="catalog"))
    results.sort(key=lambda r: r.score, reverse=True)
    return results


TOPICS_FILE = Path(__file__).parent / "data" / "topics.json"


def related_topics(query: str, limit: int = 2):
    """검색어와 관련된 정보 카드(data/topics.json). 단어 중 하나만 맞아도 후보가 되고,
    더 많은 단어가 맞을수록 앞에 온다."""
    groups = expand_terms(query)
    if not groups:
        return []
    with open(TOPICS_FILE, encoding="utf-8") as f:
        topics = json.load(f)
    scored = []
    for t in topics:
        title = normalize(t["topic"])
        kws = [normalize(k) for k in t.get("keywords", [])]
        total, matched = 0.0, 0
        for group in groups:
            best = 0.0
            for term in group:
                s = 0.0
                if term in title:
                    s += 3
                if term in kws:
                    s += 2.5
                elif any(term in k or k in term for k in kws if len(k) >= 2):
                    s += 1
                best = max(best, s)
            if best:
                matched += 1
                total += best
        if matched:
            scored.append((matched, total, t))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [t for _, _, t in scored[:limit]]


def more_links(query: str):
    """어떤 키워드든 더 찾아볼 수 있는 공식 검색 링크."""
    q = quote(query)
    return [
        Result(f"국가법령정보센터에서 '{query}' 검색", f"https://www.law.go.kr/LSW/lsSc.do?query={q}",
               "국가법령정보센터", "법령", "법률·시행령·시행규칙·고시 원문 검색", origin="link"),
        Result("생활법령정보 '드론' 전체 목차",
               "https://www.easylaw.go.kr/CSP/CnpClsMain.laf?csmSeq=1814",
               "법제처 찾기쉬운 생활법령정보", "이론",
               f"'{query}'와 관련된 항목을 쉬운 말 법령 안내 목차에서 찾아보기", origin="link"),
    ]
