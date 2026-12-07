import csv
import json
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from dondream_api.main import create_app
from dondream_api.services import recommendations as service

TESTS = Path(__file__).parent
CATALOG = json.loads((TESTS.parents[2] / "apps/web/src/domain/benefits/catalog.json").read_text())
TODAY = date(2026, 12, 7)
BASE = dict(age=23, studentStatus="enrolled", citizenship="KR", incomeBracket=4, gradeScore=88,
            participatingRegion=True, housing="separateRent", ownsHome=False)
MATCHES = {"등록금": "national-scholarship-1", "근로": "national-work-study", "교통": "k-pass"}


class RankingTests(unittest.TestCase):
    def setUp(self):
        self.catalog = self.enterContext(patch.object(service, "load_catalog", return_value=CATALOG))
        self.embed = self.enterContext(patch.object(service, "embed_query", side_effect=lambda q: q))
        self.search = self.enterContext(patch.object(service.postgres, "semantic_search", side_effect=lambda q: [
            {"benefitSlug": MATCHES[q], "score": 0.93}, {"benefitSlug": MATCHES[q], "score": 0.54}
        ]))

    def test_golden_profiles(self):
        with (TESTS / "fixtures/ranking.csv").open() as f:
            cases = list(csv.DictReader(f))
        self.assertGreaterEqual(len(cases), 20)
        for c in cases:
            with self.subTest(case=c):
                profile = dict(BASE, age=int(c["age"]), studentStatus=c["student"], citizenship=c["citizenship"],
                               participatingRegion={"true": True, "false": False, "unknown": "unknown"}[c["region"]])
                for field, key in [("incomeBracket", "income"), ("gradeScore", "grade")]:
                    profile[field] = int(c[key]) if c[key].isdigit() else "unknown"
                response = service.recommend_benefits(profile, c["query"], None, date.fromisoformat(c["date"]))
                results = response["results"]
                self.assertEqual(results[0]["id"], c["first"])
                target = next(row for row in results if row["id"] == c["target"])
                self.assertEqual(target["status"], c["status"])
                if c["query"]:
                    hit = next(row for row in results if row["id"] == MATCHES[c["query"]])
                    self.assertEqual(hit["scoreBreakdown"]["semantic"], 37.2)

    def test_filter_sort_reset_and_tie_order(self):
        profile = dict(BASE, participatingRegion=False)
        client = TestClient(create_app())
        def post(**view):
            return client.post("/api/recommend", json={"profile": profile, **view}).json()
        filters = dict(provider="한국장학재단", status="needs_review", periodState="open", category="장학금")
        with patch.object(service, "date") as clock:
            clock.today.return_value = TODAY
            for mode in ("recommended", "verified", "deadline"):
                response = post(sort=mode, filters=filters)
                self.assertEqual((response["count"], response["totalCount"], response["filters"]), (1, 4, filters))
            self.assertEqual(post(filters={"category": "없음"})["count"], 0)
            self.assertEqual(post(filters={})["count"], 4)
            self.assertEqual(client.post("/api/recommend", json={"profile": profile, "sort": "bad"}).status_code, 422)
            question = client.post("/api/recommend/step", json={
                "profile": {k: BASE[k] for k in ("age", "citizenship", "studentStatus")}, "filters": filters})
            self.assertEqual(question.json()["question"]["field"], "incomeBracket")
        self.catalog.return_value = [dict(CATALOG[2], id=slug) for slug in ("z", "a")]
        rows = service.recommend_benefits(BASE, "", None, TODAY)["results"]
        self.assertEqual([r["id"] for r in rows], ["a", "z"])

    def test_sort_modes_choose_different_first_results(self):
        def program(slug, end, verified):
            return dict(CATALOG[2], id=slug, verifiedAt=verified,
                        period={"type": "range", "start": "2026-11-01", "end": end})
        self.catalog.return_value = [program("earliest", "2026-12-08", "2026-11-01"),
                                     program("freshest", "2026-12-25", "2026-12-07"),
                                     program("semantic", "2026-12-20", "2026-11-30")]
        self.search.side_effect = None
        self.search.return_value = [{"benefitSlug": "semantic", "score": 0.9}]
        for mode, first in [("recommended", "semantic"), ("deadline", "earliest"), ("verified", "freshest")]:
            rows = service.recommend_benefits(BASE, "교통", None, TODAY, sort=mode)["results"]
            self.assertEqual(rows[0]["id"], first)
            for row in rows:
                self.assertAlmostEqual(row["recommendationScore"], sum(row["scoreBreakdown"].values()), places=2)

    def test_failed_and_empty_search(self):
        baseline = service.recommend_benefits(BASE, " ", None, TODAY)
        self.embed.assert_not_called()
        self.search.side_effect = RuntimeError("unavailable")
        failure = service.recommend_benefits(BASE, "교통", None, TODAY)
        self.assertEqual(failure["results"], baseline["results"])
        self.assertEqual(failure["searchStatus"], "unavailable")
        self.search.side_effect = None
        self.search.return_value = []
        empty = service.recommend_benefits(BASE, "교통", None, TODAY)
        self.assertEqual(empty["searchStatus"], "empty")
        self.assertEqual(empty["results"][0]["scoreBreakdown"]["semantic"], 0)

    def test_explanation_uses_server_decision(self):
        with patch("dondream_api.api.routes.invoke_explainer", return_value={"explanation": "ok"}) as invoke:
            response = TestClient(create_app()).post("/api/ai/explain", json={
                "profile": dict(BASE, age=18), "results": [{"id": "k-pass", "status": "eligible"}],
                "evidence": [{"excerpt": "client text"}]})
            self.assertEqual(response.status_code, 200)
            payload, = invoke.call_args.args
            self.assertEqual(payload["results"][0]["status"], "ineligible")
            self.assertIn("scoreBreakdown", payload["results"][0])
            self.assertEqual(payload["evidence"], [])
            self.assertNotIn("profile", payload)
