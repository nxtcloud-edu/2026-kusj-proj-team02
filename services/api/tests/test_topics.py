import unittest
from dondream_api.domain.conversation import ChatState
from dondream_api.services.topics import switch


class TopicTests(unittest.TestCase):
    def test_back_to_stem(self):
        original = ChatState(activeTopicId="장학금", explore="school", query="이공계",
                             schoolIds=["stem-two", "stem-one"], offer="watch", preferences=["성적"])
        other = switch(original, "전자기기")
        self.assertIsNone(other.offer)
        self.assertIsNone(other.preferences)
        back = switch(other, "장학금", resume=True)
        self.assertEqual(back.schoolIds, original.schoolIds)
        self.assertIsNone(back.offer)

    def test_six_recent_topics_retain_only_common_profile(self):
        state = ChatState(activeTopicId="장학금", query="성적", profile={"gradeScore":91},
                          education={"yearLevel":3}, offer="watch", regionScope="seoul")
        for target in ("주거","교통비","교육","취업","생활비","건강","문화"):
            state = switch(state,target)
            self.assertEqual(state.regionScope,"national")
            self.assertEqual(state.profile.gradeScore,91)
            self.assertEqual(state.education.yearLevel,3)
            self.assertIsNone(state.offer)
        from dondream_api.services.topics import remember
        self.assertEqual(len(remember(state).topics),6)
        self.assertNotIn("장학금",[t.id for t in state.topics])

    def test_cannot_resume_unknown_or_duplicate_topic(self):
        from dondream_api.domain.conversation import ChatRequest
        from dondream_api.services.topics import resolve
        with self.assertRaises(ValueError):
            ChatState(topics=[{"id":"장학금"}]*2)
        with self.assertRaises(ValueError):
            resolve(ChatRequest(message="이전 상담",resumeTopicId="문화"))


class WebEvidenceTests(unittest.TestCase):
    def test_allowlist_raw_text_only_and_private_fields(self):
        import json
        from unittest.mock import patch
        from dondream_api.services import discovery
        from dondream_api.core.config import Settings
        state = dict(activeTopicId="전자기기", profile={"gradeScore":73}, query="010-1111-2222")
        settings = Settings(web_search_enabled=True,tavily_api_key="test",_env_file=None)
        page = dict(title="교육 할인",url="https://www.apple.com/kr-edu/shop/",raw_content="교육 할인 및 학생 인증 안내 "*10)
        with patch.object(discovery,"get_settings",return_value=settings), patch.object(discovery.httpx,"post") as post:
            post.return_value.json.return_value={"results":[
                dict(page,url="https://www.apple.com.invalid/kr-edu"),dict(page,url="http://www.apple.com/kr-edu"),
                dict(page,raw_content=None),page,page]}
            status, rows=discovery.lookup(state,"학교 메일 test@example.org 구매 지원금",[],5)
            self.assertEqual((status,len(rows)),("ok",1))
            sent=post.call_args.kwargs["json"]
            self.assertEqual(sent["include_domains_mode"],"restrict")
            self.assertNotRegex(json.dumps(sent),"010|73|example.org")
            self.assertFalse(sent["include_answer"])
            self.assertNotIn("apply",rows[0])
            post.side_effect=discovery.httpx.ReadTimeout("timeout")
            self.assertEqual(discovery.lookup(state,"구매 지원금",[],5),("unavailable",[]))
            self.assertEqual(discovery.lookup(state,"",[],0),("unavailable",[]))
            settings.web_search_enabled=False
            self.assertEqual(discovery.lookup(state,"",[],5),("disabled",[]))
            self.assertEqual(post.call_count,2)

    def test_school_only_and_no_call_when_sufficient(self):
        from unittest.mock import patch
        from dondream_api.services import discovery
        from dondream_api.core.config import Settings
        state=dict(activeTopicId="장학금",explore="school",regionScope="seoul")
        with patch.object(discovery,"get_settings",return_value=Settings(web_search_enabled=True,tavily_api_key="test",_env_file=None)), patch.object(discovery.httpx,"post") as post:
            post.return_value.json.return_value={"results":[]}
            self.assertEqual(discovery.lookup(state,"이번 모집", [{"deadline":"2027-01-01"}],4),("not_requested",[]))
            self.assertEqual(discovery.lookup(state,"다음 모집",[],4),("empty",[]))
            self.assertEqual(post.call_args.kwargs["json"]["include_domains"],["sejong.korea.ac.kr","www.kosaf.go.kr"])
            post.assert_called_once()
