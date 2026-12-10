"""모든 검색 출처를 합쳐 결과를 돌려준다.

화면 순서: ① 검색 내용 요약 → ② 검색 대상(결과 목록) → ③ 검색 대상 관련(관련 정보 카드)
"""
from collections import Counter

from . import catalog, lawapi
from .models import CATEGORIES


def build_summary(query, results, topics):
    """검색어를 한눈에 정리한 요약. 가장 잘 맞는 관련 정보 카드가 있으면 그것을 중심으로,
    없으면 검색 결과 상위 자료로 만든다."""
    counts = Counter(r.category for r in results)
    count_text = ", ".join(f"{c} {counts[c]}건" for c in CATEGORIES if counts[c]) or "0건"
    summary = {
        "query": query,
        "counts": {c: counts[c] for c in CATEGORIES},
        "count_text": f"검색 대상 {len(results)}건 ({count_text})",
        "top": results[0].title if results else "",
        "topic": "", "text": "", "points": [], "refs": [], "check": "", "related": [],
    }
    if topics:
        t = topics[0]
        summary.update(topic=t["topic"], text=t["explanation"], points=t.get("points", []),
                       refs=t.get("refs", []), check=t.get("check", ""),
                       related=t.get("related", []))
    elif results:
        summary.update(text=results[0].summary,
                       points=[f"[{r.category}] {r.title}" for r in results[:3]])
    else:
        summary["text"] = "관련 자료를 찾지 못했습니다. 다른 낱말로 검색하거나 아래 공식 검색 링크를 이용해 보세요."
    return summary


def search_all(query, category=None, limit=20, use_law_api=True, refresh=False):
    query = (query or "").strip()
    if not query:
        return {"query": query, "summary": None, "results": [], "related": [], "links": [],
                "warnings": ["검색어를 입력하세요."]}
    results = catalog.search(query, category)
    warnings = []
    if use_law_api and category in (None, "법령"):
        law_results, warnings = lawapi.search(query, limit=max(5, limit // 2), refresh=refresh)
        results = law_results + results  # 실제 조문을 먼저 보여준다
    results = results[:limit]
    topics = catalog.related_topics(query, limit=3)
    return {
        "query": query,
        "summary": build_summary(query, results, topics),  # ① 맨 위 요약 (가장 잘 맞는 카드 사용)
        "results": results,                                 # ② 검색 대상
        "related": topics[1:],                              # ③ 검색 대상 관련 (요약에 쓴 카드 제외)
        "links": catalog.more_links(query),
        "warnings": warnings,
    }
