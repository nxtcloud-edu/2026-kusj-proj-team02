import json
import unittest
from copy import deepcopy
from datetime import date
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from dondream_api.main import create_app
from dondream_api.services import recommendations as service

CATALOG = Path(__file__).resolve().parents[3] / "apps/web/src/domain/benefits/catalog.json"
PARITY_FIXTURE = Path(__file__).resolve().parents[3] / "apps/web/src/domain/eligibility/eligibility-parity.json"
BASIC = {"age": 23, "studentStatus": "enrolled", "citizenship": "KR"}
TODAY = date(2026, 12, 7)


class ConversationTests(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads(CATALOG.read_text())
        self.load = self.enterContext(patch.object(service.mysql, "list_active_benefits", return_value=self.catalog))

    def step(self, **answers):
        return service.conversation_step({**BASIC, **answers}, "", TODAY)

    def test_dedup_then_results(self):
        first = self.step()
        self.assertEqual(first, self.step())
        self.assertEqual(first["question"]["field"], "incomeBracket")
        self.assertEqual(first["question"]["benefitCount"], 2)
        self.assertNotIn("results", first)
        self.assertEqual(self.step(incomeBracket=4)["question"]["field"], "gradeScore")
        self.assertEqual(self.step(incomeBracket=4, gradeScore=88)["question"]["field"], "participatingRegion")
        done = self.step(incomeBracket=4, gradeScore=88, participatingRegion=True)
        self.assertEqual(done["stage"], "results")
        self.assertEqual(len(done["results"]), 6)
        self.assertFalse(done["saved"])

    def test_recompute_and_skip(self):
        self.assertEqual(self.step(incomeBracket=10)["question"]["field"], "participatingRegion")
        done = self.step(incomeBracket="unknown", gradeScore="unknown", participatingRegion="unknown")
        self.assertEqual(done["stage"], "results")
        self.assertEqual({b["status"] for b in done["results"]}, {"needs_review", "ineligible"})
        self.load.return_value = []
        self.assertEqual(self.step()["results"], [])

    def test_region_scope_filters_recommendations_and_onboarding_questions(self):
        national = deepcopy(self.catalog[0])
        national["regions"] = ["national"]
        seoul_only = deepcopy(self.catalog[0])
        seoul_only["id"] = "seoul-income-support"
        seoul_only["regions"] = ["seoul"]
        seoul_only["rules"] = [{"field": "incomeBracket", "op": "lte", "value": 5, "label": "서울 거주"}]
        sejong_only = deepcopy(self.catalog[0])
        sejong_only["id"] = "sejong-income-support"
        sejong_only["regions"] = ["sejong"]
        sejong_only["rules"] = [{"field": "housing", "op": "eq", "value": "separateRent", "label": "세종 거주"}]
        catalog = [national, seoul_only, sejong_only]

        seoul = service.recommend_benefits(BASIC, "", TODAY, catalog=catalog, region_scope="seoul")
        sejong = service.recommend_benefits(BASIC, "", TODAY, catalog=catalog, region_scope="sejong")
        unknown = service.recommend_benefits(BASIC, "", TODAY, catalog=catalog, region_scope="national")
        self.assertEqual({row["id"] for row in seoul["results"]}, {national["id"], seoul_only["id"]})
        self.assertEqual({row["id"] for row in sejong["results"]}, {national["id"], sejong_only["id"]})
        self.assertEqual({row["id"] for row in unknown["results"]}, {national["id"]})

        seoul_questions = service.conversation_questions(BASIC, TODAY, catalog=catalog, region_scope="seoul")
        sejong_questions = service.conversation_questions(BASIC, TODAY, catalog=catalog, region_scope="sejong")
        self.assertEqual([(item["field"], item["benefitCount"]) for item in seoul_questions], [("incomeBracket", 2)])
        self.assertEqual([(item["field"], item["benefitCount"]) for item in sejong_questions],
                         [("incomeBracket", 1), ("housing", 1)])

    def test_http_missing_unknown_false_and_errors(self):
        clock = self.enterContext(patch.object(service, "date"))
        clock.today.return_value = TODAY
        with TestClient(create_app()) as client:
            def post(profile):
                return client.post("/api/recommend/step", json={"profile": profile})
            self.assertEqual(post({}).status_code, 422)
            self.assertEqual(post({**BASIC, "incomeBracket": 11}).status_code, 422)
            self.assertEqual(post(BASIC).json()["stage"], "question")
            done = post({**BASIC, "incomeBracket": "unknown", "gradeScore": 88,
                         "participatingRegion": False}).json()
            self.assertEqual(done["stage"], "results")
            self.assertEqual(next(x for x in done["results"] if x["name"] == "K-패스")["status"], "ineligible")
            self.load.side_effect = RuntimeError("db down")
            self.assertEqual(post(BASIC).status_code, 503)

    @patch("dondream_api.services.conversation.invoke_explainer", side_effect=lambda payload, **_: {
        "paragraphs":[{"text":"어떤 혜택이 궁금하세요?", "sourceIds":[r["id"] for r in payload["context"]["records"]]}]})
    def test_onboard_asks_for_interest_before_calculating_optional_conditions(self, _model):
        with TestClient(create_app()) as client:
            response = client.post("/api/chat", json={"action": "onboard", "state": {"profile": BASIC}})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["question"]["field"], "query")
            self.assertFalse(response.json()["state"]["queryConfirmed"])
            sejong = client.post("/api/chat", json={"action": "onboard", "state": {
                "profile": BASIC, "query": "세종 청년 월세", "queryConfirmed": True,
            }}).json()
            self.assertEqual(sejong["state"]["regionScope"], "sejong")
            self.assertNotIn("residenceRegion", sejong["state"]["profile"])

    def test_server_matches_offline_question_parity_fixture(self):
        fixture = json.loads(PARITY_FIXTURE.read_text(encoding="utf-8"))
        for case in fixture["questionCases"]:
            with self.subTest(case=case["name"]):
                actual = service.conversation_step(
                    case["profile"], "", date.fromisoformat(case["asOf"]), catalog=self.catalog,
                )
                expected = case["expected"]
                self.assertEqual(actual["stage"], expected["stage"])
                if expected["stage"] == "question":
                    self.assertEqual(actual["question"]["field"], expected["field"])
                    self.assertEqual(actual["question"]["benefitCount"], expected["benefitCount"])
                    self.assertEqual(actual["question"]["canSkip"], expected["canSkip"])


if __name__ == "__main__":
    unittest.main()
