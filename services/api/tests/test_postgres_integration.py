import json
import os
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

import psycopg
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

        fixture = Path(__file__).resolve().parents[3] / "apps/web/src/domain/benefits/catalog.json"
        expected = json.loads(fixture.read_text())
        self.assertEqual({row["id"]: row for row in benefits}, {row["id"]: row for row in expected})
        self.assertEqual(len(benefits), 4)
        self.assertTrue(all(item["officialUrl"].startswith("https://") for item in benefits))

    def test_invalid_catalog_updates_rejected(self):
        fields = {
            "slug": ["bad slug"],
            "official_url": ["http://unverified.example"],
            "application_period": ['{}', '{"type":"other"}', '{"type":"range","start":"2027-01-01","end":"2026-12-31"}'],
            "eligibility_rules": [json.dumps([{"field": field, "op": op, "value": value, "label": "검증"}])
                                  for field, op, value in [("age", "between", [34, 19]), ("age", "gte", True),
                                                          ("ownsHome", "eq", 1), ("unknown", "eq", "abc"),
                                                          ("age", "oneOf", []), ("age", "bad", 2)]],
        }
        with postgres.connection() as conn:
            for column, values in fields.items():
                for value in values:
                    with self.subTest(column=column, value=value), self.assertRaises(psycopg.IntegrityError):
                        with conn.transaction():
                            conn.execute(f"UPDATE benefit_programs SET {column} = %s WHERE slug='k-pass'", (value,))

    def test_search_uses_latest_official_unique_chunks(self):
        vector = [1.0] + [0.0] * 1023
        orthogonal = [0.0, 1.0] + [0.0] * 1022
        with postgres.connection() as conn:
            with conn.transaction(force_rollback=True):
                def add(slug, suffix, year, entries, url=None):
                    row = conn.execute("""INSERT INTO source_documents
                        (benefit_id,source_url,title,content_hash,raw_text,fetched_at,http_status)
                        SELECT id, COALESCE(%s,official_url), name, %s, '', %s::date, 200 FROM benefit_programs
                        WHERE slug=%s RETURNING id""", (url, suffix, f"{year}-01-01", slug)).fetchone()
                    for i, (content, embedding) in enumerate(entries):
                        conn.execute("""INSERT INTO document_chunks(document_id,chunk_index,content,embedding)
                                     VALUES(%s,%s,%s,%s::vector)""", (row["id"], i, content, json.dumps(embedding)))
                add("k-pass", "old", 2020, [("obsolete", vector)])
                add("k-pass", "new", 2026, [(text, vector) for text in ("A","A","B","C")] + [("weak", orthogonal)])
                add("k-pass", "other-url", 2027, [("unofficial", vector)], "https://example.org")
                add("national-work-study", "current", 2026, [("D", vector), ("weak", orthogonal)])
                add("national-scholarship-1", "inactive", 2026, [("inactive", vector)])
                conn.execute("UPDATE benefit_programs SET is_active=false WHERE slug='national-scholarship-1'")
                with patch.object(postgres, "connection", return_value=nullcontext(conn)):
                    hits = postgres.semantic_search(vector)
                    self.assertEqual(len(hits), 3)
                    self.assertEqual(len({hit["excerpt"] for hit in hits}), 3)
                    self.assertTrue({h["excerpt"] for h in hits} <= {"A", "B", "C", "D"})
                    self.assertTrue(all(h["score"] == 1 for h in hits))
                    with patch.object(get_settings(), "search_top_k", 1):
                        self.assertEqual(postgres.semantic_search(vector), hits[:1])


if __name__ == "__main__":
    unittest.main()
