from datetime import date
import unittest

from dondream_api.services import counseling, scholarships, recommendations, official_search
from dondream_api.domain.conversation import ChatState


class Regression(unittest.TestCase):
    def test_citation_is_atomic(self):
        records = {"s1":dict(name="A장학금",status="마감",benefit="10만 원"),
                   "s2":dict(name="B장학금",status="접수 중",benefit="50만 원")}
        for text in ["A장학금은 접수 중이에요.", "A장학금은 50만 원을 지원해요."]:
            for ids in [["s1","s2"],["s2"]]:
                with self.subTest(text=text,ids=ids), self.assertRaises(ValueError):
                    counseling.validate(dict(paragraphs=[dict(text=text,sourceIds=ids)]),records,None)

    def test_no_school_substring(self):
        row = dict(title="대학교 장학생",posted=date.today(),attachments=[],id="ku-1",
                   url="https://sejong.korea.ac.kr/",checked=True,changed=None)
        self.assertEqual(scholarships.recommend("우리 학교에서 내 학과와 학년에 맞는 혜택",
                         ChatState(),data=({},{"ku-1":row})),[])

    def test_no_disposal(self):
        row = dict(name="디지털 저장매체 파기서비스",url="https://www.gov.kr/test",
                   source="gov24",code="456",summary="노트북 파기")
        self.assertFalse(official_search.format_rows([row],"노트북","national",None,True,3)["results"])

    def test_exclusion_before_selection(self):
        data = [dict(id="k-pass",name="K-패스",category="교통",summary="교통비"),
                dict(id="seoul-climate",name="기후동행카드",category="교통",summary="교통비")]
        self.assertEqual([r['id'] for r in recommendations.candidates(data,"K-패스 말고 다른 교통비")],["seoul-climate"])

    def test_public_period(self):
        stamp=date(2026,12,14)
        for raw,expected in [("20260101~20261231","open"),("2027.01.01~2027.02.01","upcoming"),
                             ("2026.01.01~2026.11.30","closed"),("상시신청","open"),
                             ("접수기관 별 상이",None),("20261299~20270102",None),("",None)]:
            with self.subTest(raw=raw):
                self.assertEqual(official_search.period_state(raw,stamp),expected)

    def test_provider_limit_skips_next_request(self):
        from unittest.mock import patch,Mock
        from io import BytesIO
        from dondream_api.services import ai_explanation
        from dondream_api.domain.conversation import ChatRequest
        with patch.object(ai_explanation,"_backoff_until",0), patch.object(
            ai_explanation,"get_settings", return_value=Mock(ai_lambda_name="local",aws_region="us-east-1")
        ), patch.object(ai_explanation.boto3,"client") as client:
            invoke=client.return_value.invoke
            invoke.return_value=dict(Payload=BytesIO(b'{"failure":"rate_limit","retryAfter":7200}'))
            req=ChatRequest(state=ChatState(explore="school"),message="장학금")
            for _ in range(2):
                t=counseling.answer_turn(req)
                self.assertEqual(t["failure"],"rate_limit")
                self.assertGreater(t["retryAfter"],7100)
                self.assertNotIn("scholarships",t)
            self.assertEqual(invoke.call_count,1)

    def test_department_year_and_track_evidence(self):
        from dondream_api.services.search import personal_results
        row = dict(id="env-6",posted=date.today(),title="학과 연구 장학금",url="https://sejong.korea.ac.kr/",
                   attachments=[],checked=True,changed=None, fields={"target":{"quote":"심화전공 3학년만 신청 가능","source":"body"}})
        def cards(level,track=None):
            return personal_results(ChatState(education=dict(majorName="환경시스템공학과",yearLevel=level,majorTrack=track)),[],{"env-6":row})
        self.assertEqual(cards(2),[])
        self.assertTrue(cards(3)[0]["needsTrack"])
        self.assertNotIn("needsTrack",cards(3,"심화전공")[0])

    def test_profile_year_cannot_authorize_other_numbers(self):
        def message(text):
            return {"paragraphs":[{"text":text,"sourceIds":[]}]}
        counseling.validate(message("2학년 조건에 직접 일치하는 공고를 확인하지 못했어요."),{},None,year_level=2)
        for text in ("2학년 이상만 신청해요.","2학년 조건이라 2만 원이에요.","3학년 학생에게 안내해요."):
            with self.assertRaises(ValueError):
                counseling.validate(message(text),{},None,year_level=2)
