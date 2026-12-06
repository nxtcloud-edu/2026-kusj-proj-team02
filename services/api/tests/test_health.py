import unittest

from fastapi.testclient import TestClient

from dondream_api.main import create_app


class HealthRouteTests(unittest.TestCase):
    def test_health_route(self):
        with TestClient(create_app()) as client:
            response = client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "service": "dondream-api"})


if __name__ == "__main__":
    unittest.main()
