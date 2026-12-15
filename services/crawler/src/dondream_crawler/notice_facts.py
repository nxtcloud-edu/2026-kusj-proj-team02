"""Incremental extraction from the campus allowlist. Never infer eligibility."""
import io
import json
import logging
import re
import time
from datetime import datetime, timedelta
from html import unescape
from urllib.parse import urlsplit
from pathlib import Path
import os
from zipfile import ZipFile
from xml.etree import ElementTree

import olefile

import httpx
from dotenv import load_dotenv
from pypdf import PdfReader

from .campus import BOARDS, KST, connect_database, detail, digest

VERSION = 4
FIELDS = {
    "target": r"(?:신청|지원|선발|모집)\s*(?:자격|대상|요건)|지원자격",
    "period": r"(?:신청|접수|모집|제출)\s*(?:기간|기한|일시|마감|일정)",
    "benefit": r"장학\s*금액|장학금액|지원\s*(?:내용|규모|금액|사항)|지급액",
    "documents": r"구비\s*서류|제출\s*서류",
    "method": r"(?:신청|접수|제출)\s*(?:방법|절차)",
    "contact": r"문의처|담당부서|문의\s*[:：]",
    "major": r"소속학과|심화전공|이중전공|융합전공|[가-힣]{2,}학과\s*(?:재학|소속|학생)",
    "year": r"[1-4]\s*학년|이수\s*학기|[1-8]\s*학기\s*(?:기?수료|이수)",
    "track": r"심화전공|이중전공|융합전공|기본전공|전공트랙",
    "selection": r"(?:자체|선발|평가|심사)\s*(?:기준|방식|순위|배점)|면접|우선\s*선발",
    "quota": r"(?:배정|모집|선발)\s*(?:인원|규모|정원)|정원",
    "exceptions": r"졸업\s*예정|지원\s*제외|참여\s*제한|중복\s*수혜|신청\s*불가",
    "conditions": r"소득구간|지원구간|평점평균|백분위|거주지"
}


def extract(sources):
    result = {}
    for name, raw in sources:
        body = " ".join(unescape(raw).replace("\x00", " ").split())
        for field, pattern in FIELDS.items():
            end = 0
            for match in re.finditer(pattern,body):
                if match.start() < end:
                    continue
                end = match.end()+150
                excerpt = {"source":name,"quote":body[max(0,match.start()-30):end]}
                entry = result.setdefault(field,{**excerpt,"passages":[]})
                if len(entry["passages"]) >= 3:
                    break
                entry["passages"].append(excerpt)
    return result


def worksheet(doc):
    remaining = 2_000_000
    def xml(path):
        nonlocal remaining
        with doc.open(path) as source:
            raw = source.read(remaining+1)
        remaining -= len(raw)
        if remaining < 0 or b"<!DOCTYPE" in raw or b"\\x00" in raw:
            raise ValueError("unsupported worksheet")
        return ElementTree.fromstring(raw)
    shared = []
    if "xl/sharedStrings.xml" in doc.namelist():
        shared = ["".join(i.itertext()) for i in xml("xl/sharedStrings.xml")]
    lines = []
    sheets = [n for n in doc.namelist() if re.fullmatch(r"xl/worksheets/sheet[0-9]+\.xml",n)]
    for path in sheets[:4]:
        for row in xml(path).findall(".//{*}row"):
            cells = []
            for c in row.findall("{*}c"):
                value = "".join(c.itertext()) if c.get("t")=="inlineStr" else c.findtext("{*}v","")
                if c.get("t")=="s":
                    value = shared[int(value)] if value.isdigit() and int(value)<len(shared) else ""
                cells.append(value)
            lines.append(" ".join(cells))
    return "\\n".join(lines)[:48000].strip()


def read_document(client, url):
    with client.stream("GET", url) as response:
        response.raise_for_status()
        data = bytearray()
        for chunk in response.iter_bytes(65536):
            data.extend(chunk)
            if len(data)>8_000_000:
                return ""
    stream = io.BytesIO(data)
    if olefile.isOleFile(stream):
        stream.seek(0)
        with olefile.OleFileIO(stream) as doc:
            if not doc.exists("PrvText"):
                return ""
            return doc.openstream("PrvText").read(96000).decode("utf-16le",errors="replace").strip()
    if data.startswith(b"PK"):
        stream.seek(0)
        with ZipFile(stream) as doc:
            if "xl/workbook.xml" in doc.namelist():
                return worksheet(doc)
            if "word/document.xml" not in doc.namelist():
                return ""
            with doc.open("word/document.xml") as source:
                text = source.read(2_000_001)
            if len(text)>2_000_000 or b"<!DOCTYPE" in text:
                return ""
            return " ".join(ElementTree.fromstring(text).itertext())[:48000].strip()
    if not data.startswith(b"%PDF"):
        return ""
    doc = PdfReader(io.BytesIO(data))
    return " ".join(page.extract_text()[:6000] for page in doc.pages[:8]).strip()


