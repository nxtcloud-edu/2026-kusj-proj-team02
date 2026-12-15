import json
import os
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

import pymysql
from uuid import uuid4
import unittest

from dondream_api.repositories import mysql
from dondream_api.core.config import get_settings


@unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "TEST_DATABASE_URL is not configured")
class MySQLIntegrationTests(unittest.TestCase):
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
        benefits = mysql.list_active_benefits()

        fixture = Path(__file__).resolve().parents[3] / "apps/web/src/domain/benefits/catalog.json"
        expected = json.loads(fixture.read_text())
        self.assertEqual({row["id"]: row for row in benefits}, {row["id"]: row for row in expected})
        self.assertEqual(len(benefits), 8)
        self.assertTrue(all(item["officialUrl"].startswith("https://") for item in benefits))

    def test_long_korean_official_document_is_storable(self):
        # 80 chunks of 900 chars can exceed TEXT's 65,535 bytes in UTF-8 Korean.
        text = "가" * 62_000
        with mysql.connection() as conn, conn.cursor() as cursor:
            try:
                cursor.execute("""INSERT INTO source_documents
                    (id,benefit_id,source_url,title,content_hash,raw_text,http_status)
                    SELECT %s,id,official_url,name,%s,%s,200 FROM benefit_programs WHERE slug='k-pass'""",
                               (str(uuid4()), "long-" + str(uuid4())[:50], text))
                cursor.execute("SELECT MAX(CHAR_LENGTH(raw_text)) AS n FROM source_documents")
                self.assertEqual(cursor.fetchone()["n"], len(text))
            finally:
                conn.rollback()

    def test_invalid_catalog_updates_rejected(self):
        fields = {
            "slug": ["bad slug"],
            "official_url": ["http://unverified.example"],
            "application_period": ['{}', '{"type":"other"}', '{"type":"range","start":"2027-01-01","end":"2026-12-31"}'],
            "eligibility_rules": [json.dumps([{"field": field, "op": op, "value": value, "label": "검증"}])
                                  for field, op, value in [("age", "gte", True),
                                                          ("ownsHome", "eq", 1), ("unknown", "eq", "abc"),
                                                          ("age", "oneOf", []), ("age", "bad", 2)]],
        }
        with mysql.connection() as conn, conn.cursor() as cursor:
            for column, values in fields.items():
                for value in values:
                    with self.subTest(column=column, value=value), self.assertRaises(pymysql.MySQLError):
                        cursor.execute(f"UPDATE benefit_programs SET {column} = %s WHERE slug='k-pass'", (value,))

    def test_invalid_cross_field_values_cannot_reach_recommendations(self):
        with mysql.connection() as conn, conn.cursor() as cursor:
            for field, value in [
                ('eligibility_rules', json.dumps([dict(field='age', op='between', value=[34,19], label='범위')])),
                ('application_period', '{"type":"range","start":"2026-02-31","end":"2026-12-31"}'),
            ]:
                cursor.execute(f"UPDATE benefit_programs SET {field}=%s WHERE slug='k-pass'", (value,))
                with self.assertRaises(ValueError):
                    mysql.read_catalog(cursor)
                conn.rollback()

    def test_search_uses_latest_official_unique_chunks(self):
        vector = [1.0] + [0.0] * 1023
        orthogonal = [0.0, 1.0] + [0.0] * 1022
        with mysql.connection() as conn, conn.cursor() as cursor:
            try:
                # Keep the synthetic timeline independent of current local imports.
                # This transaction is rolled back in finally.
                cursor.execute("""UPDATE source_documents sd JOIN benefit_programs bp ON sd.benefit_id=bp.id
                               SET sd.fetched_at='2019-01-01' WHERE bp.slug IN
                               ('k-pass','national-work-study','national-scholarship-1')""")
                def add(slug, suffix, year, entries, url=None):
                    document_id = str(uuid4())
                    cursor.execute("""INSERT INTO source_documents
                        (id,benefit_id,source_url,title,content_hash,raw_text,fetched_at,http_status)
                        SELECT %s,id, COALESCE(%s,official_url), name, %s, '', %s, 200 FROM benefit_programs
                        WHERE slug=%s""", (document_id, url, suffix, f"{year}-01-01", slug))
                    for i, (content, embedding) in enumerate(entries):
                        cursor.execute("""INSERT INTO document_chunks(document_id,chunk_index,content,embedding)
                                     VALUES(%s,%s,%s,%s)""", (document_id, i, content, json.dumps(embedding)))
                add("k-pass", "old", 2020, [("obsolete", vector)])
                add("k-pass", "new", 2026, [(text, vector) for text in ("A","A","B","C")] + [("weak", orthogonal)])
                add("k-pass", "other-url", 2027, [("unofficial", vector)], "https://example.org")
                add("national-work-study", "current", 2026, [("D", vector), ("weak", orthogonal)])
                add("national-scholarship-1", "inactive", 2026, [("inactive", vector)])
                cursor.execute("UPDATE benefit_programs SET is_active=false WHERE slug='national-scholarship-1'")
                with patch.object(mysql, "connection", return_value=nullcontext(conn)):
                    hits = mysql.semantic_search(vector)
                    self.assertEqual(len(hits), 3)
                    self.assertEqual(len({hit["excerpt"] for hit in hits}), 3)
                    self.assertTrue({h["excerpt"] for h in hits} <= {"A", "B", "C", "D"})
                    self.assertTrue(all(h["score"] == 1 for h in hits))
                    with patch.object(get_settings(), "search_top_k", 1):
                        self.assertEqual(mysql.semantic_search(vector), hits[:1])
            finally:
                conn.rollback()

    def test_official_context_uses_latest_source_matching_catalog_url(self):
        with mysql.connection() as conn, conn.cursor() as cursor:
            try:
                cursor.execute("SELECT id, official_url FROM benefit_programs WHERE slug='k-pass'")
                benefit = cursor.fetchone()
                official_url = benefit["official_url"]

                def add_document(source_url, fetched_at, suffix, contents):
                    document_id = str(uuid4())
                    cursor.execute("""INSERT INTO source_documents
                        (id,benefit_id,source_url,title,content_hash,raw_text,fetched_at,http_status)
                        VALUES(%s,%s,%s,%s,%s,%s,%s,200)""",
                        (document_id, benefit["id"], source_url, suffix, uuid4().hex, " ".join(contents), fetched_at))
                    for index, content in enumerate(contents):
                        cursor.execute("""INSERT INTO document_chunks(document_id,chunk_index,content,embedding)
                                     VALUES(%s,%s,%s,NULL)""", (document_id, index, content))

                add_document(official_url, "2098-01-01", "old official", ["old chunk"])
                add_document(official_url, "2099-01-01", "latest official", ["current one", "current two", "ignored third"])
                add_document("https://unofficial.example/k-pass", "2100-01-01", "newer unofficial", ["unofficial chunk"])
                with patch.object(mysql, "connection", return_value=nullcontext(conn)):
                    sources = mysql.official_context(["k-pass", "unknown-benefit"])

                self.assertEqual([source["excerpt"] for source in sources], ["current one", "current two"])
                self.assertTrue(all(source["sourceUrl"] == official_url for source in sources))
                self.assertTrue(all(source["benefitSlug"] == "k-pass" for source in sources))
                self.assertTrue(all(source["fetchedAt"] == "2099-01-01T00:00:00" for source in sources))
            finally:
                conn.rollback()


if __name__ == "__main__":
    unittest.main()
