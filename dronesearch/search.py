"""모든 검색 출처를 합쳐 결과를 돌려준다."""
from . import catalog, lawapi


def search_all(query, category=None, limit=20, use_law_api=True, refresh=False):
    query = (query or "").strip()
    if not query:
        return {"query": query, "results": [], "links": [], "warnings": ["검색어를 입력하세요."]}
    results = catalog.search(query, category)
    warnings = []
    if use_law_api and category in (None, "법령"):
        law_results, warnings = lawapi.search(query, limit=max(5, limit // 2), refresh=refresh)
        results = law_results + results  # 실제 조문을 먼저 보여준다
    return {
        "query": query,
        "results": results[:limit],
        "links": catalog.more_links(query),
        "warnings": warnings,
    }
