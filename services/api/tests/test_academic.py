from datetime import date
from unittest import TestCase
from unittest.mock import patch

from dondream_api.domain.conversation import ChatRequest, ChatState, TurnIntent
from dondream_api.services import academic, counseling, search

GOAL = "우리 학교에서 내 학과와 심화전공 및 내 학년에 맞는 지원금, 혜택들을 모두 알고싶어"
MAJOR = "인공지능사이버보안학과"


class AcademicTests(TestCase):
    def setUp(self):
        self.state = ChatState(explore="school")
        self.recommend = self.enterContext(patch.object(academic.scholarships,"recommend",return_value=[]))

    def send(self,text,**kwargs):
        request = ChatRequest(state=self.state,message=text,**kwargs)
        return academic.collect(request,self.state,None)

    def test_conversation(self):
        for text,field in ((GOAL,"majorId"),("인사보","majorId"),("가짜약학과","majorId"),
                           (MAJOR+"야","yearLevel"),("22학번","yearLevel"),("5학년","yearLevel"),
                           ("3학년이야","majorTrack")):
            turn = self.send(text)
            self.assertEqual(turn["question"]["field"],field)
            self.assertNotIn("내 조건 수정",turn["message"])
        self.recommend.assert_not_called()
        self.assertEqual(self.send("심화전공")["kind"],"results")
        self.recommend.assert_called_once_with(GOAL,self.state)
        self.assertEqual(self.state.education.majorId,"U04080300598")
        self.send("아니 나 4학년이야")
        self.assertEqual(self.state.education.yearLevel,4)
        self.assertEqual(self.state.query,GOAL)

    def test_skip_and_change(self):
        self.send(GOAL)
        self.send(MAJOR+" 3학년")
        self.assertEqual(self.send("",action="continue")["kind"],"results")
        self.assertIsNone(self.state.education.majorTrack)
        self.send(GOAL)
        self.assertIsNone(self.send("노트북 할인 궁금해"))
        self.assertIsNone(self.state.academicField)

    def test_combined(self):
        self.send(GOAL)
        self.assertEqual(self.send(MAJOR+" 3학년 심화전공")["kind"],"results")
        self.assertEqual(self.state.education.majorTrack,"심화전공")
        self.assertEqual(self.state.query,GOAL)
        self.assertEqual(self.send("이중전공")["question"]["field"],"additionalMajor")
        self.assertEqual(self.send("약학과")["kind"],"results")
        self.assertEqual(self.state.education.majorName,MAJOR)
        self.assertEqual(self.state.education.additionalMajor,"약학과")

    def test_proposal_is_not_proof(self):
        req = ChatRequest(state=self.state,message=GOAL)
        academic.collect(req,self.state,TurnIntent(action="discover",quotes={"majorId":MAJOR,"majorTrack":"심화전공"}))
        self.assertIsNone(self.state.education.majorName)
        self.assertIsNone(self.state.education.majorTrack)
        with self.assertRaises(ValueError):
            counseling.validate({"paragraphs":[{"text":"심화전공 학생 대상의 모집입니다.","sourceIds":["s1"]}]},
                                {"s1":{"summary":"기본전공 학생 모집"}},None)

    def test_period(self):
        row = dict(posted=date(2026,3,11),checked=True)
        for text,expected in [("접수 일정: 3월 11일(수)~3월 31일(화)","마감"),
                              ("신청 기간: 2026.03.11 ~ 2026.12.24. 15:00","접수 중"),
                              ("신청 기간: 2026.12.20~12.24","접수 예정"),
                              ("연구 기간: 2026.03.11 ~ 2026.12.24",None),
                              ("신청 기간 2026.03.11~12.14 09:00",None)]:
            self.assertEqual(search.application_window(dict(row,body=text),date(2026,12,14)),expected)

    def test_exclusions(self):
        edu = self.state.education
        edu.yearLevel=3
        edu.majorTrack="이중전공"
        self.assertIsNone(search.academic_match("1~2학년만",edu))
        self.assertIsNone(search.academic_match("이중전공,융합전공학생은안됩니다",edu))
        self.assertTrue(search.academic_match("3학년이상",edu))
        self.assertTrue(search.academic_match("4학기기수료",edu))

    def test_directory(self):
        for m in academic.MAJORS.values():
            self.assertTrue(search.boards_for({"majorName":m["name"]}),m["name"])
