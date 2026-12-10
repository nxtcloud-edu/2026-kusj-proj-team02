import json
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from dondream_api.main import create_app
from dondream_api.services import recommendations as service

TESTS = Path(__file__).parent
FIXTURE = json.loads((TESTS / "fixtures/conversation-contract.json").read_text())
CATALOG = json.loads((TESTS.parents[2] / "apps/web/src/domain/benefits/catalog.json").read_text())


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.enterContext(TestClient(self.app))
        self.load = self.enterContext(patch.object(service, "load_catalog", return_value=CATALOG))
        self.enterContext(patch.object(service, "embed_query"))
        self.search = self.enterContext(patch.object(service.mysql, "semantic_search"))
        self.search.return_value = FIXTURE["turns"][3]["response"]["evidence"]
        self.enterContext(patch.object(service, "date")).today.return_value = date.fromisoformat(FIXTURE["asOf"])

    def test_replay_each_turn_and_filter_for_guest(self):
        for _ in range(1):
            for turn in FIXTURE["turns"]:
                response = self.client.post("/api/recommend/step", json=turn["request"])
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), turn["response"])
                if turn["response"]["stage"] == "results":
                    single = self.client.post("/api/recommend", json=turn["request"])
                    self.assertEqual(single.json(), {k: v for k, v in turn["response"].items() if k != "stage"})

    def test_error_contract(self):
        req = FIXTURE["turns"][0]["request"]
        explain = {"profile": req["profile"], "results": [{"id": "k-pass"}]}
        api = "/api/ai/explain"
        with patch("dondream_api.api.routes.invoke_explainer", side_effect=RuntimeError):
            self.assertEqual(self.client.post(api, json=explain).status_code, 502)
        self.assertEqual(self.client.post(api, json={**explain, "results": [{"id": "removed"}]}).status_code, 422)
        self.assertEqual(self.client.post(api, json={**explain, "evidence": [{"text": "a"*21000}]}).status_code, 413)
        self.load.side_effect = ConnectionError
        for path, body in [("/api/recommend", req), ("/api/recommend/step", req), (api, explain)]:
            res = self.client.post(path, json=body)
            self.assertEqual((res.status_code, res.json()), (503, {"detail": "benefit database unavailable"}))

    def test_direct_profile_endpoints_reject_coercion_invalid_enums_and_extra_fields(self):
        profile = FIXTURE["turns"][3]["request"]["profile"]
        endpoints = [
            ("/api/recommend", {"profile": profile}),
            ("/api/ai/explain", {"profile": profile, "results": [{"id": "k-pass"}]}),
        ]
        invalid_profiles = [
            {**profile, "age": "23"},
            {**profile, "studentStatus": "auditor"},
            {**profile, "incomeBracket": True},
            {**profile, "unexpected": "value"},
        ]
        for endpoint, body in endpoints:
            for invalid in invalid_profiles:
                with self.subTest(endpoint=endpoint, profile=invalid):
                    self.assertEqual(self.client.post(endpoint, json={**body, "profile": invalid}).status_code, 422)

    def test_openapi_describes_turns_and_scoped_evidence(self):
        schema = self.client.get("/openapi.json").json()
        step = schema["paths"]["/api/recommend/step"]["post"]["responses"]
        union = step["200"]["content"]["application/json"]["schema"]
        self.assertEqual(set(union["discriminator"]["mapping"]), {"question", "results"})
        self.assertTrue({"422", "503"} <= step.keys())
        evidence = schema["components"]["schemas"]["OfficialEvidence"]
        self.assertTrue({"benefitSlug", "chunkId", "sourceUrl", "fetchedAt"} <= set(evidence["required"]))
