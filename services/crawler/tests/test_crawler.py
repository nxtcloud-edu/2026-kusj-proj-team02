import unittest
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from dondream_crawler.content import clean_html, chunks


class CrawlerTests(unittest.TestCase):
    def test_removes_scripts(self):
        self.assertEqual(clean_html("<main>공식 안내<script>bad()</script></main>"), "공식 안내")

    def test_chunks_overlap_and_limit(self):
        output = chunks("가" * 2_000, size=900, overlap=100)
        self.assertEqual(len(output), 3)
        self.assertEqual(len(output[0]), 900)

    def test_short_official_body_is_not_saved_as_replacement(self):
        from dondream_crawler.main import crawl

        class Cursor:
            def __init__(self):
                self.statements = []
                self.next_row = None

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def execute(self, statement, _params=None):
                self.statements.append(statement)
                if 'GET_LOCK' in statement:
                    self.next_row = (1,)
                elif 'FROM benefit_programs' in statement:
                    self.next_row = ('benefit-id',)
                elif 'FROM source_documents' in statement:
                    self.next_row = None

            def fetchone(self):
                row, self.next_row = self.next_row, None
                return row

        class Connection:
            def __init__(self):
                self.db_cursor = Cursor()
                self.rollbacks = 0

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def cursor(self):
                return self.db_cursor

            def commit(self):
                pass

            def rollback(self):
                self.rollbacks += 1

        connection = Connection()
        response = Mock(status_code=200, text='<main>복지로</main>')
        with TemporaryDirectory() as directory:
            catalog = Path(directory) / 'sources.json'
            catalog.write_text(json.dumps([{
                'benefit_slug': 'youth-rent-2026',
                'url': 'https://www.bokjiro.go.kr/official',
                'title': '청년월세 지원사업 공식 안내',
            }]))
            with patch('dondream_crawler.main.CATALOG', catalog), \
                 patch('dondream_crawler.main.boto3.client'), \
                 patch('dondream_crawler.main.connect_database', return_value=connection), \
                 patch('dondream_crawler.main.fetch_page', return_value=response), \
                 patch('dondream_crawler.main.embedding', return_value=[1.0] * 1024):
                crawl()

        self.assertEqual(connection.rollbacks, 1)
        self.assertFalse(any('INSERT INTO source_documents' in sql for sql in connection.db_cursor.statements))


if __name__ == "__main__":
    unittest.main()
