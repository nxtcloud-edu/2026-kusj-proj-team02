import unittest
from unittest.mock import patch

from dondream_api.services import counseling, topics
from dondream_api.domain.conversation import ChatRequest, ChatState, TurnIntent


class ConsultationTests(unittest.TestCase):
    def test_personal_numbers_are_not_rules(self):
        profile = dict(incomeBracket=10, age=22, gradeScore=90)
        def check(text):
            counseling.validate(dict(paragraphs=[dict(text=text, sourceIds=[])]), {}, None, profile=profile)
        check("말씀하신 소득 10구간을 기준으로 살펴봤어요.")
        check("만 22세이고 백분위 90점이라고 하셨네요.")
        for text in ["10구간까지 지원해요.", "10구간 학생만 대상이에요.", "소득 9구간이시군요.",
                     "22세 이상 지원해요.", "10만 원이에요.", "90점 이상이에요."]:
            with self.assertRaises(ValueError, msg=text):
                check(text)

    def test_switch_and_conditions(self):
        state = ChatState(explore="public", activeTopicId="장학금", comparisonIds=["a","b"],lastIntent="compare")
        for question, goal in [("푸른등대 장학금은 뭐야?", "overview"), ("신청 조건이 뭐야?", "eligibility"),
                               ("얼마나 주는데?", "benefit"), ("지금 신청할 수 있어?", "application")]:
            with patch.object(topics, "interpret", return_value=TurnIntent(action=goal)), \
                 patch.object(topics.scholarships, "catalog",return_value=({},{})), \
                 patch.object(topics,"imported_references",return_value=[]):
                turn, relation, _ = topics.resolve(ChatRequest(message=question,state=state))
            state = ChatState.model_validate(turn["state"])
            self.assertIsNone(state.comparisonIds)
            self.assertEqual(state.lastIntent, goal)
            self.assertEqual(state.programName,"푸른등대")
            self.assertTrue(turn["evidence"])

    def test_income_correction(self):
        for message in ["아니 10구간인데 뭐 주냐고","11구간인데 뭐 줘?"]:
            with patch.object(topics,"interpret",return_value=TurnIntent(action="update_profile")), \
                 patch.object(topics.scholarships,"catalog",return_value=({},{})):
                turn,_,_=topics.resolve(ChatRequest(message=message,state=ChatState(explore="school")))
            if message.startswith("11"):
                self.assertEqual(turn["state"]["retryField"],"incomeBracket")
            else:
                self.assertEqual(turn["state"]["profile"]["incomeBracket"],10)
                self.assertEqual(turn["kind"],"results")

    def test_ambiguous_short_answer_preserves_pair(self):
        state = ChatState(explore="public", activeTopicId="장학금", comparisonIds=["a","b"], lastIntent="compare")
        for value in ["나","모름"]:
            turn,relation,_=topics.resolve(ChatRequest(message=value,state=state))
            self.assertEqual(relation,"clarify")
            self.assertEqual(turn["state"]["comparisonIds"], ["a","b"])
            self.assertEqual(turn["state"]["profile"],{})
            self.assertNotIn("official",turn)

    def test_no_borrowing_date_as_income_limit(self):
        with self.assertRaisesRegex(ValueError, "unsupported_number"):
            counseling.validate({"paragraphs":[dict(text="10구간까지 지원해요.",sourceIds=["s1"])]},
                                {"s1":{"period":"2026-10-03"}},None,profile={"incomeBracket":10})

    def test_repeated_overview_rewrites_only_answer(self):
        req = ChatRequest(message="신청 조건이 뭐야?", state=ChatState(programName="푸른등대",explore="school",activeTopicId="장학금"),
                          history=[dict(user="푸른등대가 뭐야?",assistant="기부 장학사업이에요.")])
        model = [dict(paragraphs=[dict(text=text,sourceIds=["s1"])]) for text in
                 ("기부 장학사업이에요.","기부처별로 신청 대상과 조건이 달라요.")]
        with patch.object(topics.scholarships,"catalog",return_value=({},{})), \
             patch.object(topics,"imported_references",return_value=[]) as db, \
             patch.object(counseling.discovery,"lookup",return_value=("empty",[])), \
             patch.object(counseling.flow,"invoke_explainer",side_effect=model) as generate:
            turn = counseling.answer_turn(req)
        self.assertEqual(db.call_count,1)
        self.assertEqual(generate.call_args.args[0]["context"]["rewriteReason"],"repeated_answer")
        self.assertIn("대상",turn["message"])
        self.assertIn("지난",turn["components"][0]["label"])
        self.assertEqual(len(turn["components"][0]["lines"]),2)

    def test_resume_named_award(self):
        state = ChatState(activeTopicId="교통비",explore="public",
            topics=[dict(id="장학금",programName="푸른등대",query="푸른등대",explore="school")])
        with patch.object(topics.scholarships,"catalog",return_value=({},{})), \
             patch.object(topics,"imported_references",return_value=[]):
            turn,relation,_=topics.resolve(ChatRequest(message="다시 보기",resumeTopicId="장학금",state=state))
        self.assertEqual(relation,"resume")
        self.assertEqual(turn["state"]["programName"],"푸른등대")

    def test_income_exclusion_uses_stored_rule(self):
        catalog=[dict(id="national-work-study",rules=[dict(field="incomeBracket",op="lte",value=9,label="9구간 이하")])]
        state = ChatState(explore="school",profile={"incomeBracket":10})
        cards={"work":dict(id="work",name="국가근로",tags=["국가근로"])}
        with patch("dondream_api.services.recommendations.load_catalog",return_value=catalog):
            self.assertEqual(topics.scholarships.recommend("장학금",state,data=(cards,{})),[])
