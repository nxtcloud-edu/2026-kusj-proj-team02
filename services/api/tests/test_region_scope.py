import unittest

from dondream_api.services.recommendations import catalog_for_scope
from dondream_api.services.region_scope import detect_region_scope, resolve_region_scope


class RegionScopeTests(unittest.TestCase):
    def test_detects_supported_cities_only_when_the_question_names_them(self):
        self.assertEqual(detect_region_scope("서울에서 받을 수 있는 월세 지원"), "seoul")
        self.assertEqual(detect_region_scope("세종특별자치시 청년 혜택"), "sejong")
        self.assertIsNone(detect_region_scope("월세 지원을 알려줘"))

    def test_explicit_national_or_comparison_scope(self):
        self.assertEqual(detect_region_scope("전국에서 받을 수 있는 장학금"), "national")
        self.assertEqual(detect_region_scope("서울과 세종 혜택을 비교해줘"), "both")

    def test_new_question_overrides_previous_scope_and_omission_keeps_it(self):
        self.assertEqual(resolve_region_scope(message="세종 주거 지원", current="seoul"), "sejong")
        self.assertEqual(resolve_region_scope(message="다른 지원도 알려줘", current="seoul"), "seoul")
        self.assertEqual(resolve_region_scope(query="교통비", current=None), "national")

    def test_catalog_filter_defaults_to_national_and_supports_each_scope(self):
        catalog = [
            {"id": "national", "regions": ["national"]},
            {"id": "seoul", "regions": ["seoul"]},
            {"id": "sejong", "regions": ["sejong"]},
        ]
        self.assertEqual([row["id"] for row in catalog_for_scope(catalog, "national")], ["national"])
        self.assertEqual([row["id"] for row in catalog_for_scope(catalog, "seoul")], ["national", "seoul"])
        self.assertEqual([row["id"] for row in catalog_for_scope(catalog, "sejong")], ["national", "sejong"])
        self.assertEqual([row["id"] for row in catalog_for_scope(catalog, "both")], ["national", "seoul", "sejong"])


if __name__ == "__main__":
    unittest.main()
