import json
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from dondream_api.main import create_app
from dondream_api.services import conversation
from dondream_api.services.counseling import validate


def answer(text, ids=None):
    return {"paragraphs": [{"text": text, "sourceIds": ["s1"] if ids is None else ids}]}


class CounselingTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app())
        self.model = self.enterContext(patch.object(conversation, "invoke_explainer"))
        self.request = {"message": "관심에 추가", "state": {"explore": "school", "schoolIds": ["stem-two"]},
                        "history": [{"user": "010-1234-1234 test@example.org", "assistant": "이공계 공고"}]}
        self.result = {"state": {"explore": "school", "offer": "public"}, "kind": "results",
                       "message": "기존 고정 답변", "watchIds": ["stem-two"],
                       "scholarships": [{"name": "이공계", "id": "stem-two", "status": "마감",
                                         "history": [{"url": "https://sejong.korea.ac.kr/", "date": "2026-05-27"}]}]}

    def test_publish_only_generated_text_with_server_links(self):
        with patch.object(conversation, "chat", return_value=self.result):
            self.model.return_value = answer("지난 모집은 마감됐어요.")
            turn = self.client.post("/api/chat", json=self.request).json()
        self.assertTrue(turn["generated"])
        self.assertEqual(turn["message"], "지난 모집은 마감됐어요.")
        self.assertEqual(turn["watchIds"], ["stem-two"])
        self.assertEqual(turn["sources"][0]["url"], "https://sejong.korea.ac.kr/")
        self.model.assert_called_once()
        payload = self.model.call_args.args[0]
        self.assertEqual(payload["task"], "compose_answer")
        self.assertIn("이공계 공고", payload["context"]["history"][0]["assistant"])
        self.assertNotRegex(json.dumps(payload, ensure_ascii=False), "010-1234|example.org|기존 고정 답변")

    def test_failure_discards_changes_and_cards(self):
        for response in [TimeoutError(), answer("새 공고입니다.", ["unknown"]), dict(answer("확인"), watchIds=["x"])]:
            with self.subTest(response=response), patch.object(conversation, "chat", return_value=self.result):
                self.model.side_effect = [response, response]
                turn = self.client.post("/api/chat", json=self.request).json()
                self.assertEqual(turn["kind"], "fallback")
                self.assertNotIn("watchIds", turn)
                self.assertNotIn("scholarships", turn)
                self.assertNotIn("offer", turn["state"])
                self.assertEqual(turn["message"], "")

    def test_rewrite_revalidates_without_replaying_actions(self):
        self.model.side_effect = [answer("999만 원을 지급해요."), answer("지난 모집은 마감됐어요.")]
        with patch.object(conversation, "chat", return_value=self.result) as route:
            turn = self.client.post("/api/chat", json=self.request).json()
        route.assert_called_once()
        self.assertEqual(self.model.call_count, 2)
        context = self.model.call_args.args[0]["context"]
        self.assertTrue(context["rewrite"])
        self.assertNotIn("999", json.dumps(context))
        self.assertEqual(turn["message"], "지난 모집은 마감됐어요.")
        self.assertEqual(turn["watchIds"], ["stem-two"])

    def test_rejected_rewrite_preserves_original_state(self):
        self.model.return_value = answer("999만 원을 지급해요.")
        with patch.object(conversation, "chat", return_value=self.result):
            turn = self.client.post("/api/chat", json=self.request).json()
        self.assertEqual(self.model.call_count, 2)
        self.assertEqual(turn["failure"], "invalid_response")
        self.assertNotIn("watchIds", turn)
        self.assertEqual(turn["message"], "")

    def test_short_school_message_still_calls_model(self):
        self.model.return_value = answer("학교 공고로 이어갈게요.", [])
        turn = self.client.post("/api/chat", json={"state":{"explore":"school"}, "message":"학교만"}).json()
        self.assertTrue(turn["generated"])
        self.assertEqual(self.model.call_args.args[0]["task"], "compose_answer")

    def test_history_bounds(self):
        for history in [self.request["history"] * 7, [{"user":"a", "assistant":"x"*2401}]]:
            self.assertEqual(self.client.post("/api/chat", json=dict(self.request, history=history)).status_code, 422)
        self.model.assert_not_called()

    def test_reject_unverified_paragraphs(self):
        records = {"s1":{"status":"마감","summary":"250만 원","deadline":"2026-05-27"}}
        cases = [answer(text) for text in [
            "", " ", "가"*601, "접수 중이에요", "지금 신청 가능해요", "지원 대상이에요", "신청이 가능합니다",
            "선발 확정", "자격 보장", "100% 지급", "999만 원", "250억 원", "2027년 모집", "9학년",
            "https://test.invalid", "www.example.com", "foo@bar.kr", "02-123-1234", "신청 완료", "저장했어요",
            "등록했습니다", "재학증명서", "자기 소개서", "소득과 무관하게 지급해요", "소득 분위 제한 없이 성적으로 지원할 수 있어요", "2026년 5월 5일"]]
        cases += [answer("설명", []), answer("설명", ["x"]), answer("설명", [None]), {}, None, [],
                  {"paragraphs":[]}, {"paragraphs":[{}]}, {"paragraphs":[None]}, {"paragraphs":"x"},
                  {"paragraphs":answer("설명")["paragraphs"]*6}, dict(answer("설명"), actions=["저장"])]
        for invalid in cases:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate(invalid, records, None)
        self.assertEqual(validate(answer("2026년 5월 27일에 마감됐어요."), records, None)[1], {"s1"})

    def test_closed_negative_sentence_is_not_an_open_claim(self):
        records = {"s1":{"status":"마감"}}
        for phrase in ["현재 접수 중인 교내 장학금은 보이지 않아요.", "현재 접수 중인 공고는 없어요.", "접수 중인 상태가 아니에요.", "접수 중인 회차가 확인되지 않아요."]:
            self.assertEqual(validate(answer(phrase), records,None)[1], {"s1"})
        for phrase in ["현재 신청하실 수 있어요.", "접수 중인 공고는 없지만 지금 신청 가능해요.", "지금 접수 중이며 신청할 수 있어요."]:
            with self.assertRaises(ValueError):
                validate(answer(phrase),records,None)
