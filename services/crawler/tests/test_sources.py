import unittest
from unittest.mock import patch, Mock
from dondream_crawler.content import clean_html, chunks
from dondream_crawler.main import fetch_page


class OfficialSourceTests(unittest.TestCase):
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
