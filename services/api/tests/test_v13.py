"""Condensed, non-identifying copies of tester failures. No network required."""
from unittest import TestCase
from unittest.mock import patch
from dondream_api.domain.conversation import ChatRequest, ChatState, TurnIntent
from dondream_api.services import topics, constraints, programs, followup, counseling


class Followups(TestCase):
    def test_filter(self):
        for topic, name in [('근로','산재근로자 특별진찰'),('국가기술자격','국가기술자격 검정시설 및 장비 구입자금 지원'),
                            ('응시료','국가기술자격 검정 과목의 면제'),('근로','체불청산 지원 융자(사업주 및 근로자)')]:
            self.assertFalse(constraints.relevant_public(topic,dict(name=name)))
        self.assertTrue(constraints.relevant_public("응시료",dict(name="청년 국가기술자격시험 응시료 지원")))

    def test_graduation_and_eligibility(self):
        state=ChatState(explore="school")
        followup.update(state,"나 2027년 2월 졸업인데 졸업전에 받을 수 있는 혜택 없어?")
        self.assertEqual(state.graduationYearMonth,"2027-02")
        self.assertIsNone(state.profile.studentStatus)
        self.assertTrue(followup.conflict(state, "2027년 1학기"))
        self.assertFalse(followup.conflict(state, "2026년 2학기"))
        followup.update(state,"졸업해서 다음 학기에는 등록이 불가능한데 국가근로가 가능한게 맞아?")
        self.assertEqual(state.nextTermEnrollment,"no")
        followup.update(state,"졸업을 미뤘고 다음 학기 등록할 거야")
        self.assertIsNone(state.graduationYearMonth)
        self.assertEqual(state.nextTermEnrollment,"yes")

    def test_scope(self):
        for text in ("경기도에서 지원해?", "부산은?", "제주도도 알려줘","인천시 혜택","대전 지역 환승 할인"):
            state=ChatState(regionScope="seoul")
            followup.update(state,text)
            self.assertTrue(state.outsideRegion)
            self.assertEqual(state.regionScope,"national")

    def test_compound(self):
        self.assertEqual(programs.goal_for("신청 조건 중 제출 서류는 어떤 게 있어?",TurnIntent(action="documents")),"documents")
        self.assertEqual(programs.goal_for("성적은 얼마나 중요해?",TurnIntent(action="eligibility")),"eligibility")
        self.assertEqual(set(followup.needs("언제까지 무슨 서류를 내야 해?",None)),{"period","documents"})
        self.assertTrue(followup.repeats("기부처별로 선발 기준이 달라요.","기부처마다 선발 기준이 달라요!"))

    def test_details_do_not_repeat(self):
        for goal, questions in {
            "selection":["선발 기준은?","자체기준을 알려달라ㅗㄱ","어떻게 뽑아?","성적은 얼마나 중요해?","선발 순위 알려줘"],
            "quota":["배정 인원 알려줘","우리 학교는 몇 명이야?","선발 규모","모집 인원은?","정원은?"],
            "documents":["어떤 서류를 내?","준비물?","증빙 알려줘","통장사본도 필요해?","첨부파일은?"],
            "period":["언제까지야?","신청 기간은?","이번 마감은?","접수 기한은?","언제 열려?"],
            "method":["어디서 신청해?","신청 방법?","신청 경로 알려줘","접수 절차가 뭐야?","신청 링크 줘"],
            "amount":["얼마를 주는데?","금액은?","얼마야?","지급액","지원 규모는?"],
            "contact":["문의처 알려줘","전화번호 뭔데","담당 부서","연락처는?","어디에 물어봐?"],
            "examples":["시험 종목은?","어떤 것들이 있어?","예시 좀","어떤 종류가 있어?","구체적인 자격증 추천"],
            "coverage":["사용 지역?","이용 지역은?","어느 지역에서 써?","어디서 사용해?","적용 범위는?"],
            "factcheck":["진짜야?","그게 맞아?","사실이야?","폐지된다고?","재확인해 줘"]
        }.items():
            for q in questions:
                with self.subTest(goal=goal,q=q):
                    program={"examples":"국가기술자격","coverage":"K-패스"}.get(goal,"국가근로")
                    with patch("dondream_api.services.recommendations.load_catalog",return_value=[]), \
                         patch.object(topics,"interpret",return_value=TurnIntent(action="overview",relation="continue")), \
                         patch.object(topics.scholarships,"catalog",return_value=({},{})), \
                         patch.object(topics,"imported_references",return_value=[]):
                        state=ChatState(explore="school")
                        for message in (program+"이 뭐야?", q):
                            turn,rel,second=topics.resolve(ChatRequest(message=message,state=state))
                            topics.finish(turn,rel,second)
                            state=ChatState.model_validate(turn["state"])
                        self.assertIn(goal,state.detailNeeds)
                        self.assertEqual(state.programName,program)
                        self.assertTrue(counseling.evidence(turn)[0])

    def test_expired_semester_cannot_reenter_from_web(self):
        state = ChatState(graduationYearMonth="2027-02",requestedPeriod="beforeGraduation")
        self.assertFalse(followup.before_graduation(state,dict(name="국가근로장학금 · 1학기 1차",
                         deadline="2027-01-07",target="졸업예정자")))
        self.assertFalse(followup.before_graduation(state,dict(name="2027학년도 국가장학금 1학기",summary="졸업 예정자")))
        self.assertFalse(followup.before_graduation(state,dict(name="지원",summary="졸업예정자는 제외")))
        self.assertTrue(followup.before_graduation(state,dict(name="졸업예정자 취업 프로그램")))

    def test_historical_criteria(self):
        from datetime import date
        turn=dict(state=dict(programName="국가근로", detailNeeds=["quota","selection"]),searchStatus="empty")
        decision=followup.research(turn,[dict(name="2026년 2학기",summary="선발 기준 면접 모집 인원 10명")],date(2026,12,14))
        decision["programName"]="국가근로"
        self.assertEqual(set(turn["research"]["missing"]),{"배정 인원","선발 기준"})
        with self.assertRaises(ValueError):
            followup.check_answer("배정 인원과 면접 선발 기준은 첨부에 있습니다.",decision)
        followup.check_answer("배정 인원을 확인하지 못했어요. 지난 선발 기준에 면접이 있어요.",decision)

    def test_no_unrelated_regional_lookup(self):
        from dondream_api.services import discovery
        with patch.object(discovery,"fetch") as search:
            self.assertEqual(discovery.lookup(dict(programName="K-패스",outsideRegion=True,detailNeeds=["factcheck"]),
                             "경기도 환승 폐지",[],10),("not_requested",[]))
            search.assert_not_called()

    def test_topic_transition_and_reset(self):
        with patch.object(topics,"interpret",return_value=TurnIntent(action="overview")), \
             patch.object(topics.scholarships,"catalog",return_value=({},{})), \
             patch.object(topics,"imported_references",return_value=[]), \
             patch.object(topics.flow,"load_catalog",return_value=[]), \
             patch("dondream_api.services.recommendations.load_catalog",return_value=[]):
            state=ChatState(explore="school")
            for q,program,outside in [
                ("경기도 자격증 응시료 지원","국가기술자격",True),
                ("신청 방법 알려줘","국가기술자격",True),
                ("정보보안 자격증","국가기술자격",True),
                ("K-패스 어느 지역에서 사용해?","K-패스",False),
                ("경기도 환승 폐지 사실이야?","K-패스",True),
                ("국가근로 선발 기준은?","국가근로",False),
                ("그 대학별 배정 인원과 자체 기준을 알려달라ㅗㄱ","국가근로",False)]:
                turn,rel,second=topics.resolve(ChatRequest(message=q,state=state))
                topics.finish(turn,rel,second)
                state=ChatState.model_validate(turn["state"])
                self.assertEqual((state.programName,state.outsideRegion),(program,outside))
            self.assertEqual(set(state.detailNeeds),{"selection","quota"})

    def test_winter_window(self):
        from datetime import date
        from dondream_api.services.search import application_window
        row=dict(posted=date(2026,12,2),body="신청기간 가. 2026년 12월 7일(월) ~ 9일(수)")
        self.assertEqual(application_window(row,date(2026,12,14)),"마감")
        self.assertIsNone(application_window(row,date(2026,12,8)))

    def test_search_limit_and_public_terms(self):
        from dondream_api.services import discovery
        with patch.object(discovery,"get_settings") as settings, patch.object(discovery,"fetch",return_value=("empty",[])) as fetch:
            settings.return_value.web_search_enabled=True
            settings.return_value.tavily_api_key=True
            discovery.lookup(dict(programName="국가근로",detailNeeds=["quota","selection"]),
                             "개인정보가 있는 원문",[],10)
            self.assertEqual(fetch.call_count,2)
            for call in fetch.call_args_list:
                self.assertIn("배정 인원",call.args[0])
                self.assertNotIn("개인정보",call.args[0])
        with self.assertRaises(ValueError):
            followup.check_answer("웹 검색에 성공했어요",{"research":{"web":"disabled"}})

    def test_work_and_recheck(self):
        state=ChatState(programName="국가근로",nextTermEnrollment="no")
        followup.update(state,"졸업해서 다음 학기 등록이 불가능한데 맞아?")
        turn=dict(state=state.model_dump(),searchStatus="ok")
        record=dict(id="s1",name="동계 국가근로",status="마감",summary="졸업 예정자에 한함")
        decision=followup.research(turn,[record])
        with self.assertRaises(ValueError):
            followup.check_answer("졸업해도 참여 가능해요",decision)
        followup.check_answer("다음 학기 미등록이면 추천하기 어려워요. 방학 신청은 마감됐어요.",decision)
        followup.update(state,"니가 찾아서 알려줘")
        self.assertIn("search",state.detailNeeds)
        self.assertIn("eligibility",state.detailNeeds)

    def test_same_month_deadline_must_be_in_cited_range(self):
        records={"s1":{"summary":"2026년 12월 7일(월) ~ 9일(수)"}}
        def check(day):
            counseling.validate({"paragraphs":[{"text":f"2026년 12월 {day}일 마감","sourceIds":["s1"]}]},records,None)
        check(9)
        with self.assertRaises(ValueError):
            check(8)

    def test_recheck_keeps_new_sources_and_drops_repeated_background(self):
        previous="지난 학기 선발 기준은 면접이었어요."
        req=ChatRequest(message="니가 찾아서 알려줘",state=ChatState(programName="국가근로",
                        explore="school",activeTopicId="장학금",detailNeeds=["selection"]),
                        history=[dict(user="선발 기준은?",assistant=previous)])
        result={"paragraphs":[dict(text="웹 검색 결과 이번 선발 기준은 확인하지 못했어요.",sourceIds=["s1"]),
                              dict(text=previous,sourceIds=["s1"])]}
        with patch.object(topics.scholarships,"catalog",return_value=({},{})), \
             patch.object(counseling.discovery,"lookup",return_value=("empty",[])), \
             patch.object(counseling.flow,"invoke_explainer",return_value=result):
            turn=counseling.answer_turn(req)
        self.assertIn("웹 검색",turn["message"])
        self.assertNotIn(previous,turn["message"])

    def test_only_scope_response_needs_no_unrelated_citations(self):
        req=ChatRequest(message="내년부터 경기도 환승 제도가 사라질 수도 있다던데 사실이야?",
                        state=ChatState(programName="K-패스",activeTopicId="교통비",explore="public"))
        model=dict(paragraphs=[dict(text="서울과 세종 외 정책은 확인 범위 밖이에요.",sourceIds=[])])
        with patch.object(topics,"interpret",return_value=TurnIntent(action="explain")), \
             patch.object(counseling.discovery,"fetch") as web, \
             patch.object(counseling.flow,"invoke_explainer",return_value=model):
            turn=counseling.answer_turn(req)
        web.assert_not_called()
        self.assertEqual(turn["research"]["web"],"not_requested")
        self.assertEqual(turn["sources"],[])
        self.assertTrue(turn["research"]["outsideRegion"])

    def test_kpass_coverage_is_not_address(self):
        decision=dict(programName="K-패스",research=dict(requested=["적용 범위"]))
        with self.assertRaises(ValueError):
            followup.check_answer("가입 주소지에서만 이용해요.",decision)
        followup.check_answer("전국 대상 교통수단을 이용할 수 있어요.",decision)
