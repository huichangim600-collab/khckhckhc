"""명령줄 실행: python -m dronesearch "검색어" [--cat 법령] [--json] | --web"""
import argparse
import json
import sys

from .models import CATEGORIES
from .search import search_all


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except AttributeError:
            pass

    p = argparse.ArgumentParser(prog="dronesearch",
                                description="초경량비행장치 무인멀티콥터(드론) 자격·법령·시험 자료 검색")
    p.add_argument("query", nargs="*", help="검색어 (예: 비행승인, 야간비행, 4종 자격)")
    p.add_argument("--cat", choices=CATEGORIES, help="분류만 보기: 이론 / 법령 / 기출")
    p.add_argument("-n", "--limit", type=int, default=20, help="최대 결과 수 (기본 20)")
    p.add_argument("--json", action="store_true", help="JSON으로 출력")
    p.add_argument("--no-law-api", action="store_true", help="법령 Open API 사용 안 함")
    p.add_argument("--refresh", action="store_true", help="법령 원문 캐시를 새로 받기")
    p.add_argument("--web", action="store_true", help="웹 화면 실행")
    p.add_argument("--port", type=int, default=8765, help="웹 화면 포트 (기본 8765)")
    a = p.parse_args(argv)

    if a.web:
        from .web import serve
        serve(a.port)
        return 0
    if not a.query:
        p.print_help()
        return 1

    out = search_all(" ".join(a.query), a.cat, a.limit, not a.no_law_api, a.refresh)
    if a.json:
        print(json.dumps({**out,
                          "results": [r.to_dict() for r in out["results"]],
                          "links": [r.to_dict() for r in out["links"]]},
                         ensure_ascii=False, indent=2))
        return 0

    for w in out["warnings"]:
        print(f"[알림] {w}", file=sys.stderr)
    line = "=" * 60
    s = out["summary"]
    print(f"\n{line}\n① 검색 내용 요약 — '{out['query']}'\n{line}")
    if s["topic"]:
        print(f"■ {s['topic']}")
    print(f"  {s['text']}")
    for pt in s["points"]:
        print(f"   - {pt}")
    if s["refs"]:
        print(f"  근거: {', '.join(s['refs'])}")
    if s["check"]:
        print(f"  확인 필요: {s['check']}")
    print(f"  {s['count_text']}" + (f" · 가장 관련 높은 자료: {s['top']}" if s["top"] else ""))
    if s["related"]:
        print(f"  관련 검색어: {', '.join(s['related'])}")

    print(f"\n{line}\n② 검색 대상 ({len(out['results'])}건)\n{line}\n")
    for i, r in enumerate(out["results"], 1):
        print(f"{i:2}. [{r.category}] {r.title}")
        print(f"    출처: {r.source}")
        if r.url:
            print(f"    URL : {r.url}")
        print(f"    요약: {r.summary}\n")
    if not out["results"]:
        print("내장 목록에서 찾지 못했습니다. 아래 공식 검색 링크를 이용해 보세요.\n")
    print(f"{line}\n③ 검색 대상 관련\n{line}")
    if not out["related"]:
        print("\n  더 이어지는 관련 주제가 없습니다. 위 요약의 관련 검색어로 검색해 보세요.")
    if out["related"]:
        for t in out["related"]:
            print(f"\n■ {t['topic']}")
            print(f"  {t['explanation']}")
            for pt in t.get("points", []):
                print(f"   - {pt}")
            if t.get("refs"):
                print(f"  근거: {', '.join(t['refs'])}")
            if t.get("check"):
                print(f"  확인 필요: {t['check']}")
            if t.get("related"):
                print(f"  관련 검색어: {', '.join(t['related'])}")
        print()
    print("더 찾아보기:")
    for r in out["links"]:
        print(f"  - {r.title}: {r.url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
