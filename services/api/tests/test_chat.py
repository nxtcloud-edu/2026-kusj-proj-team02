import json
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from dondream_api.main import create_app
from dondream_api.services import conversation, recommendations

CATALOG = Path(__file__).resolve().parents[3] / "apps/web/src/domain/benefits/catalog.json"
BASIC = {"studentStatus": "enrolled", "age": 23, "citizenship": "KR"}


class ChatTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(recommendations.mysql, "list_active_benefits", return_value=json.loads(CATALOG.read_text())))
        self.model = self.enterContext(patch.object(conversation, "invoke_explainer"))
        self.client = TestClient(create_app())

    def post(self, **kwargs):
        return self.client.post("/api/chat", json={"message": "재학생 만 23세 대한민국 국적 교통비", **kwargs})

    def test_extraction_needs_confirmation_then_uses_existing_engine(self):
        self.model.return_value = {"intent": {"action": "recommend", "profile": BASIC,
            "quotes": {"studentStatus": "재학생", "age": "23세", "citizenship": "대한민국"}}}
        proposal = self.post().json()
        self.assertEqual(proposal["kind"], "confirm")
        self.assertEqual(proposal["state"]["profile"], {})
        self.assertEqual(proposal["proposal"]["profile"], BASIC)
        confirmed = self.post(action="confirm", state=proposal["proposal"]).json()
        self.assertEqual(confirmed["question"]["field"], "incomeBracket")
        self.assertEqual(self.model.call_count, 2)

    def test_suggested_replies_are_validated_and_do_not_apply_conditions(self):
        source = {
            "benefitSlug": "national-scholarship-1",
            "chunkId": "00000000-0000-4000-8000-000000000001",
            "title": "국가장학금 신청 안내",
            "sourceUrl": "https://www.kosaf.go.kr/ko/scholar.do?pg=scholarship05_04_01",
            "excerpt": "학자금 지원구간 1~10구간을 기준으로 심사합니다.",
            "fetchedAt": "2026-12-08T12:00:00",
        }
        self.model.side_effect = [
            {"intent": {"action": "recommend", "profile": BASIC,
                        "quotes": {"studentStatus": "재학생", "age": "23세", "citizenship": "대한민국"}}},
            {"suggestions": [
                {"label": "4구간", "text": "학자금 지원구간은 4구간이에요.", "answerValue": 4,
                 "basisIds": ["national-scholarship-1:rule:2", source["chunkId"]]},
                {"label": "0구간", "text": "0구간이에요.", "answerValue": 0, "basisIds": []},
                {"label": "모름", "text": "잘 모르겠어요.", "answerValue": "unknown", "basisIds": []},
                {"label": "4구간", "text": "같은 답이에요.", "answerValue": 4, "basisIds": []},
            ]},
        ]
        with patch("dondream_api.repositories.mysql.official_context", return_value=[source]):
            proposal = self.post().json()
            confirmed = self.post(action="confirm", state=proposal["proposal"]).json()
        self.assertEqual([item["label"] for item in confirmed["question"]["suggestedReplies"]], ["4구간", "모름"])
        self.assertEqual(confirmed["state"]["profile"], BASIC)
        self.assertEqual(self.model.call_count, 2)
        self.assertGreaterEqual(self.model.call_args_list[1].kwargs["read_timeout"], 2)
        self.assertLessEqual(self.model.call_args_list[1].kwargs["read_timeout"], 15)
        self.assertEqual(self.model.call_args_list[1].args[0]["officialSources"], [source])

    def test_suggestion_text_must_match_answer_value(self):
        self.model.side_effect = [
            {"intent": {"action": "recommend", "profile": BASIC,
                        "quotes": {"studentStatus": "재학생", "age": "23세", "citizenship": "대한민국"}}},
            {"suggestions": [
                {"label": "4구간", "text": "11구간이에요.", "answerValue": 4,
                 "basisIds": ["national-scholarship-1:rule:2"]},
                {"label": "4구간", "text": "4구간이에요.", "answerValue": 4,
                 "basisIds": ["national-scholarship-1:rule:2"]},
            ]},
        ]
        proposal = self.post().json()
        confirmed = self.post(action="confirm", state=proposal["proposal"]).json()
        self.assertEqual(confirmed["question"]["suggestedReplies"], [{
            "label": "4구간", "text": "4구간이에요."
        }])

    def test_suggestion_failure_keeps_direct_input_available(self):
        self.model.side_effect = [
            {"intent": {"action": "recommend", "profile": BASIC,
                        "quotes": {"studentStatus": "재학생", "age": "23세", "citizenship": "대한민국"}}},
            {"suggestions": [{"label": "범위 밖", "text": "11구간", "answerValue": 11, "basisIds": ["not-allowed"]}]},
        ]
        proposal = self.post().json()
        confirmed = self.post(action="confirm", state=proposal["proposal"]).json()
        self.assertEqual(confirmed["question"]["suggestedReplies"], [])
        self.assertEqual(confirmed["question"]["field"], "incomeBracket")

    def test_untrusted_model_cannot_dispatch_tools_or_invent_facts(self):
        for intent in [
            {"action": "save_profile"}, {"action": "recommend", "status": "eligible"},
            {"action": "recommend", "profile": {"age": 101}, "quotes": {"age": "23세"}},
            {"action": "recommend", "profile": {"age": True}, "quotes": {"age": "23세"}},
            {"action": "recommend", "profile": {"age": 23}, "quotes": {"age": "존재하지 않는 발화"}},
        ]:
            with self.subTest(intent=intent):
                self.model.return_value = {"intent": intent}
                result = self.post().json()
                self.assertEqual(result["kind"], "fallback")
                self.assertEqual(result["state"]["profile"], {})

    def test_model_failure_preserves_state_and_manual_continue_needs_no_model(self):
        self.model.side_effect = TimeoutError("private input must not escape")
        state = {"profile": {**BASIC, "incomeBracket": "unknown", "gradeScore": 0, "participatingRegion": False}}
        response = self.post(state=state)
        self.assertEqual(response.json()["kind"], "fallback")
        self.assertNotIn("private", response.text)
        response = self.post(action="continue", state=state)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["kind"], "results")
        self.assertFalse(response.json()["state"]["profile"]["participatingRegion"])
        self.assertEqual(response.json()["state"]["profile"]["gradeScore"], 0)
        self.assertEqual(self.model.call_count, 1)

    def test_scope_and_help_do_not_change_conditions(self):
        for action in ["out_of_scope", "help"]:
            self.model.return_value = {"intent": {"action": action, "profile": {"age": 23}, "quotes": {"age": "23세"}}}
            response = self.post(state={"profile": {"age": 25}}).json()
            self.assertEqual(response["state"]["profile"]["age"], 25)
            self.assertEqual(response["kind"], "message")

    def test_filters_and_explanation_use_catalog_and_rules(self):
        state = {"profile": {**BASIC, "incomeBracket": "unknown", "gradeScore": "unknown", "participatingRegion": True}}
        self.model.return_value = {"intent": {"action": "recommend", "filters": {"category": "교통"}, "sort": "deadline"}}
        result = self.post(state=state).json()
        self.assertEqual(result["recommendation"]["count"], 1)
        self.assertEqual(result["recommendation"]["results"][0]["id"], "k-pass")
        self.model.return_value = {"intent": {"action": "explain", "benefitId": "k-pass"}}
        result = self.post(state=state).json()
        self.assertEqual(result["recommendation"]["results"][0]["applyUrl"], "https://korea-pass.kr/")
        self.model.return_value = {"intent": {"action": "recommend", "filters": {"provider": "invented"}}}
        self.assertEqual(self.post(state=state).json()["kind"], "message")

    def test_input_validation_and_database_failure(self):
        for body in [{"message": ""}, {"message": "a" * 1001}, {"message": "hi", "state": {"profile": {"age": True}}},
                     {"message": "hi", "userId": "other"}]:
            self.assertEqual(self.client.post("/api/chat", json=body).status_code, 422)
        with patch.object(recommendations.mysql, "list_active_benefits", side_effect=RuntimeError()):
            self.assertEqual(self.post().status_code, 503)

    def test_reset_is_a_proposal_and_ambiguous_benefit_is_clarified(self):
        state = {"profile": BASIC}
        self.model.return_value = {"intent": {"action": "reset"}}
        result = self.post(state=state).json()
        self.assertEqual(result["kind"], "confirm")
        self.assertEqual(result["state"]["profile"], BASIC)
        self.assertEqual(result["proposal"]["profile"], {})
        self.model.return_value = {"intent": {"action": "explain"}}
        self.assertEqual(self.post(state=state).json()["kind"], "message")

    def test_public_fixture_replays_for_guest_without_saving(self):
        fixture = json.loads((Path(__file__).parent / "fixtures/chat-contract.json").read_text())
        self.model.return_value = {"intent": fixture["intent"]}
        with patch.object(recommendations, "date") as clock:
            clock.today.return_value = date.fromisoformat(fixture["asOf"])
            for _ in range(1):
                for turn in fixture["turns"]:
                    response = self.client.post("/api/chat", json=turn["request"])
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.json(), turn["response"])
