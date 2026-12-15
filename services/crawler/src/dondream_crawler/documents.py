"""Bounded offline extraction of public documents. Never run macros or follow embedded links."""
import io
from pathlib import Path
import re
import subprocess
import zlib
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import olefile
from bs4 import BeautifulSoup

LIMIT = 15_000_000
SENSITIVE = re.compile("명단|합격자|선발결과|선발자|지원자목록|신청자|개인정보|수혜자현황|대상자목록")
FORMATS = {".pdf",".hwp",".hwpx",".docx",".xlsx",".png",".jpg",".jpeg",".zip"}


def table(rows):
    if not rows:
        return ""
    headings = rows[0] if len(rows)>1 else []
    lines = [" | ".join(row) for row in rows[:1]]
    for row in rows[1:]:
        lines.append(" | ".join(((headings[i]+" ") if i<len(headings) else "")+value
                                for i,value in enumerate(row) if value))
    return "\n".join(lines)


def html_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.select("script,style,nav,footer,noscript"):
        tag.decompose()
    for t in soup.select("table"):
        t.replace_with(table([[c.get_text(" ",strip=True) for c in row.select("th,td")]
                              for row in t.select("tr")]))
    return soup.get_text("\n",strip=True)


def hwp_text(data):
    pos,lines=0,[]
    while pos+4<=len(data):
        header=int.from_bytes(data[pos:pos+4],"little")
        pos+=4
        length=header>>20
        if length==4095:
            length=int.from_bytes(data[pos:pos+4],"little")
            pos+=4
        if header & 1023 == 67:
            text=data[pos:pos+length].decode("utf-16le",errors="ignore")
            lines.append(re.sub(r"[\x00-\x1f]"," ",re.sub(r"[\x01-\x09\x0b\x0c\x0e-\x17].{7}"," ",text,flags=re.S)))
        pos+=length
    return "\n".join(lines)


def ocr(image):
    image.thumbnail((2200,3000))
    buf=io.BytesIO()
    image.convert("L").save(buf,format="PNG")
    result=subprocess.run(["tesseract","stdin","stdout","-l","kor+eng"],input=buf.getvalue(),
                          capture_output=True,timeout=25,check=True)
    return result.stdout.decode(errors="replace")


def xml(doc,path):
    raw=doc.read(path)
    if b"<!DOCTYPE" in raw or b"\x00" in raw:
        raise ValueError("invalid xml")
    return ET.fromstring(raw)


def office_text(root):
    def walk(el):
        tag=el.tag.split("}")[-1]
        if tag=="tbl":
            return table([[" ".join(c.itertext()).strip() for c in row.findall("{*}tc")]
                          for row in el.findall("{*}tr")])
        if tag=="t":
            return el.text or ""
        return "".join(walk(item) for item in el)+("\n" if tag=="p" else "")
    return walk(root)