def process(db, client, *, refresh=False, missing_only=False):
    paused = set()
    count = 0
    with db.cursor() as cur:
        cur.execute("""SELECT n.id,board,url,body,attachments,COALESCE(version_hash,digest),n.digest,f.source_hash,f.facts,f.extractor
            FROM scholarship_notices n LEFT JOIN notice_facts f ON f.notice_id=n.id
            WHERE n.posted BETWEEN %s AND %s AND (%s=0 OR COALESCE(n.body,'')='') AND (f.notice_id IS NULL OR f.source_hash<>COALESCE(version_hash,digest)
            OR f.extractor<>%s OR %s) ORDER BY n.posted DESC""",
                    (datetime.now(KST).date()-timedelta(days=365),datetime.now(KST).date(),missing_only,VERSION,refresh or missing_only))
        for key,board,url,body,files,version,original,previous_hash,old,extractor in cur.fetchall():
            base = BOARDS.get(board)
            if not base or not re.fullmatch(re.escape(base)+r"\d+/artclView.do",url):
                continue
            prior = json.loads(old) if old and previous_hash==version and extractor in (1,2,3) and not refresh and not missing_only else {}
            cached = {item["url"]:item["status"] for item in prior.get("files",[])}
            host = urlsplit(base).hostname
            def fetch(link, fn):
                if host in paused:
                    return None
                time.sleep(.25)
                try:
                    return fn(client,link)
                except httpx.HTTPStatusError as e:
                    if e.response.status_code in (403,429):
                        paused.add(host)
                except Exception as e:
                    print(key,type(e).__name__,flush=True)
                return None

            if not prior and not (body or "").strip():
                article = fetch(url,lambda c,u:detail(board,c.get(u).raise_for_status().content))
                if missing_only and (not article or not article[0].strip()):
                    continue
                if article:
                    body,new_files = article
                    if missing_only and json.loads(files or "[]") and not json.loads(new_files):
                        new_files = files
                    files = new_files
                    new_hash = digest(original+body+files)
                    cur.execute("""UPDATE scholarship_notices SET prior_hash=IF(version_hash=%s,prior_hash,version_hash),
                        changed=IF(version_hash=%s,changed,%s),body=%s,attachments=%s,version_hash=%s,checked=%s
                        WHERE id=%s AND digest=%s AND COALESCE(version_hash,digest)=%s""",
                        (new_hash,new_hash,datetime.now(KST).replace(tzinfo=None),body,files,new_hash,
                         datetime.now(KST).replace(tzinfo=None),key,original,version))
                    if cur.rowcount != 1:
                        db.rollback()
                        continue
                    version = new_hash
            sources = [("body",body or "")]
            file_status = []
            for file in json.loads(files or "[]"):
                link = file["url"]
                if not re.fullmatch(re.escape(base)+r"\d+/download.do",link):
                    continue
                status = "unsupported"
                ext = Path(file["name"]).suffix.lower()
                if cached.get(link) in ("preview","read"):
                    status = cached[link]
                elif ext in (".pdf",".hwp",".docx") or (ext==".xlsx" and
                        re.search("배정|모집|선발기준|근로지|선발인원",file["name"]) and
                        not re.search("명단|결과|합격|개인정보|지원자|신청자",file["name"])):
                    text = fetch(link,read_document)
                    status = ("preview" if ext==".hwp" else "read") if text else "unread"
                    if text:
                        sources.append((link,text))
                file_status.append({"url":link,"status":status})
            facts = dict(fields={**prior.get("fields",{}),**extract(sources)},body=bool((body or "").strip()),files=file_status)
            cur.execute("""INSERT INTO notice_facts VALUES (%s,%s,%s,%s,%s) AS n
                 ON DUPLICATE KEY UPDATE source_hash=n.source_hash, extractor=n.extractor,
                 facts=n.facts,processed_at=n.processed_at""",
                 (key,version,VERSION,json.dumps(facts,ensure_ascii=False),datetime.now(KST).replace(tzinfo=None)))
            db.commit()
            count += 1
            if count%20==0:
                print("processed",count,flush=True)
    print("done",count,"paused hosts",len(paused))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh",action="store_true")
    parser.add_argument("--missing-only",action="store_true")
    args = parser.parse_args()
    load_dotenv(Path(__file__).resolve().parents[3]/"api/.env")
    if urlsplit(os.environ["DATABASE_URL"]).hostname not in {"localhost","127.0.0.1"}:
        raise SystemExit("local database required")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    with connect_database() as db, httpx.Client(timeout=10) as client:
        process(db,client,refresh=args.refresh,missing_only=args.missing_only)
