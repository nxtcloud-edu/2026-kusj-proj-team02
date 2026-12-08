import json
import unittest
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
        self.load = self.enterContext(patch.object(service.postgres, "list_active_benefits", return_value=self.catalog))
        self.save = self.enterContext(patch.object(service.postgres, "save_profile"))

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
        self.assertEqual(len(done["results"]), 4)
        self.assertFalse(done["saved"])
        self.save.assert_not_called()

    def test_recompute_and_skip(self):
        self.assertEqual(self.step(incomeBracket=10)["question"]["field"], "participatingRegion")
        done = self.step(incomeBracket="unknown", gradeScore="unknown", participatingRegion="unknown")
        self.assertEqual(done["stage"], "results")
        self.assertEqual({b["status"] for b in done["results"]}, {"needs_review", "ineligible"})
        self.load.return_value = []
        self.assertEqual(self.step()["results"], [])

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
