import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from dondream_api.main import create_app
from dondream_api.services import education_lookup


class EducationLookupTests(unittest.TestCase):
    def setUp(self):
        education_lookup._major_catalog.cache_clear()

    def tearDown(self):
        education_lookup._major_catalog.cache_clear()

    def test_major_api_is_bound_to_the_official_sejong_campus_code(self):
        xml = """<response><body><items><item>
          <kediMjrId>U04080100292</kediMjrId><korMjrNm>컴퓨터융합소프트웨어학과</korMjrNm>
          <schlMjrStatNm>기존</schlMjrStatNm>
        </item><item><kediMjrId>U04080300168</kediMjrId><korMjrNm>컴퓨터정보학과</korMjrNm>
          <schlMjrStatNm>폐과</schlMjrStatNm>
        </item><item><kediMjrId>U04080300169</kediMjrId><korMjrNm>컴퓨터융합전공</korMjrNm>
          <schlMjrStatNm>통합</schlMjrStatNm></item></items></body></response>""".encode()
        response = SimpleNamespace(content=xml, raise_for_status=lambda: None)
        settings = SimpleNamespace(data_go_kr_service_key="test-key", data_go_kr_survey_year="2025")
        with patch.object(education_lookup, "get_settings", return_value=settings), \
                patch.object(education_lookup.httpx, "get", return_value=response) as get:
            result = education_lookup.search_majors("컴퓨터")

        self.assertEqual(result, [{"id": "U04080100292", "name": "컴퓨터융합소프트웨어학과"}])
        url = get.call_args.args[0]
        params = get.call_args.kwargs["params"]
        self.assertEqual(url, education_lookup.MAJOR_URL)
        self.assertEqual(params["schlId"], "0000070")
        self.assertEqual(params["schlKrnNm"], "고려대학교(세종)")
        self.assertEqual(params["svyYr"], "2025")
        self.assertEqual(params["serviceKey"], "test-key")

    def test_http_contract_has_only_the_fixed_campus_major_search(self):
        client = TestClient(create_app())
        with patch("dondream_api.api.routes.search_majors", return_value=[{"id": "1", "name": "컴퓨터학과"}]) as search:
            response = client.get("/api/education/majors", params={"q": "컴퓨터"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"results": [{"id": "1", "name": "컴퓨터학과"}]})
        search.assert_called_once_with("컴퓨터")
        self.assertEqual(client.get("/api/education/universities", params={"q": "고려"}).status_code, 404)

    def test_missing_data_portal_key_stays_an_optional_lookup_failure(self):
        client = TestClient(create_app())
        with patch("dondream_api.api.routes.search_majors", side_effect=education_lookup.EducationLookupUnavailable):
            response = client.get("/api/education/majors", params={"q": "컴퓨터"})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"detail": "education lookup unavailable"})


if __name__ == "__main__":
    unittest.main()
