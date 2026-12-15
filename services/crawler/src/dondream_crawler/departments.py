"""Public K2Web boards without reliable RSS. Only fetch paths from the reviewed directory."""
from datetime import datetime, timedelta
import re
import json
import time
from urllib.parse import urlsplit

import httpx
from bs4 import BeautifulSoup

from .campus import BOARDS, DEPARTMENTS, KST, detail, digest

BENEFIT = re.compile("장학|지원금|수당|지원사업|지원프로그램|활동비|등록금지원|참가비지원|연구비|연구생|인턴|특성화대학|연수|CURT|교환학생|응시료|멘토링|현장실습|금전지원|학업장려|교육비지원|생활비지원|참여혜택|지원내용|지급액|상금|참가비무료|실습비",re.I)
IGNORE = re.compile("임용|교원채용|교수채용|선발결과|합격자|만족도|설문|개인정보요청|수강신청|강의평가|대학원입학|졸업요건|강의실|휴강|학위논문")


def listing(base, html):
    doc = BeautifulSoup(html, "html.parser")
    pattern = re.compile(re.escape(urlsplit(base).path) + r"(\d+)/artclView.do")
    for link in doc.select("a[href*=artclView]"):
        match = pattern.fullmatch(link["href"])
        row = link.find_parent("tr") or link.find_parent("li")
        if not match or not row:
            continue
        date = re.search(r"20\d{2}[.-]\d\d[.-]\d\d", row.get_text(" ", strip=True))
        if date:
            yield match[1], " ".join(link.get_text(" ",strip=True).split()), datetime.fromisoformat(date[0].replace(".", "-")).date()


def sync_department(client, db, board, full):
    now = datetime.now(KST).replace(tzinfo=None)
    base = BOARDS[board]
    seen = set()
    count = 0
    errors = 0
    with db.cursor() as cur:
        cur.execute("SELECT succeeded FROM department_sync WHERE board=%s", (board,))
        last = cur.fetchone()
        cutoff = now.date() - timedelta(days=365)
        if not full and last and last[0]:
            cutoff = max(cutoff, last[0].date() - timedelta(days=14))
        cur.execute("SELECT id, title, checked FROM scholarship_notices WHERE board=%s", (board,))
        stored = {key:(title,checked) for key,title,checked in cur.fetchall()}

        def fetch(path):
            time.sleep(.23)
            return client.get(base + path).raise_for_status().content

        for page in range(1, 101):
            html = fetch(f"artclList.do?page={page}")
            rows = list(listing(base, html))
            if not rows:
                if not re.search(r"게시물이\(가\) 없습니다|게시물이 없습니다|등록된 글이 없습니다|게시글이 없습니다|등록된 게시물이 없습니다|등록된 게시글이 없습니다",html.decode(errors="ignore")):
                    raise ValueError("unreadable")
                break
            fresh = [row for row in rows if row[0] not in seen]
            if not fresh or max(d for _,_,d in fresh) < cutoff:
                break
            for num, title, posted in fresh:
                seen.add(num)
                key = board + "-" + num
                if posted < cutoff or IGNORE.search(title.replace(" ", "")):
                    continue
                if key in stored and stored[key][0]==title and stored[key][1] and stored[key][1].date()==now.date():
                    continue
                path = num + "/artclView.do"
                try:
                    body, files = detail(board,fetch(path))
                except (httpx.HTTPError,ValueError) as exc:
                    if isinstance(exc,httpx.HTTPStatusError) and exc.response.status_code in (403,429):
                        raise
                    errors += 1
                    continue
                if not BENEFIT.search(re.sub(r"\s+","",title+body+files)) and key not in stored:
                    continue
                # Switching from RSS summaries to HTML must not invalidate an identical reviewed notice.
                if key in stored:
                    cur.execute("SELECT title,posted,body,attachments FROM scholarship_notices WHERE id=%s",(key,))
                    old = cur.fetchone()
                    if old and old[:3]==(title,posted,body) and json.loads(old[3] or "[]")==json.loads(files):
                        cur.execute("UPDATE scholarship_notices SET checked=%s WHERE id=%s",(now,key))
                        db.commit()
                        continue
                fingerprint = digest(title + str(posted) + body[:400])
                version = digest(fingerprint + body + files)
                cur.execute("""INSERT INTO scholarship_notices
                    (id,board,title,posted,url,digest,summary,body,attachments,version_hash,checked,changed)
                    VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) AS n ON DUPLICATE KEY UPDATE
                    prior_hash=IF(scholarship_notices.version_hash=n.version_hash,scholarship_notices.prior_hash,scholarship_notices.version_hash),
                    changed=IF(scholarship_notices.version_hash=n.version_hash,scholarship_notices.changed,n.changed),
                    title=n.title,posted=n.posted,url=n.url,digest=n.digest,summary=n.summary,
                    body=n.body,attachments=n.attachments,version_hash=n.version_hash,checked=n.checked""",
                    (key,board,title,posted,base+path,fingerprint,body[:400],body,files,version,now,now))
                db.commit()
                count += 1
        else:
            raise ValueError("page limit")
    print(board,len(seen),"read",count,"saved",errors,"errors",flush=True)
    return "partial" if errors else "ok"


def run_departments(db, client, full=False, only=None):
    failures = 0
    for board in ([only] if only else DEPARTMENTS):
        now = datetime.now(KST).replace(tzinfo=None)
        try:
            status = sync_department(client,db,board,full)
        except (ValueError,httpx.HTTPError) as exc:
            status = type(exc).__name__
            print(board,status,str(exc)[:90],flush=True)
        with db.cursor() as cur:
            cur.execute("""INSERT INTO department_sync VALUES (%s,%s,%s,%s) AS n ON DUPLICATE KEY UPDATE
                        attempted=n.attempted,succeeded=COALESCE(n.succeeded,department_sync.succeeded),status=n.status""",
                        (board,now,now if status=="ok" else None,status))
            db.commit()
        failures += int(status!="ok")
    return failures
