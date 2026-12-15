from datetime import datetime, date
from unittest import TestCase
from unittest.mock import patch

from dondream_api.domain.conversation import ChatState
from dondream_api.services.scholarships import make_card, forecast, campus_turn


class CampusTests(TestCase):
    def setUp(self):
        self.today = datetime(2026, 12, 13)
        self.rows = {"ku-"+str(y): dict(id="ku-"+str(y), posted=date(y, 3, d), title="봄", url=str(y), prior_hash=None,
                                  checked=self.today, changed=self.today, attachments=[])
                     for y, d in [(2026, 25), (2025, 31), (2024, 29)]}
        self.program = dict(id="work", name="근로", ids=list(self.rows), category="교내", tags=["근로"],
                            pattern="봄", summary="근로 지원", check="기관 확인")
        self.state = ChatState(explore="school")

    def test_dates(self):
        card = make_card(self.program, self.rows, self.today)
        self.assertEqual(card["estimate"]["center"], "2027-03-29")
        self.assertEqual(card["estimate"]["confidence"], "높음")
        self.assertFalse(card["events"])
        rows = list(self.rows.values())
        self.assertIsNone(forecast([rows[0], rows[0]], self.today.date()))
        rows[2]["posted"] = date(2024, 6, 1)
        self.assertIsNone(forecast(rows, self.today.date()))

    def test_changed_or_new_notice_invalidates_verified_guide(self):
        self.program.update(start="2026-12-01T00:00", end="2027-01-07T18:00", apply="official")
        card = make_card(self.program, self.rows, self.today)
        self.assertIsNone(card["estimate"])
        self.assertEqual(card["status"], "접수 중")
        self.rows["ku-2026"]["prior_hash"] = "old"
        changed = make_card(self.program, self.rows, self.today)
        self.assertFalse(changed["events"])
        self.assertIsNone(changed["apply"])
        self.rows["ku-2026"]["prior_hash"] = None
        self.program["ids"] = ["ku-2025", "ku-2024"]
        new = make_card(self.program, self.rows, self.today)
        self.assertFalse(new["verified"])
        self.assertEqual(new["status"], "확인 필요")
        self.assertIsNone(new["estimate"])

    def test_bad_input(self):
        for message in ("-1학년", "12학년", "1.5학년", "백분위 101", "백분위 -10", "평점 3.9"):
            self.assertEqual(campus_turn(self.state, message, "message")["kind"], "message")
            self.assertIsNone(self.state.education.yearLevel)
            self.assertIsNone(self.state.profile.gradeScore)

    def test_only_search_terms_from_model_and_focused_followup(self):
        def model(*args, **kwargs):
            return {"intent":{"action":"discover", "query":"근로", "profile":{"age":18}, "reply":"합격 확정"}}
        with patch("dondream_api.services.scholarships.load", return_value=([self.program], self.rows)):
            turn = campus_turn(self.state, "일하고 싶어", "message", model)
            self.assertIsNone(self.state.profile.age)
            self.assertNotIn("합격", turn["message"])
            self.assertIn("근로", self.state.query)
            follow = campus_turn(self.state, "작년에는 언제?", "message")
            self.assertIn("2025-03-31", follow["message"])
            self.assertEqual(follow["scholarships"][0]["reasons"], turn["scholarships"][0]["reasons"])
            self.assertIsNone(campus_turn(self.state, "K-패스가 뭐야?", "message"))
            self.assertEqual(self.state.explore, "public")
            self.assertIsNone(self.state.schoolIds)

    @patch("dondream_api.services.conversation.official_search")
    @patch("dondream_api.services.conversation.load_catalog")
    def test_no_public_read_before_consent(self, public_catalog, public_search):
        from dondream_api.domain.conversation import ChatRequest
        from dondream_api.services.conversation import chat
        self.program.update(end="2020-01-01T17:00", forecast=False)
        with patch("dondream_api.services.scholarships.load", return_value=([self.program],self.rows)):
            first = chat(ChatRequest(state=self.state,message="교내 근로"))
            self.assertEqual(first["state"]["offer"], "public")
            for message in ["학교 장학금만 볼게요", "정부 공고는 찾아보지 마", "관심에 추가하지 마"]:
                result = chat(ChatRequest(state=first["state"], message=message))
                self.assertEqual(result["state"]["explore"], "school")
                self.assertNotIn("watchIds",result)
            public_catalog.assert_not_called()
            public_search.assert_not_called()
            public_search.return_value = {"status":"empty","results":[]}
            result = chat(ChatRequest(state=first["state"],message="응 찾아줘"))
            public_search.assert_called_once()
            self.assertEqual(result["state"]["explore"], "public")

    def test_untrusted_intent_cannot_select_public_or_save(self):
        def model(*args, **kwargs):
            return {"intent":{"action":"discover","query":"정부 장학금","reply":"관심에 추가했어요"}}
        with patch("dondream_api.services.scholarships.load", return_value=([self.program],self.rows)):
            result = campus_turn(self.state, "어떤 게 있나", "message", model)
            self.assertEqual(result["state"]["explore"], "school")
            self.assertNotIn("watchIds", result)
            self.assertNotIn("추가했어요", result["message"])

    def test_typed_education_rejects_out_of_range(self):
        from pydantic import ValidationError
        for year in (0,5,8):
            with self.assertRaises(ValidationError):
                ChatState(education={"yearLevel":year})

    def test_model_timeout_preserves_school_context(self):
        def timeout(*args,**kwargs):
            raise TimeoutError
        with patch("dondream_api.services.scholarships.load", return_value=([self.program],self.rows)):
            campus_turn(self.state,"국가근로","message")
            before = self.state.model_dump()
            result = campus_turn(self.state,"그런 건 어떻게 하지", "message", timeout)
            self.assertEqual(result["kind"],"fallback")
            self.assertEqual(result["failure"],"provider")
            self.assertEqual(before,self.state.model_dump())
