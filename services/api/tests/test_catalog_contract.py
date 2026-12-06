import json
import unittest
from datetime import date
from pathlib import Path

from dondream_api.api.schemas import BenefitRecord, Profile
from dondream_api.domain.eligibility import evaluate


CATALOG = Path(__file__).resolve().parents[3] / "apps/web/src/domain/benefits/catalog.json"


class CatalogContractTests(unittest.TestCase):
    def test_web_catalog_matches_api_schema_and_rule_engine(self):
        benefits = json.loads(CATALOG.read_text(encoding="utf-8"))
        profile = Profile(
            studentStatus="enrolled",
            age=23,
            citizenship="KR",
            incomeBracket=4,
            gradeScore=88,
            housing="separateRent",
            ownsHome=False,
            participatingRegion=True,
        ).model_dump()

        validated = [BenefitRecord.model_validate(item).model_dump() for item in benefits]
        results = [evaluate(benefit, profile, date(2026, 12, 6)) for benefit in validated]

        self.assertEqual(len(results), 4)
        self.assertTrue(all(result["status"] in {"eligible", "needs_review", "ineligible"} for result in results))


if __name__ == "__main__":
    unittest.main()
