import unittest
from datetime import date
from dondream_api.services import search


class SearchTests(unittest.TestCase):
    def test_training_history_is_opt_in(self):
        from datetime import timedelta
        from dondream_api.domain.conversation import ChatState
        now = search.datetime.now(search.KST).date()
        def find(days, query):
            row = dict(title="해외연수 &amp; 인턴십", posted=now-timedelta(days=days),
                       url="https://sejong.korea.ac.kr/example", id="academic-1",
                       attachments=[], checked=True, changed=None)
            return search.school_results("해외연수", ["해외연수"], ChatState(), ({},{"a":row}), query)
        self.assertFalse(find(366, "해외연수 지원금 있어?"))
        self.assertFalse(find(700, "과거 공고 말고 최근 것만"))
        self.assertEqual(find(700, "지난 공고 보여줘")[0]["status"], "과거 이력")
        self.assertEqual(find(1, "해외연수")[0]["name"], "해외연수 & 인턴십")
        self.assertFalse(find(1, "지금 모집을 하고있는거나 모집 예정인건 없어?"))

    def test_exchange(self):
        self.assertEqual(search.subject_for("교환학생 갈 때 생활비 받는 법"), "교환학생")
        terms = search.terms_for("교환학생")
        self.assertFalse(search.relevance("오피스 교육 할인", "프로그램 신청", terms))
        self.assertGreater(search.relevance("해외교환 장학생", "", terms), 0)
        self.assertGreater(search.relevance("모집 안내", "해외 파견 교환학생", terms), 0)

    def test_private_terms(self):
        self.assertEqual(search.public_words("일본 교환학생 홍길동 010-1234-1234 test@example.org 3.5점"), ["일본","교환학생"])

    def test_duplicate_round(self):
        rows = [dict(title=f"제{n}기 미래에셋 해외교환 장학생 선발", posted=date(y,m,5),
                     id=str(i),url=f"https://sejong.korea.ac.kr/{i}",checked=True,changed=None,attachments=[])
                for i,(n,y,m) in enumerate([(35,2026,4),(35,2026,3),(33,2025,3),(34,2025,9)])]
        card = search.series(rows,date(2026,12,13))[0]
        self.assertEqual(len(card["history"]),3)
        self.assertEqual(card["estimate"]["center"],"2027-03-05")
        self.assertEqual(card["history"][0]["date"],"2026-03-05")

    def test_exchange_second_query_and_no_private_or_irrelevant_results(self):
        from unittest.mock import patch, Mock
        from dondream_api.services.discovery import lookup
        from dondream_api.domain.conversation import TurnIntent
        from dondream_api.core.config import Settings
        state = dict(activeTopicId="교환학생",subject="교환학생",explore="school",destination="일본")
        intent = TurnIntent(action="discover",webQueries=["홍길동 교환학생 010-3333-4444", "해외교환 장학생"])
        def response(name, url):
            return Mock(**{"json.return_value":{"results":[dict(title=name,url=url,raw_content=name*25)]}})
        primary = response("대학생 소프트웨어 할인","https://sejong.korea.ac.kr/1")
        foundation = response("해외교환 장학생 선발 공고","https://foundation.miraeasset.com/notice")
        with patch("dondream_api.services.discovery.get_settings", return_value=Settings(
                web_search_enabled=True,tavily_api_key="test",_env_file=None)), patch(
                "dondream_api.services.discovery.httpx.post",side_effect=[primary,foundation]) as post:
            result,refs=lookup(state,"지원금 3.7",[],8,intent)
        self.assertEqual(result,"ok")
        self.assertEqual(len(refs),1)
        self.assertEqual(post.call_count,2)
        for call in post.call_args_list:
            sent=call.kwargs["json"]
            self.assertNotRegex(str(sent),"홍길동|010|3333|4444|3.7|gov.kr|microsoft")
            self.assertIn("교환학생",sent["query"])

    def test_stream_has_no_unverified_draft(self):
        import json
        from unittest.mock import patch
        from fastapi.testclient import TestClient
        from dondream_api.main import create_app
        with patch("dondream_api.services.conversation.invoke_explainer",
                   return_value={"paragraphs":[{"text":"999만 원을 드려요.","sourceIds":[]}]}):
            response=TestClient(create_app()).post("/api/chat",headers={"accept":"application/x-ndjson"},
                json={"message":"학교만","state":{"explore":"school"}})
        self.assertNotIn("999",response.text)
        events=[json.loads(line) for line in response.text.splitlines()]
        self.assertTrue(all(set(e)=={"stage"} for e in events[:-1]))
        self.assertEqual(events[-1]["turn"]["failure"],"invalid_response")
