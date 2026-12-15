import unittest
from dondream_crawler.notice_facts import extract


class Extraction(unittest.TestCase):
    def test_anchor_and_source(self):
        notes=extract([("body","신청 대상 학부생"),("document","신청 기간 2026.12.14~2026.12.20 제출서류는 신청서")])
        self.assertEqual(notes["target"]["source"],"body")
        self.assertEqual(notes["period"]["source"],"document")
        self.assertIn("신청서",notes["documents"]["quote"])
        self.assertNotIn("benefit",notes)

    def test_no_inference_from_headline(self):
        self.assertEqual(extract([("body","장학생 모집 공고")]),{})

    def test_multiple_excerpts(self):
        fields=extract([("body","선발기준 면접 졸업 예정자는 제외"),("file","선발기준 성적 배정 인원 2명")])
        self.assertEqual([p["source"] for p in fields["selection"]["passages"]],["body","file"])
        self.assertIn("2명",fields["quota"]["quote"])
        self.assertIn("예정",fields["exceptions"]["quote"])

    def test_public_xlsx(self):
        from io import BytesIO
        from zipfile import ZipFile
        from dondream_crawler.notice_facts import worksheet
        data=BytesIO()
        with ZipFile(data,"w") as f:
            f.writestr("xl/sharedStrings.xml","<sst><si><t>배정 인원</t></si></sst>")
            f.writestr("xl/worksheets/sheet1.xml",'<sheet><row><c t="s"><v>0</v></c><c><v>3</v></c></row></sheet>')
        with ZipFile(data) as f:
            self.assertEqual(worksheet(f),"배정 인원 3")
