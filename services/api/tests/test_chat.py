import json
import unittest
from copy import deepcopy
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
        # These fixtures assert the internal rule resolver before wording and citation checks.
        self.enterContext(patch("dondream_api.api.routes.answer_turn", conversation.chat))
        self.catalog = json.loads(CATALOG.read_text())
        self.load = self.enterContext(patch.object(recommendations.mysql, "list_active_benefits", return_value=self.catalog))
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
        self.assertEqual(confirmed["question"]["field"], "query")
        self.assertEqual(self.model.call_count, 2)

    def test_model_reply_is_visible_but_recommendation_stays_server_controlled(self):
        self.model.return_value = {"intent": {
            "action": "recommend", "reply": "교통비 혜택을 조건에 맞춰 찾아볼게요.",
        }}
        state = {"profile": {**BASIC, "incomeBracket": "unknown", "gradeScore": "unknown",
                             "housing": "unknown", "ownsHome": "unknown", "participatingRegion": "unknown"},
                 "query": "교통비", "queryConfirmed": True}

        response = self.post(action="message", message="교통비 지원을 찾아줘", state=state)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["assistantMessage"], "교통비 혜택을 조건에 맞춰 찾아볼게요.")
        self.assertEqual(response.json()["kind"], "results")
        self.assertIn(response.json()["recommendation"]["results"][0]["status"],
                      {"eligible", "needs_review", "ineligible"})
        self.assertIn("reply", self.model.call_args.args[0]["schema"]["required"])

    def test_unsupported_model_reply_is_omitted_without_losing_the_chat_action(self):
        self.model.return_value = {"intent": {
            "action": "recommend", "reply": "만 23세라 지원 가능해요. 교통비를 확인해볼게요.",
        }}
        state = {"profile": {**BASIC, "incomeBracket": "unknown", "gradeScore": "unknown",
                             "housing": "unknown", "ownsHome": "unknown", "participatingRegion": "unknown"},
                 "query": "교통비", "queryConfirmed": True}

        response = self.post(action="message", message="교통비 지원을 찾아줘", state=state)

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("assistantMessage", response.json())
        self.assertEqual(response.json()["kind"], "results")

    def test_structured_onboarding_needs_no_region_profile_and_infers_from_query(self):
        profile = {**BASIC, "incomeBracket": "unknown", "gradeScore": "unknown", "participatingRegion": "unknown",
                   "housing": "unknown", "ownsHome": "unknown"}
        response = self.post(action="onboard", state={"profile": profile, "query": "세종 청년 지원"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["state"]["regionScope"], "sejong")
        self.assertNotIn("residenceRegion", response.json()["state"]["profile"])
        self.assertEqual(response.json()["kind"], "results")

    def test_onboarding_asks_interest_and_uses_catalog_grounded_model_examples(self):
        self.model.side_effect = [
            {"suggestions": [
                {"label": "교통비 지원", "text": "교통비 지원", "answerValue": "교통비 지원", "basisIds": ["k-pass"]},
                {"label": "서울 월세 지원", "text": "서울 월세 지원", "answerValue": "서울 월세 지원", "basisIds": ["k-pass"]},
                {"label": "알 수 없는 해외 지원", "text": "알 수 없는 해외 지원", "answerValue": "알 수 없는 해외 지원", "basisIds": ["missing"]},
            ]},
            {"suggestions": []},
        ]
        initial = self.post(action="onboard", state={"profile": BASIC}).json()
        self.assertEqual(initial["kind"], "question")
        self.assertEqual(initial["question"]["field"], "query")
        self.assertFalse(initial["state"]["queryConfirmed"])
        self.assertEqual(initial["question"]["suggestedReplies"], [{"label": "교통비 지원", "text": "교통비 지원"}])
        suggestion_context = self.model.call_args.args[0]
        self.assertEqual(suggestion_context["task"], "suggest_answers")
        self.assertEqual(suggestion_context["question"]["field"], "query")
        self.assertEqual({row["id"] for row in suggestion_context["catalog"]}, {row["id"] for row in self.catalog if conversation.period_state(row["period"]) != "closed"})

        next_turn = self.post(action="message", message="교통비 지원", state=initial["state"]).json()
        self.assertEqual(next_turn["question"]["field"], "participatingRegion")
        self.assertEqual(next_turn["state"]["query"], "교통비 지원")
        self.assertTrue(next_turn["state"]["queryConfirmed"])
        self.assertEqual(next_turn["state"]["profile"], BASIC)

    def test_continue_skips_only_the_current_field_and_recomputes(self):
        self.model.return_value = {"suggestions": []}
        state = {"profile": BASIC, "query": "교통비", "queryConfirmed": True}
        first = self.post(action="continue", state=state).json()
        self.assertEqual(first["kind"], "results")
        self.assertEqual(first["state"]["profile"]["participatingRegion"], "unknown")
        self.assertNotIn("incomeBracket", first["state"]["profile"])
        self.assertEqual(first["recommendation"]["count"], 1)
        self.model.assert_not_called()

    def test_new_region_question_changes_and_then_retains_backend_scope(self):
        catalog = json.loads(CATALOG.read_text())
        nationwide, seoul, sejong = (deepcopy(catalog[0]) for _ in range(3))
        nationwide.update(id="scope-national", name="전국 사업", regions=["national"])
        seoul.update(id="scope-seoul", name="서울 사업", regions=["seoul"])
        sejong.update(id="scope-sejong", name="세종 사업", regions=["sejong"])
        self.load.return_value = [nationwide, seoul, sejong]
        self.model.return_value = {"intent": {"action": "recommend"}}
        state = {"profile": {**BASIC, "incomeBracket": "unknown", "gradeScore": "unknown",
                             "participatingRegion": "unknown", "housing": "unknown", "ownsHome": "unknown"},
                 "queryConfirmed": True}

        seoul_turn = self.post(message="서울에서 받을 수 있는 지원을 보여줘", state=state).json()
        self.assertEqual(seoul_turn["state"]["regionScope"], "seoul")
        self.assertEqual({row["id"] for row in seoul_turn["recommendation"]["results"]}, {"scope-national", "scope-seoul"})

        sejong_turn = self.post(message="세종 혜택으로 바꿔줘", state=seoul_turn["state"]).json()
        self.assertEqual(sejong_turn["state"]["regionScope"], "sejong")
        self.assertEqual({row["id"] for row in sejong_turn["recommendation"]["results"]}, {"scope-national", "scope-sejong"})

        retained_turn = self.post(message="신청 방법도 설명해줘", state=sejong_turn["state"]).json()
        self.assertEqual(retained_turn["state"]["regionScope"], "sejong")
        self.assertNotIn("residenceRegion", retained_turn["state"]["profile"])

    def test_chat_rejects_a_campus_outside_the_fixed_sejong_scope(self):
        response = self.post(state={"education": {
            "universityId": "0000069", "universityName": "고려대학교 서울캠퍼스",
        }})
        self.assertEqual(response.status_code, 422)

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
            {"suggestions": []},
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
            interest = self.post(action="confirm", state=proposal["proposal"]).json()
            confirmed = self.post(action="continue", state=interest["state"]).json()
        self.assertEqual([item["label"] for item in confirmed["question"]["suggestedReplies"]], ["4구간", "모름"])
        self.assertEqual(confirmed["state"]["profile"], BASIC)
        self.assertEqual(self.model.call_count, 3)
        self.assertGreaterEqual(self.model.call_args_list[2].kwargs["read_timeout"], 2)
        self.assertLessEqual(self.model.call_args_list[2].kwargs["read_timeout"], 15)
        self.assertEqual(self.model.call_args_list[2].args[0]["officialSources"], [source])

    def test_suggestion_text_must_match_answer_value(self):
        self.model.side_effect = [
            {"intent": {"action": "recommend", "profile": BASIC,
                        "quotes": {"studentStatus": "재학생", "age": "23세", "citizenship": "대한민국"}}},
            {"suggestions": []},
            {"suggestions": [
                {"label": "4구간", "text": "11구간이에요.", "answerValue": 4,
                 "basisIds": ["national-scholarship-1:rule:2"]},
                {"label": "4구간", "text": "4구간이에요.", "answerValue": 4,
                 "basisIds": ["national-scholarship-1:rule:2"]},
            ]},
        ]
        proposal = self.post().json()
        interest = self.post(action="confirm", state=proposal["proposal"]).json()
        confirmed = self.post(action="continue", state=interest["state"]).json()
        self.assertEqual(confirmed["question"]["suggestedReplies"], [{
            "label": "4구간", "text": "4구간이에요."
        }])

    def test_suggestion_failure_keeps_direct_input_available(self):
        self.model.side_effect = [
            {"intent": {"action": "recommend", "profile": BASIC,
                        "quotes": {"studentStatus": "재학생", "age": "23세", "citizenship": "대한민국"}}},
            {"suggestions": []},
            {"suggestions": [{"label": "범위 밖", "text": "11구간", "answerValue": 11, "basisIds": ["not-allowed"]}]},
        ]
        proposal = self.post().json()
        interest = self.post(action="confirm", state=proposal["proposal"]).json()
        confirmed = self.post(action="continue", state=interest["state"]).json()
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
        state = {"profile": {**BASIC, "incomeBracket": "unknown", "gradeScore": 0, "participatingRegion": False,
                             "housing": "unknown", "ownsHome": "unknown"}, "queryConfirmed": True}
        response = self.post(state=state, message="아까 부탁한 건 어떻게 됐어?")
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
        state = {"profile": {**BASIC, "incomeBracket": "unknown", "gradeScore": "unknown", "participatingRegion": True,
                             "housing": "unknown", "ownsHome": "unknown"}, "queryConfirmed": True}
        self.model.return_value = {"intent": {"action": "recommend", "filters": {"category": "교통"}, "sort": "deadline"}}
        result = self.post(state=state).json()
        self.assertEqual(result["recommendation"]["count"], 1)
        self.assertEqual(result["recommendation"]["results"][0]["id"], "k-pass")
        self.model.return_value = {"intent": {"action": "explain", "benefitId": "k-pass"}}
        result = self.post(state=state).json()
        self.assertEqual({row["id"] for row in result["recommendation"]["results"]}, {"k-pass", "national-scholarship-1", "national-work-study", "youth-rent-2026", "ku-office", "apple-education"})
        self.assertTrue(any(row["id"] == "k-pass" and row["applyUrl"] == "https://korea-pass.kr/" for row in result["recommendation"]["results"]))
        self.model.return_value = {"intent": {"action": "recommend", "filters": {"provider": "invented"}}}
        self.assertEqual(self.post(state=state).json()["kind"], "message")

    def test_input_validation_and_database_failure(self):
        for body in [{"message": ""}, {"message": "a" * 1001}, {"message": "hi", "state": {"profile": {"age": True}}},
                     {"message": "hi", "userId": "other"}]:
            self.assertEqual(self.client.post("/api/chat", json=body).status_code, 422)
        with patch.object(recommendations.mysql, "list_active_benefits", side_effect=RuntimeError()):
            self.assertEqual(self.post().status_code, 503)

    def test_reset_is_a_proposal_and_ambiguous_benefit_is_clarified(self):
        state = {"profile": BASIC, "queryConfirmed": True}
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

    def test_chat_discovery_and_followups_without_provider(self):
        self.model.side_effect = TimeoutError()
        with patch.object(recommendations, 'embed_query', side_effect=RuntimeError):
            state = {'profile': BASIC}
            for message, expected in [
                ('K-패스가 뭐야?', '대중교통'),
                ('판정 근거 말고 그게 뭔지 설명해줘', '환급'),
                ('그거 준비물은?', '카드'),
                ('어떻게 신청해?', '회원가입'),
            ]:
                response = self.post(message=message, state=state).json()
                self.assertIn(expected, response['message'])
                self.assertNotIn('판정 근거', response['message'])
                self.assertEqual(response['state']['focusedBenefitId'], 'k-pass')
                state = response['state']
            response = self.post(message='전자기기를 좀 싸게 사고 싶어', state=state).json()
            self.assertEqual([item['id'] for item in response['recommendation']['results']], ['apple-education'])
            response = self.post(message='통학비가 부담돼', state=response['state']).json()
            self.assertEqual(response['question']['field'], 'participatingRegion')
            self.assertEqual(response['recommendation']['count'], 1)
            response = self.post(message='네', state=response['state']).json()
            self.assertEqual(response['recommendation']['results'][0]['status'], 'eligible')
            comparison = self.post(message='국가장학금이랑 국가근로장학금 차이가 뭐야?', state=response['state']).json()
            self.assertEqual(len(comparison['state']['comparisonIds']), 2)
            self.assertIn('등록금', comparison['message'])
            self.assertIn('근로', comparison['message'])

    def test_retain_focus_and_no_false_hits_on_topic_change(self):
        self.model.return_value = {"intent": {"action": "discover"}}
        with patch.object(recommendations, "embed_query", side_effect=RuntimeError):
            start = self.post(message="서울 교통비", state={"profile": BASIC}).json()
            self.assertEqual(start["question"]["field"], "participatingRegion")
            self.assertEqual(start["recommendation"]["count"], 2)
            overview = self.post(message="K-패스가 뭐야?", state=start["state"]).json()
            answer = self.post(message="네", state=overview["state"]).json()
            docs = self.post(message="그거 신청하려면 뭘 준비해야 해?", state=answer["state"]).json()
            self.assertEqual(docs["references"][0]["id"], "k-pass")
            self.assertIn("회원가입", docs["message"])
            self.assertIn("휴대전화", docs["message"])
            moved = self.post(message="서울 말고 세종으로 바꿔줘", state=docs["state"]).json()
            self.assertEqual(moved["recommendation"]["count"], 1)
            self.assertEqual(moved["state"]["regionScope"], "sejong")
            unrelated = self.post(message="항공권 할인", state=moved["state"]).json()
            self.assertFalse(unrelated["recommendation"]["results"])
            self.assertNotIn("focusedBenefitId", unrelated["state"])
            self.assertNotIn("question", unrelated)

    def test_ambiguous_pronoun_does_not_accept_a_guessed_id(self):
        self.model.return_value = {"intent": {"action": "application", "benefitId": "k-pass"}}
        reply = self.post(message="그거 신청 방법은?", state={
            "profile": BASIC, "query": "장학금", "queryConfirmed": True,
        }).json()
        self.assertEqual(reply["kind"], "message")
        self.assertNotIn("K-패스", reply["message"])
        self.assertIn("국가근로", reply["message"])

    def test_question_recovery_preserves_context(self):
        state = {"profile": BASIC, "query": "장학금", "queryConfirmed": True}
        for text in ("1 0", "-1", "0", "11구간", "월급 200만원", "4.3점", "서울 살아", "ㅎㅎㅎ"):
            turn = self.post(message=text, state=state).json()
            self.assertEqual(turn["blocks"][0]["type"], "validation", text)
            state = turn["state"]
            self.assertEqual(state["profile"], BASIC)
            self.assertEqual(state["regionScope"], "national")
            self.assertNotIn("askedCount", state)
        self.assertEqual(state["retryCount"], 2)
        self.assertEqual(self.post(message="왜 물어봐?", state=state).json()["blocks"][0]["type"], "hint")
        self.model.assert_not_called()
        for value in ["10구간", "가구간", "마구간"]:
            result = self.post(message=value, state=state).json()
            self.assertNotIn("retryCount", result["state"])
            self.assertEqual(result["state"]["profile"]["incomeBracket"], 10 if value == "10구간" else value[0])
        for value in ["4.3점", "101", "8구간", "-1"]:
            self.assertEqual(self.post(message=value, state=result["state"]).json()["blocks"][0]["type"], "validation")
        self.assertEqual(self.post(action="continue", state=state).json()["state"]["profile"]["incomeBracket"], "unknown")

    def test_information_blocks(self):
        response = self.post(message="K-패스 신청 방법이랑 서류", state={"profile": BASIC}).json()
        self.assertEqual({b["type"] for b in response["blocks"]}, {"application", "documents"})
        steps = next(b["lines"] for b in response["blocks"] if b["type"] == "application")
        self.assertEqual(len(steps), 4)

    def test_band_does_not_guess_legacy_threshold(self):
        state = {"profile": {**BASIC, "incomeBracket": "가", "gradeScore": 90},
                 "query": "국가장학금", "queryConfirmed": True}
        result = self.post(action="confirm", state=state).json()["recommendation"]["results"][0]
        self.assertIn({"text": "새 학자금 지원구간 기준 정보 확인 필요", "tone": "pending"}, result["reasons"])

    def test_query_and_boolean_recovery(self):
        turn = self.post(message="ㅋㅋㅋ", state={"profile": BASIC}).json()
        self.assertEqual(turn["question"]["field"], "query")
        state = {"profile": BASIC, "query": "교통비", "queryConfirmed": True}
        for message in ("네 아니요", "999", "애매해요"):
            turn = self.post(message=message, state=state).json()
            self.assertEqual(turn["blocks"][0]["type"], "validation")
            self.assertEqual(turn["state"]["profile"], BASIC)

    @patch("dondream_api.services.official_search.imported_references")
    def test_official_only_followup_uses_server_facts(self, lookup):
        lookup.return_value = [{"code": "149200005023", "name": "청년 국가기술자격시험 응시료 지원",
            "source": "gov24", "url": "https://plus.gov.kr/portal/example", "provider": "고용노동부",
            "checked": "2026-12-13", "facts": json.dumps({"target": "만 34세이하 청년", "method": "큐넷 신청"})}]
        turn = self.post(message="서울 자격증 응시료 지원", state={"profile": BASIC}).json()
        self.assertEqual(turn["recommendation"]["count"], 0)
        self.assertEqual(turn["official"][0]["check"], "만 34세 이하 일치")
        turn = self.post(message="첫 번째 신청 방법", state=turn["state"]).json()
        self.assertIn("큐넷 신청", turn["message"])
        self.assertEqual(turn["blocks"][0]["type"], "application")
        self.assertEqual(lookup.call_args.args, ("응시료", "seoul"))
        self.model.assert_not_called()
