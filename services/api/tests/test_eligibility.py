import unittest
from datetime import date
from dondream_api.domain.eligibility import evaluate


BENEFIT = {
    "id": "test", "name": "test", "period": {"type": "always"}, "manualChecks": [],
    "rules": [{"field": "age", "op": "gte", "value": 19, "label": "만 19세 이상"}],
}


class RuleTests(unittest.TestCase):
    def test_pass(self):
        self.assertEqual(evaluate(BENEFIT, {"age": 23}, date(2026, 12, 6))["status"], "eligible")

    def test_unknown(self):
        self.assertEqual(evaluate(BENEFIT, {"age": "unknown"}, date(2026, 12, 6))["status"], "needs_review")

    def test_fail(self):
        self.assertEqual(evaluate(BENEFIT, {"age": 18}, date(2026, 12, 6))["status"], "ineligible")


if __name__ == "__main__":
    unittest.main()
