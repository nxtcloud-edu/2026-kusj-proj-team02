from unittest import TestCase
from unittest.mock import patch
from dondream_api.services import details, counseling
from dondream_api.domain.conversation import ChatRequest
from pydantic import ValidationError

class Details(TestCase):
    def test_more_requires_unresolved(self):
        with self.assertRaises(ValidationError):
            ChatRequest(action="research_more",state={})

    def test_page_and_source(self):
        row=dict(name="새 사업",url="https://sejong.korea.ac.kr/notice")
        docs=[dict(owner_url=row["url"],url="https://sejong.korea.ac.kr/file",name="요강.pdf",
                   status="read",passages=[dict(text="선발 기준 면접 40점과 성적 60점",location="11쪽",method="text")])]
        turn=dict(kind="results",state=dict(detailNeeds=["selection"]),evidence=[row])
        with patch.object(details,"read_documents",return_value=docs):
            records,sources=counseling.evidence(turn)
            details.attach(turn,records,sources,False)
            details.build(turn,records,sources,False)
        item=turn["components"][0]["items"][0]
        self.assertIn("40점",item["value"])
        self.assertEqual(item["location"],"11쪽")
        self.assertEqual(item["url"],docs[0]["url"])

    def test_program_independent_matrix(self):
        from dondream_api.services import followup
        programs=("푸른등대","국가장학금","국가근로","희망사다리","인문100년","예술체육비전","이공계 우수",
                  "미래로","성적우수","학과 장학","교환학생","해외연수","K-패스","국가기술자격시험","청년월세")
        cases=[("뭐야?","overview","overview"),("신청 조건은?","eligibility","requirements"),
               ("나는 신청 가능해?","eligibility","requirements"),("얼마야?","benefit","amount"),
               ("신청 기간은?","application","timeline"),("선발 기준은?","eligibility","selection"),
               ("준비 서류는?","documents","documents"),("신청 방법은?","application","steps"),
               ("문의처는?","overview","contact"),("원문에서 배정 인원 더 확인","overview","quota")]
        for name in programs:
            for message,goal,component in cases:
                with self.subTest(name=name,message=message):
                    state=dict(programName=name,lastIntent=goal,detailNeeds=followup.needs(message,None),queryConfirmed=True)
                    record=dict(name=name,id="s1",summary="사업 목적",target="재학생",period="신청 기간 5월",
                                criteria="선발 기준 백분위 80점",benefit="100만원",method="포털 → 신청",
                                documents=["신청서"],contact="담당 부서",extracts=dict(quota="배정 인원 3명"))
                    turn=dict(state=state,kind="results",research={})
                    details.build(turn,{"s1":record},[dict(id="s1",url="https://sejong.korea.ac.kr/")],"원문" in message)
                    self.assertEqual(turn["components"][0]["type"],component)
                    self.assertEqual(turn["components"][0]["items"][0]["sourceIds"],["s1"])

    def test_more_uses_different_passage(self):
        for i in range(50):
            with self.subTest(i=i):
                state=dict(detailNeeds=["quota"],queryConfirmed=True)
                turn=dict(kind="results",state=state,research={})
                docs=[dict(name="배정표",url="https://www.gov.kr/file",owner_url="https://www.gov.kr/",
                           status="read",passages=[dict(location=str(i),method="text",text=f"배정 인원 {i+1}명"),
                                                   dict(location=str(i+1),method="text",text=f"배정 인원 {i+2}명")])]
                for deep in (False,True):
                    sources=[dict(id="s1",url="https://www.gov.kr/")]
                    records={"s1":dict(id="s1",name="지원 사업")}
                    with patch.object(details,"read_documents",return_value=docs):
                        details.attach(turn,records,sources,deep)
                        details.build(turn,records,sources,deep)
                    item=turn["components"][0]["items"][0]
                    self.assertEqual(item["location"],str(i+int(deep)))

    def test_no_new_detail_for_seen_quote(self):
        state=dict(detailNeeds=["selection"],queryConfirmed=True,checkedPassages=[details.fingerprint("선발 기준 면접")])
        turn=dict(kind="results",state=state,research={})
        details.build(turn,{"s1":dict(id="s1",name="사업",criteria="선발 기준 면접")},[dict(id="s1",url="https://www.gov.kr/")],True)
        self.assertFalse(turn["components"])
        self.assertFalse(turn["research"]["canResearchMore"])

    def test_selection_rounds_are_isolated_for_writing(self):
        records = {}
        for sid, text in (("s1", "선발기준 학자금 지원 라 구간"), ("s2", "선발기준 면접과 0~9구간")):
            hit = dict(quote=text, method="text", location="본문", name="공고", url="https://www.gov.kr/")
            records[sid] = dict(id=sid, name=sid, proof={"selection": [hit]})
        turn = dict(kind="results", state=dict(detailNeeds=["selection"]))
        details.build(turn, records, [dict(id=sid, url="https://www.gov.kr/") for sid in records], False)
        selected = details.writing_records(turn, records, False)
        self.assertEqual([r["id"] for r in selected], ["s2"])
        self.assertNotIn("라 구간", str(selected))
