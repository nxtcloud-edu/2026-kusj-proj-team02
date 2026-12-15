import json
import unittest
from unittest.mock import Mock, patch

from dondream_crawler import imports


class ReferenceTests(unittest.TestCase):
    def test_gov_scope_and_source(self):
        item = {"서비스ID": "A1", "서비스명": "청년 지원", "소관기관명": "서울특별시",
                "상세조회URL": "https://www.gov.kr/portal/service/A1"}
        with patch.object(imports.httpx, "get") as get:
            get.return_value.json.return_value = {"totalCount": 1, "data": [item]}
            self.assertEqual(list(imports.fetch("gov24", "fixture", 2)), [item])
            self.assertEqual(get.call_count, 2)
            self.assertNotIn("fixture", get.call_args.kwargs["params"].values())
        self.assertEqual(json.loads(imports.normalize("gov24", item)[6]), ["seoul"])
        self.assertIsNone(imports.normalize("gov24", {**item, "소관기관명": "부산광역시"}))
        self.assertIsNone(imports.normalize("gov24", {**item, "상세조회URL": "https://www.gov.kr.test/portal/"}))

    def test_youth_pages_and_scopes(self):
        item = {"plcyNo": "1", "plcyNm": "청년 정책", "sprvsnInstCdNm": "세종시", "zipCd": "36110,26110"}
        with patch.object(imports.httpx, "get") as get:
            get.side_effect = [Mock(json=lambda: {"result": {"youthPolicyList": [item]}}),
                               Mock(json=lambda: {"result": {"youthPolicyList": []}})]
            self.assertEqual(list(imports.fetch("youth", "fixture", 2)), [item])
            self.assertEqual(get.call_args.kwargs["params"]["pageNum"], 2)
        self.assertEqual(json.loads(imports.normalize("youth", item)[6]), ["sejong"])
        self.assertIsNone(imports.normalize("youth", {**item, "zipCd": ""}))
        self.assertIsNone(imports.normalize("youth", {**item, "plcyNo": "../bad"}))

    @patch.object(imports, "connect_database")
    def test_bokjiro_dedup_and_no_implicit_open_period(self, connect):
        item = {"서비스아이디": "WLF01", "서비스명": "장학금", "소관부처명": "교육부",
                "서비스URL": "https://www.bokjiro.go.kr/ssis-tbu/detail"}
        result = imports.collect("bokjiro", [item, item, {}])
        self.assertEqual(result["accepted"], 1)
        self.assertIsNone(imports.normalize("bokjiro", item)[7])
        connect.return_value.__enter__.return_value.commit.assert_called_once()

    def test_regional_isolation_and_withdrawal(self):
        local = {"servId": "L1", "servNm": "자립", "ctpvNm": "세종특별자치시",
                 "servDtlLink": "https://www.bokjiro.go.kr/ssis-tbu/item"}
        self.assertEqual(json.loads(imports.normalize("local", local)[6]), ["sejong"])
        self.assertIsNone(imports.normalize("local", {**local, "ctpvNm": "경기도"}))
        notice = {"PAN_ID": "1", "PAN_NM": "청년 매입임대", "CNP_CD_NM": "서울특별시",
                  "DTL_URL": "https://apply.lh.or.kr/LH/index.html", "PAN_SS": "접수마감"}
        self.assertTrue(imports.normalize("lh", notice)[-1])
        self.assertIsNone(imports.normalize("lh", {**notice, "PAN_NM": "토지분양"}))

    def test_government_detail_join(self):
        with patch.object(imports.httpx, "get") as get:
            get.side_effect = [Mock(json=lambda: {"totalCount": 2, "data": [{"서비스ID": "A"}, {"서비스ID": "B"}]}),
                               Mock(json=lambda: {"data": [{"서비스ID": "B", "구비서류": "재학증명서"}]})]
            a, b = imports.government("fixture", 1)
            self.assertNotIn("구비서류", a)
            self.assertEqual(b["구비서류"], "재학증명서")

    @patch.object(imports.httpx, "get")
    def test_welfare_limit_keeps_list(self, get):
        listing = """<wantedList><resultCode>0</resultCode><totalCount>2</totalCount>
        <servList><servId>A</servId><servNm>청년</servNm></servList>
        <servList><servId>B</servId><servNm>월세</servNm></servList></wantedList>"""
        request = imports.httpx.Request("GET", "https://apis.data.go.kr/")
        get.side_effect = [imports.httpx.Response(200, content=listing.encode(), request=request),
                           imports.httpx.Response(429, request=request)]
        self.assertEqual([r["servId"] for r in imports.fetch("central", "fixture", 1)], ["A", "B"])
        self.assertEqual(get.call_count, 2)

    @patch.object(imports.httpx, "get")
    def test_lh_departments(self, get):
        get.return_value.json.return_value = [{"dsSch": []}, {"dsList": [{"ALL_CNT": "1"}]}]
        self.assertEqual(len(list(imports.fetch("lh", "fixture", 2))), 2)
        self.assertEqual([call.kwargs["params"]["CNP_CD"] for call in get.call_args_list], ["11", "36"])

    def test_deadline_does_not_assume_unknown_is_open(self):
        base = {"서비스ID": "A1", "서비스명": "청년 지원", "소관기관명": "서울특별시",
                "상세조회URL": "https://plus.gov.kr/portal/service/A1"}
        for label, expected in [("2026.01.26~2026.12.18", "2026-12-18"), ("사업별 상이", "None")]:
            self.assertEqual(str(imports.normalize("gov24", {**base, "신청기한": label})[-2]), expected)