def parse(data,name,*,nested=False, budget=None):
    ext=Path(name).suffix.lower()
    if SENSITIVE.search(re.sub(r"\s","",name)) or ext not in FORMATS:
        return [],"excluded","privacy_or_format"
    if len(data)>LIMIT:
        return [],"excluded","size"
    if budget is None:
        budget={"ocr":20,"bytes":50_000_000,"pages":100,"text":500_000}
    pages=[]
    reasons=set()

    def add(location,text,method="text"):
        if not text.strip():
            return
        if re.search(r"(학번|주민등록번호).{0,24}(성명|이름)|(?:성명|이름).{0,24}학번",text):
            reasons.add("personal_table")
            # Keep preceding instructions only. Never index form or roster rows.
            text=re.split(r"학번|주민등록번호|성명|이름",text,1)[0].strip()
            if len(text)<100 or not re.search(r"선발|신청|제출|지원",text):
                return
        text=re.sub(r"[\w.+-]+@[\w.-]+|01[016789][- ]?\d{3,4}[- ]?\d{4}|\d{6}-[1-4]\d{6}","[삭제]",text)
        if len(text)>budget["text"]:
            reasons.add("text_limit")
            text=text[:budget["text"]]
        budget["text"]-=len(text)
        if text.strip():
            pages.append(dict(location=location,text=text.strip(),method=method))

    try:
        stream=io.BytesIO(data)
        if ext==".hwp" and data.startswith(b"PK"):
            ext=".hwpx"
        if ext==".hwp":
            with olefile.OleFileIO(stream) as doc:
                flags=int.from_bytes(doc.openstream("FileHeader").read(40)[36:40],"little")
                if flags & 6:
                    return [],"excluded","protected"
                for path in doc.listdir():
                    if path[0]!="BodyText":
                        continue
                    raw=doc.openstream(path).read()
                    if flags&1:
                        raw=zlib.decompressobj(-15).decompress(raw,budget["bytes"]+1)
                    budget["bytes"]-=len(raw)
                    if budget["bytes"]<0:
                        reasons.add("size")
                        break
                    add(path[-1],hwp_text(raw))
                if not pages and doc.exists("PrvText"):
                    reasons.add("preview")
                    add("미리보기",doc.openstream("PrvText").read(96000).decode("utf-16le","ignore"),"preview")
        elif ext==".pdf":
            import pypdfium2 as pdf
            with pdf.PdfDocument(data) as doc:
                if len(doc)>budget["pages"]:
                    reasons.add("page_limit")
                for i in range(min(len(doc),budget["pages"])):
                    budget["pages"]-=1
                    page=doc[i]
                    try:
                        text=page.get_textpage().get_text_bounded()
                        method="text"
                        if len(text.strip())<50 and budget["ocr"] and max(page.get_size())>0:
                            budget["ocr"]-=1
                            image=page.render(scale=min(2.5,2400/max(page.get_size()))).to_pil()
                            text=ocr(image) or text
                            method="ocr"
                        if len(text.strip())<30:
                            reasons.add("sparse")
                        add(f"{i+1}쪽",text,method)
                    except Exception:
                        reasons.add("page_error")
                    finally:
                        page.close()
        elif ext in {".jpg",".jpeg",".png"}:
            from PIL import Image
            if budget["ocr"]<=0:
                return [],"failed","ocr_limit"
            budget["ocr"]-=1
            with Image.open(stream) as img:
                if img.width*img.height>30_000_000:
                    return [],"excluded","pixels"
                add("이미지",ocr(img),"ocr")
        else:
            with ZipFile(stream) as doc:
                budget["bytes"]-=sum(i.file_size for i in doc.infolist())
                if budget["bytes"]<0 or len(doc.infolist())>2000:
                    return [],"excluded","size"
                if ext==".zip":
                    for item in doc.infolist()[:50]:
                        if item.is_dir():
                            continue
                        if nested or item.filename.lower().endswith(".zip") or item.file_size>LIMIT or item.flag_bits&1:
                            reasons.add("skipped")
                            continue
                        parts,status,_=parse(doc.read(item),item.filename,nested=True,budget=budget)
                        if status!="read":
                            reasons.add("skipped")
                        for part in parts:
                            part["location"]=Path(item.filename).name+" · "+part["location"]
                            pages.append(part)
                    if len(doc.infolist())>50:
                        reasons.add("file_limit")
                elif ext==".xlsx":
                    shared=[]
                    if "xl/sharedStrings.xml" in doc.namelist():
                        shared=["".join(i.itertext()) for i in xml(doc,"xl/sharedStrings.xml")]
                    for path in doc.namelist():
                        if not re.fullmatch(r"xl/worksheets/sheet\d+\.xml",path):
                            continue
                        rows=[]
                        for row in xml(doc,path).findall(".//{*}row"):
                            cells=[]
                            for c in row.findall("{*}c"):
                                value="".join(c.itertext()) if c.get("t")=="inlineStr" else c.findtext("{*}v","")
                                if c.get("t")=="s":
                                    value=shared[int(value)]
                                col=0
                                for letter in re.match("[A-Z]*",c.get("r",""))[0]:
                                    col=col*26+ord(letter)-64
                                cells.extend([""]*max(0,min(200,col-1)-len(cells)))
                                cells.append(value)
                            if any(cells):
                                rows.append(cells)
                        add(Path(path).stem,table(rows))
                else:
                    for path in doc.namelist():
                        if re.fullmatch(r"Contents/section\d+\.xml|word/document\.xml",path):
                            add(Path(path).stem,office_text(xml(doc,path)))
    except Exception as exc:
        reasons.add(type(exc).__name__)
    return pages,("failed" if not pages else "partial" if reasons else "read"),",".join(sorted(reasons))[:100]
