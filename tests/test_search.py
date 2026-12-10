"""python -m unittest discover tests"""
import os
import unittest
from unittest import mock

from dronesearch import catalog, lawapi
from dronesearch.search import search_all

# lawService.do JSON 응답을 흉내 낸 가짜 데이터 (실제 조문 내용 아님)
FAKE_LAW = {"법령": {"기본정보": {"법령명_한글": "항공안전법"}, "조문": {"조문단위": [
    {"조문번호": "10", "조문여부": "전문", "조문내용": "제10장 초경량비행장치"},
    {"조문번호": "127", "조문여부": "조문", "조문제목": "초경량비행장치 비행승인",
     "조문내용": "제127조(초경량비행장치 비행승인)", "항": [{"항내용": "① 비행제한공역에서 비행하려는 사람은 승인을 받아야 한다."}]},
    {"조문번호": "131", "조문가지번호": "2", "조문여부": "조문", "조문제목": "테스트",
     "항": {"항내용": "① 야간비행 관련 가짜 문장", "호": [{"호내용": "1. 무인멀티콥터 가짜 호"}]}},
]}}}


class CatalogTest(unittest.TestCase):
    def test_finds_flight_approval(self):
        titles = [r.title for r in catalog.search("비행승인")]
        self.assertTrue(any("제127조" in t for t in titles))

    def test_synonym_and_category(self):
        res = catalog.search("자격증", "기출")
        self.assertTrue(res and all(r.category == "기출" for r in res))

    def test_and_semantics(self):
        self.assertEqual(catalog.search("비행승인 존재하지않는말"), [])


class RelatedTopicsTest(unittest.TestCase):
    def test_related_for_flight_approval(self):
        topics = catalog.related_topics("비행승인")
        self.assertEqual(topics[0]["topic"], "비행승인")

    def test_related_in_search_all(self):
        with mock.patch.dict(os.environ, {"LAW_OC": ""}):
            out = search_all("야간비행")
        names = [out["summary"]["topic"]] + [t["topic"] for t in out["related"]]
        self.assertTrue(any("준수사항" in n or "특별비행" in n for n in names))
        self.assertNotIn(out["summary"]["topic"], [t["topic"] for t in out["related"]])

    def test_summary_counts_and_fallback(self):
        with mock.patch.dict(os.environ, {"LAW_OC": ""}):
            out = search_all("비행승인")
            empty = search_all("존재하지않는말")
        self.assertEqual(out["summary"]["topic"], "비행승인")
        self.assertIn(f"검색 대상 {len(out['results'])}건", out["summary"]["count_text"])
        self.assertTrue(empty["summary"]["text"])

    def test_no_related_for_unknown(self):
        self.assertEqual(catalog.related_topics("존재하지않는말"), [])


class LawApiTest(unittest.TestCase):
    def test_article_search(self):
        res = lawapi.search_articles("비행승인", {"항공안전법": FAKE_LAW})
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0].url, "https://www.law.go.kr/법령/항공안전법/제127조")

    def test_branch_article_and_nested(self):
        res = lawapi.search_articles("드론 야간비행", {"항공안전법": FAKE_LAW})
        self.assertEqual(res[0].title, "항공안전법 제131조의2 (테스트)")

    def test_no_oc_skips(self):
        with mock.patch.dict(os.environ, {"LAW_OC": ""}):
            res, warns = lawapi.search("비행승인")
        self.assertEqual(res, [])
        self.assertTrue(warns)

    def test_search_all_with_fake_api(self):
        with mock.patch.dict(os.environ, {"LAW_OC": "dummy"}), \
             mock.patch.object(lawapi, "load_law", return_value=FAKE_LAW):
            out = search_all("비행승인")
        self.assertEqual(out["results"][0].origin, "law-api")
        self.assertTrue(any(r.origin == "catalog" for r in out["results"]))


if __name__ == "__main__":
    unittest.main()
