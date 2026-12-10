import unittest
import json
from pathlib import Path
from unittest.mock import patch, Mock
from dondream_crawler.content import clean_html, chunks, require_official_document_text
from dondream_crawler.main import fetch_page


class OfficialSourceTests(unittest.TestCase):
    def test_allowlisted_urls_match_the_reviewed_benefit_catalog(self):
        root = Path(__file__).resolve().parents[3]
        sources = json.loads((root / 'services/crawler/src/dondream_crawler/sources.json').read_text())
        benefits = json.loads((root / 'apps/web/src/domain/benefits/catalog.json').read_text())
        self.assertEqual(
            {source['benefit_slug']: source['url'] for source in sources},
            {benefit['id']: benefit['officialUrl'] for benefit in benefits},
        )

    def test_site_roots_exclude_navigation_and_outer_noise(self):
        for host, root in [('www.kosaf.go.kr', 'content'), ('www.bokjiro.go.kr', 'contents'), ('main.kotsa.or.kr', 'contents')]:
            self.assertEqual(clean_html(f'<div>noise</div><div id="{root}"><nav>menu</nav><p>공식 안내</p></div>', f'https://{host}/'), '공식 안내')
        self.assertEqual(clean_html('<main>본문</main><div>잡음</div>'), '본문')

    def test_redirect_outside_allowlist_is_never_requested(self):
        redirect = Mock(status_code=302, headers={'location': 'http://169.254.169.254/latest/'})
        with patch('dondream_crawler.main.httpx.get', return_value=redirect) as get:
            with self.assertRaises(ValueError):
                fetch_page('https://www.kosaf.go.kr/', {'www.kosaf.go.kr'})
            self.assertEqual(get.call_count, 1)

    def test_oversize_document_does_not_silently_drop_chunks(self):
        with self.assertRaises(ValueError):
            chunks('가' * 100000)

    def test_short_document_is_one_chunk_without_overlap_only_tail(self):
        self.assertEqual(chunks('가' * 836), ['가' * 836])

    def test_official_body_minimum_length_is_enforced_at_200_characters(self):
        self.assertEqual(len(require_official_document_text('가' * 200)), 200)
        with self.assertRaisesRegex(ValueError, 'too short'):
            require_official_document_text('가' * 199)
