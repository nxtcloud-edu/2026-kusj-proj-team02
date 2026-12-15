"""Korea University Sejong public notice importer. No credentials or guest input."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import logging
import json
import os
from pathlib import Path
import re
import time
from urllib.parse import urlsplit, urljoin
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup
import httpx

from .main import connect_database

PROGRAM_BOARDS = {"academic": 656, "campus": 657, "career": 660, "general": 664}
PROGRAM_TITLE = re.compile("교환학생|해외.?파견|해외.?연수|국제교류|인턴|취업|현장실습|진로|비교과|창업|공모전|어학|취업박람회|멘토링|연구장려")
BOARDS = {
    **{k: f"https://sejong.korea.ac.kr/bbs/koreaSejong/{v}/" for k,v in PROGRAM_BOARDS.items()},
    "ku": "https://sejong.korea.ac.kr/bbs/koreaSejong/659/",
    "software": "https://sejong.korea.ac.kr/bbs/software/352/",
    "env": "https://sejong.korea.ac.kr/bbs/env/414/",
    "semi": "https://kusemicon.korea.ac.kr/bbs/kusemicon/317/",
}
DEPARTMENTS = json.loads((Path(__file__).resolve().parents[4] / "database/seeds/departments.json").read_text())["boards"]
for slug, board in DEPARTMENTS.items():
    host = "dmse" if board["site"] == "dmse" else "sejong"
    BOARDS[slug] = f"https://{host}.korea.ac.kr/bbs/{board['site']}/{board['number']}/"
KST = timezone(timedelta(hours=9))


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def notices(board, xml):
    base = BOARDS[board]
    for item in ET.fromstring(xml).iter("item"):
        path = urlsplit(item.findtext("link", "")).path
        match = re.fullmatch(urlsplit(base).path + r"(\d+)/artclView.do", path)
        if not match:
            continue
        title = item.findtext("title", "").rstrip("}").strip()
        if board in PROGRAM_BOARDS:
            if not PROGRAM_TITLE.search(title) or re.search("교직원|교원채용|장학금 지급 결과", title):
                continue
        elif board != "ku" and not re.search("장학|인턴십|지원금|지원사업|우수성과", title):
            continue
        date = item.findtext("pubDate", "")[:10]
        summary = item.findtext("description", "")
        yield (board + "-" + match[1], board, title, date, base + match[1] + "/artclView.do",
               digest(title + date + summary), summary)


def detail(board, html):
    doc = BeautifulSoup(html, "html.parser")
    article = doc.select_one(".board-view .txt")
    if article is None:
        raise ValueError("missing article")
    base = BOARDS[board]
    files = []
    for a in doc.select(".board-view .attachment a[href]"):
        match = re.fullmatch(urlsplit(base).path + r"(\d+)/download.do", urlsplit(a["href"]).path)
        if match:
            files.append({"name": a.get_text(" ", strip=True), "url": base + match[1] + "/download.do"})
    for image in article.select("img[src]")[:8]:
        link=urljoin(base,image["src"])
        src=urlsplit(link)
        if (src.scheme=="https" and src.netloc==urlsplit(base).netloc
                and Path(src.path).suffix.lower() in (".jpg",".png",".jpeg")
                and not re.search("logo|icon|banner",src.path,re.I)):
            files.append({"name":Path(src.path).name,"url":link,"inline":True})
    from .documents import html_text
    body = html_text(str(article))
    for image in article.select("img[alt]"):
        description = " ".join(image["alt"].split())
        if len(description) >= 6 and description not in body and not re.search(r"(?i)https?://|[.](jpg|png|gif)$",description):
            body = (body+" "+description[:12000]).strip()
    return body, json.dumps(files, ensure_ascii=False)


def sync(client, db, board, full):
    base = BOARDS[board]
    data = client.get(base + "rssList.do", params={"row": 3000 if full else 100}).raise_for_status()
    rows = list(notices(board, data.content))
    if not rows and board in PROGRAM_BOARDS:
        print(board, "no matching programs")
        return
    if not rows:
        raise ValueError("empty RSS")
    with db.cursor() as cur:
        cur.executemany("""INSERT INTO scholarship_notices(id,board,title,posted,url,digest,summary)
          VALUES(%s,%s,%s,%s,%s,%s,%s) AS n ON DUPLICATE KEY UPDATE
          checked=IF(scholarship_notices.digest=n.digest,scholarship_notices.checked,NULL),
          title=n.title,posted=n.posted,summary=n.summary,digest=n.digest""", rows)
        db.commit()
    print(board, "listed", len(rows), flush=True)


def run(full, programs_only=False, only=None, departments_only=False):
    failed = 0
    with connect_database() as db, httpx.Client(timeout=20) as client, db.cursor() as cur:
        if departments_only or only in DEPARTMENTS or (not only and not programs_only):
            from .departments import run_departments
            failed += run_departments(db, client, full, only)
            if departments_only or only:
                return failed
        for board in ([only] if only else PROGRAM_BOARDS if programs_only else BOARDS):
            if board in DEPARTMENTS:
                continue
            try:
                sync(client, db, board, full)
            except (httpx.HTTPError, ET.ParseError, ValueError) as exc:
                print(board, type(exc).__name__)
                failed += 1
        now = datetime.now(KST).replace(tzinfo=None)
        cur.execute("""SELECT id,board,url,digest FROM scholarship_notices
          WHERE checked IS NULL OR (posted >= %s AND checked < %s) ORDER BY posted DESC,id DESC""",
                    ((now - timedelta(days=90)).date(), now.date()))
        pending = cur.fetchall()
        if only:
            pending = [row for row in pending if row[1] == only]
        elif programs_only:
            pending = [row for row in pending if row[1] in PROGRAM_BOARDS]
        for i, (key, board, url, fingerprint) in enumerate(pending):
            if board in DEPARTMENTS:
                continue
            if url != BOARDS[board] + key.split("-")[1] + "/artclView.do":
                raise ValueError("untrusted URL")
            time.sleep(.22)
            try:
                body, files = detail(board, client.get(url).raise_for_status().content)
            except (ValueError, httpx.HTTPError) as exc:
                print(key, type(exc).__name__, flush=True)
                failed += 1
                if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code in (403, 429):
                    break
                continue
            version = digest(fingerprint + body + files)
            stamp = datetime.now(KST).replace(tzinfo=None)
            cur.execute("""UPDATE scholarship_notices SET
              prior_hash=IF(version_hash=%s,prior_hash,version_hash),
              changed=IF(version_hash=%s,changed,%s),checked=%s,body=%s,attachments=%s,version_hash=%s
              WHERE id=%s AND digest=%s""", (version, version, stamp, stamp, body, files, version, key, fingerprint))
            db.commit()
            if i % 100 == 0:
                print(i + 1, "/", len(pending), flush=True)
    return failed


if __name__ == "__main__":
    logging.getLogger("httpx").setLevel(logging.WARNING)
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--local", action="store_true")
    parser.add_argument("--programs-only", action="store_true")
    parser.add_argument("--departments-only",action="store_true")
    parser.add_argument("--board",choices=sorted(BOARDS))
    parser.add_argument("--facts",action="store_true",help="Extract recent notice evidence after sync")
    args = parser.parse_args()
    if args.local:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).resolve().parents[3] / "api/.env")
        if urlsplit(os.environ["DATABASE_URL"]).hostname not in ("127.0.0.1", "localhost"):
            raise SystemExit("loopback DB required")
    failures = run(args.full, args.programs_only, args.board, args.departments_only)
    if args.facts:
        from .notice_facts import process
        with connect_database() as database, httpx.Client(timeout=10) as client:
            process(database,client)
            from .passages import index
            index(database,client)
    raise SystemExit(int(bool(failures)))
