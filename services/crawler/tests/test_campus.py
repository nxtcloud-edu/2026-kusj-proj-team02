import json
from unittest import TestCase
from dondream_crawler.campus import notices, detail, BOARDS


class CampusImportTests(TestCase):
    def test_image_notice_has_accessible_text(self):
        body,_ = detail("ku", '<div class="board-view"><div class="txt"><img alt="신청 대상  재학생"><img alt="신청 대상 재학생"></div></div>'.encode())
        self.assertEqual(body,"신청 대상 재학생")

    def test_rss_board_and_host(self):
        xml = """<rss><item><title>장학 모집}</title><pubDate>2026-12-01</pubDate>
            <link>/bbs/koreaSejong/659/123/artclView.do</link></item>
            <item><link>https://example.com/notices</link></item></rss>"""
        rows = list(notices("ku", xml))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][:5], ("ku-123","ku","장학 모집","2026-12-01",BOARDS["ku"]+"123/artclView.do"))
        self.assertFalse(list(notices("env", xml)))

    def test_only_school_downloads(self):
        body, files = detail("ku", """<div class="board-view"><div class="txt">신청 안내</div>
            <div class="attachment"><a href="/bbs/koreaSejong/659/12/download.do">양식</a>
            <a href="https://example.com/form">기타</a></div></div>""")
        self.assertEqual(body, "신청 안내")
        self.assertEqual(json.loads(files), [{"name":"양식","url":BOARDS["ku"]+"12/download.do"}])
        with self.assertRaises(ValueError):
            detail("ku", "<html></html>")

    def test_program_notices(self):
        for board, purpose in [("career","인턴 모집"),("academic","교환학생 파견 선발"),
                               ("general","해외파견 공고"),("campus","비교과 프로그램")]:
            link=BOARDS[board]+"42/artclView.do"
            xml=f"<rss><item><title>{purpose}</title><pubDate>2026-01-01</pubDate><link>{link}</link></item></rss>"
            self.assertEqual(list(notices(board,xml))[0][4],link)
            self.assertFalse(list(notices(board,xml.replace(purpose,"건물 점검 안내"))))

    def test_html_department_paths(self):
        from dondream_crawler.departments import listing
        base = BOARDS["secu173"]
        html = """<table><tr><td><a href="/bbs/secu/173/267486/artclView.do">정보보호특성화대학 신입생 모집</a></td>
        <td>2026.03.11</td></tr></table>"""
        self.assertEqual(list(listing(base,html))[0][0],"267486")
        self.assertFalse(list(listing(base,html.replace("/bbs/","https://example.org/bbs/"))))
        self.assertFalse(list(listing(base,html.replace("/173/","/1010/"))))
