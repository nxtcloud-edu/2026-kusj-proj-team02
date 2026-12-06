import unittest
from dondream_crawler.content import clean_html, chunks


class CrawlerTests(unittest.TestCase):
    def test_removes_scripts(self):
        self.assertEqual(clean_html("<main>공식 안내<script>bad()</script></main>"), "공식 안내")

    def test_chunks_overlap_and_limit(self):
        output = chunks("가" * 2_000, size=900, overlap=100)
        self.assertEqual(len(output), 3)
        self.assertEqual(len(output[0]), 900)


if __name__ == "__main__":
    unittest.main()
