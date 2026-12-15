import unittest
from unittest.mock import patch
from dondream_api.services import official_search as lookup


class OfficialSearchTests(unittest.TestCase):
    @patch.object(lookup, 'imported_references', return_value=[])
    @patch.object(lookup.httpx, 'get')
    @patch.object(lookup, 'get_settings')
    def test_only_reviewable_links_and_selected_scope(self, settings, get, imported):
        settings.return_value.data_go_kr_service_key = 'fixture'
        item = {"서비스명": "청년 교육비", "소관기관명": "서울특별시", "상세조회URL": "https://www.gov.kr/portal/rcvfvrSvc/dtlEx/1", "서비스ID": "1"}
        get.return_value.json.return_value = {"data": [
            item, item, {**item, "서비스ID": "2", "상세조회URL": "https://www.gov.kr.example.test/portal/1"},
            {**item, "서비스ID": "3", "소관기관명": "세종특별자치시"}]}
        self.assertEqual(len(lookup.official_search('청년', 'seoul')['results']), 1)
        self.assertEqual(lookup.official_search('청년', 'national')['status'], 'empty')
        get.reset_mock()
        self.assertFalse(lookup.official_search('사용자 문장', 'both')['results'])
        get.assert_not_called()
        get.side_effect = lookup.httpx.ReadTimeout('test')
        self.assertEqual(lookup.official_search('청년', 'seoul')['status'], 'unavailable')

    @patch.object(lookup.httpx, "get")
    @patch.object(lookup, "imported_references")
    def test_stored_references_without_live_key(self, records, get):
        item = {"name": "대학생 장학금", "provider": "교육부", "source": "bokjiro",
                "url": "https://www.bokjiro.go.kr/ssis-tbu/detail"}
        records.return_value = [item, item, {**item, "url": "https://invalid.test/", "name": "잘못된 출처"}]
        self.assertEqual(lookup.official_search("장학금", "both")["results"], [item])
        get.assert_not_called()

    def test_new_target_cancels_partial_check(self):
        self.assertIsNone(lookup.precheck("149200005023", "변경된 조건", {"age": 22}))
        self.assertIn("불일치", lookup.precheck("149200005023", "만 34세이하 청년", {"age": 35}))

    @patch.object(lookup.httpx, "get")
    @patch.object(lookup, "imported_references", side_effect=RuntimeError)
    def test_no_external_chat_search(self, records, get):
        self.assertEqual(lookup.official_search("면접", "national", local_only=True)["results"], [])
        get.assert_not_called()
