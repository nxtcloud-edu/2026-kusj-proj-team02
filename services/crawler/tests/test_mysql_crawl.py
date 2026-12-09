"""Real MySQL transactions; HTTP and Bedrock are isolated test doubles."""
import json
import os
import unittest
from unittest.mock import patch, Mock
from uuid import uuid4
from dondream_crawler import main


@unittest.skipUnless(os.getenv('TEST_DATABASE_URL'), 'TEST_DATABASE_URL is not configured')
class CrawlMySQLTests(unittest.TestCase):
    def test_failed_embedding_rolls_back_document_and_retry_succeeds(self):
        self.enterContext(patch.dict(os.environ, {'DATABASE_URL': os.environ['TEST_DATABASE_URL']}))
        # Unique URL avoids modifying reviewed data; remove only test-owned source/run rows.
        url = 'https://example.test/' + str(uuid4())
        sources = [{'url': url, 'title': 'test', 'benefit_slug': 'k-pass'}]
        self.enterContext(patch.object(main, 'CATALOG', Mock(read_text=lambda **_: json.dumps(sources))))
        self.enterContext(patch.object(main.boto3, 'client'))
        self.enterContext(patch.object(main.httpx, 'get', return_value=Mock(text='<main>' + '가' * 1800 + '</main>', status_code=200)))
        vector = [1.0] + [0.0] * 1023
        embed = self.enterContext(patch.object(main, 'embedding', side_effect=[vector, RuntimeError('model failure')]))
        with main.connect_database() as conn, conn.cursor() as cursor:
            cursor.execute('SELECT id FROM crawl_runs')
            before_runs = {r[0] for r in cursor.fetchall()}
        try:
            with self.assertLogs(main.LOGGER, level='ERROR'):
                main.crawl()
            with main.connect_database() as conn, conn.cursor() as cursor:
                cursor.execute('SELECT COUNT(*) FROM source_documents WHERE source_url=%s', (url,))
                self.assertEqual(cursor.fetchone()[0], 0)
            embed.side_effect = None
            embed.return_value = vector
            main.crawl()
            main.crawl()
            with main.connect_database() as conn, conn.cursor() as cursor:
                cursor.execute('SELECT COUNT(*) FROM source_documents WHERE source_url=%s', (url,))
                self.assertEqual(cursor.fetchone()[0], 1)
                cursor.execute('''SELECT COUNT(*) FROM document_chunks dc JOIN source_documents sd
                                ON sd.id=dc.document_id WHERE sd.source_url=%s''', (url,))
                self.assertGreater(cursor.fetchone()[0], 1)
                cursor.execute('SELECT id,status FROM crawl_runs')
                statuses = [r[1] for r in cursor.fetchall() if r[0] not in before_runs]
                self.assertCountEqual(statuses, ['failed', 'succeeded', 'succeeded'])
        finally:
            with main.connect_database() as conn, conn.cursor() as cursor:
                cursor.execute('DELETE FROM source_documents WHERE source_url=%s', (url,))
                cursor.execute('SELECT id FROM crawl_runs')
                for row in cursor.fetchall():
                    if row[0] not in before_runs:
                        cursor.execute('DELETE FROM crawl_runs WHERE id=%s', row)
                conn.commit()
