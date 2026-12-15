import json
import unittest
from datetime import date
from pathlib import Path

from dondream_api.domain.eligibility import evaluate


BENEFIT = {
    "id": "test", "name": "test", "period": {"type": "always"}, "manualChecks": [],
    "rules": [{"field": "age", "op": "gte", "value": 19, "label": "만 19세 이상"}],
}

PARITY_FIXTURE = Path(__file__).resolve().parents[3] / "apps/web/src/domain/eligibility/eligibility-parity.json"
CATALOG_FIXTURE = Path(__file__).resolve().parents[3] / "apps/web/src/domain/benefits/catalog.json"


class RuleTests(unittest.TestCase):
    def test_pass(self):
        self.assertEqual(evaluate(BENEFIT, {"age": 23}, date(2026, 12, 6))["status"], "eligible")

    def test_unknown(self):
        self.assertEqual(evaluate(BENEFIT, {"age": "unknown"}, date(2026, 12, 6))["status"], "needs_review")

    def test_fail(self):
        self.assertEqual(evaluate(BENEFIT, {"age": 18}, date(2026, 12, 6))["status"], "ineligible")

    def test_empty_rules_require_manual_review(self):
        result = evaluate({**BENEFIT, "rules": []}, {"age": 23}, date(2026, 12, 6))
        self.assertEqual(result["status"], "needs_review")
        self.assertEqual(result["reasons"], [{"tone": "pending", "text": "등록된 판정 기준 확인 필요"}])

    def test_server_matches_offline_parity_fixture(self):
        catalog = {benefit["id"]: benefit for benefit in json.loads(CATALOG_FIXTURE.read_text(encoding="utf-8"))}
        fixture = json.loads(PARITY_FIXTURE.read_text(encoding="utf-8"))

        for case in fixture["resultCases"]:
            with self.subTest(case=case["name"]):
                as_of = date.fromisoformat(case["asOf"])
                for benefit_id, expected in case["expected"].items():
                    actual = evaluate(catalog[benefit_id], case["profile"], as_of)
                    projection = {
                        "status": actual["status"],
                        "periodState": actual["periodState"],
                    }
                    if "reasons" in expected:
                        projection["reasons"] = actual["reasons"]
                    self.assertEqual(projection, expected, msg=f"{case['name']} / {benefit_id}")


if __name__ == "__main__":
    unittest.main()
