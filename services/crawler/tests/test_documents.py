import io
from unittest import TestCase
from zipfile import ZipFile
from unittest.mock import patch
from dondream_crawler.documents import parse, hwp_text, html_text


def archive(items):
    buf=io.BytesIO()
    with ZipFile(buf,"w") as doc:
        for key,value in items.items():
            doc.writestr(key,value)
    return buf.getvalue()


class Documents(TestCase):
    def test_hwp(self):
        body="선발 기준 백분위 85점".encode("utf-16le")
        self.assertIn("85점",hwp_text((67+(len(body)<<20)).to_bytes(4,"little")+body))

    def test_hwpx_and_zip(self):
        data=archive({"Contents/section0.xml":"<sec><p><t>지원 대상 재학생</t></p></sec>"})
        pages,status,reason=parse(archive({"요강.hwpx":data,"합격자명단.hwpx":data}),"docs.zip")
        self.assertEqual(status,"partial")
        self.assertIn("재학생",pages[0]["text"])
        self.assertIn("요강",pages[0]["location"])
        self.assertEqual(len(pages),1)

    def test_table(self):
        body=html_text("<table><tr><th>유형</th><th>금액</th></tr><tr><td>A</td><td>100만원</td></tr><tr><td>B</td><td>200만원</td></tr></table>")
        self.assertIn("유형 A",body)
        self.assertNotIn("200만원",body.splitlines()[0])

    def test_blocked(self):
        self.assertEqual(parse(b"anything","선발결과 명단.pdf")[1],"excluded")
        self.assertEqual(parse(b"broken","안내.pdf")[1],"failed")

    def test_scanned_pdf_late_page(self):
        from pypdf import PdfWriter
        pdf = PdfWriter()
        for _ in range(11):
            pdf.add_blank_page(width=72, height=72)
        buf = io.BytesIO()
        pdf.write(buf)
        with patch("dondream_crawler.documents.ocr", side_effect=[""] * 10 + ["선발 기준 면접 심사"]):
            pages, status, _ = parse(buf.getvalue(), "요강.pdf")
        self.assertEqual(status, "partial")
        self.assertEqual(pages[-1]["location"], "11쪽")
        self.assertEqual(pages[-1]["method"], "ocr")
