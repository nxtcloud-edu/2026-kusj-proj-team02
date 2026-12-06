import os
import unittest

from dondream_api.repositories import postgres
from dondream_api.core.config import get_settings


@unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "TEST_DATABASE_URL is not configured")
class PostgresIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_database_url = os.environ.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
        get_settings.cache_clear()

    @classmethod
    def tearDownClass(cls):
        if cls.previous_database_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = cls.previous_database_url
        get_settings.cache_clear()

    def test_bootstrapped_catalog_is_readable(self):
        benefits = postgres.list_active_benefits()

        self.assertEqual(len(benefits), 4)
        self.assertTrue(all(item["officialUrl"].startswith("https://") for item in benefits))


if __name__ == "__main__":
    unittest.main()
