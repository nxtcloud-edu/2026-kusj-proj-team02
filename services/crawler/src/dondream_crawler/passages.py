"""Index public documents separately from guest requests and from the legacy embedding table."""
import argparse
from datetime import datetime, timedelta
from hashlib import sha256
import json
import logging
import os
from pathlib import Path
import re
import time
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
from dotenv import load_dotenv
import httpx

from .campus import BOARDS, KST, connect_database, digest
from .documents import FORMATS, LIMIT, SENSITIVE, html_text, parse
from .notice_facts import extract

VERSION=1
HOSTS={"blog.bokjiro.go.kr","www.apple.com","ic.korea.ac.kr","news.seoul.go.kr","www2.sejong.go.kr","plus.gov.kr","www.kosaf.go.kr","www.gov.kr","www.bokjiro.go.kr","www.q-net.or.kr","www.cq.or.kr",
       "www.molit.go.kr","www.youthcenter.go.kr","foundation.miraeasset.com","apply.lh.or.kr",
       "www.work24.go.kr","sejong.korea.ac.kr","www.korea-pass.kr","main.kotsa.or.kr","dmse.korea.ac.kr",
       "kusemicon.korea.ac.kr","www.seoul.go.kr","www.sejong.go.kr","youth.seoul.go.kr"}


def approved(url):
    try:
        parsed=urlsplit(url)
        return parsed.scheme=="https" and parsed.netloc in HOSTS and not re.search("jsessionid|servicekey|apikey",url,re.I)
    except ValueError:
        return False


def download(client,url):
    if not approved(url):
        return None
    time.sleep(.22)
    with client.stream("GET",url,follow_redirects=False) as response:
        response.raise_for_status()
        buf=bytearray()
        for block in response.iter_bytes(65536):
            buf.extend(block)
            if len(buf)>LIMIT:
                raise ValueError("size")
        return bytes(buf)


def save(cur,owner,url,name,fmt,version,content,result):
    pages,status,reason=result
    fields=extract([(page["location"],page["text"]) for page in pages])
    row=(digest(owner),digest(url),owner,url,name[:500],fmt[:20],version,content,VERSION,status,reason,
         json.dumps(pages,ensure_ascii=False),json.dumps(fields,ensure_ascii=False),datetime.now(KST).replace(tzinfo=None))
    cur.execute("""INSERT INTO source_passages VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) AS incoming
        ON DUPLICATE KEY UPDATE name=incoming.name,format=incoming.format,version_hash=incoming.version_hash,
        content_hash=incoming.content_hash,extractor=incoming.extractor,status=incoming.status,reason=incoming.reason,
        passages=incoming.passages,facts=incoming.facts,checked_at=incoming.checked_at""",row)


def index(db,client,*,cache=None,providers=False,refresh=False):
    paused=set()
    with db.cursor() as cur:
        cur.execute("""SELECT board,url,title,body,attachments,COALESCE(version_hash,digest) FROM scholarship_notices
          WHERE posted BETWEEN %s AND %s ORDER BY posted DESC""",
          (datetime.now(KST).date()-timedelta(days=365),datetime.now(KST).date()))
        rows=list(cur.fetchall())
        if providers:
            cur.execute("""SELECT DISTINCT official_url,name FROM imported_benefits WHERE withdrawn=0
              AND name REGEXP '대학생|청년월세|장학|교환학생|자격시험|교통비' AND (closes_on IS NULL OR closes_on>=CURRENT_DATE)
              ORDER BY name LIMIT 120""")
            providers_by_url=dict(cur.fetchall())
            cur.execute("SELECT official_url,name FROM benefit_programs WHERE is_active=1")
            providers_by_url.update(cur.fetchall())
            rows=[(None,u,t,"","[]","") for u,t in providers_by_url.items()]
        for i,(board,owner,title,body,files,version) in enumerate(rows):
            if not approved(owner) or SENSITIVE.search(re.sub(r"\s","",title)):
                continue
            if board and (board not in BOARDS or not re.fullmatch(re.escape(BOARDS[board])+r"\d+/artclView.do",owner)):
                continue
            cur.execute("SELECT url FROM source_passages WHERE owner_hash=%s AND version_hash=%s AND extractor=%s AND status IN ('read','partial','excluded')",
                        (digest(owner),version,VERSION))
            known=set() if refresh else {r[0] for r in cur.fetchall()}
            links=json.loads(files or "[]")
            if not board:
                if urlsplit(owner).netloc in paused:
                    continue
                try:
                    raw=download(client,owner)
                    soup=BeautifulSoup(raw,"html.parser")
                    article=soup.select_one("article,main,#content,#contents") or soup
                    body=html_text(str(article))[:200000]
                    if len(body)<60 or re.search("오류가 발생|페이지를 찾을 수 없|접근이 제한",body[:400]):
                        save(cur,owner,owner,title,"html",digest(body),digest(body),([],"failed","no_public_text"))
                        db.commit()
                        continue
                    version=digest(body)
                    links=[{"name":a.get_text(" ",strip=True),"url":urljoin(owner,a["href"])} for a in article.select("a[href]")
                           if Path(a.get_text(strip=True)).suffix.lower() in FORMATS][:10]
                except Exception as exc:
                    if isinstance(exc,httpx.HTTPStatusError) and exc.response.status_code in (403,429):
                        paused.add(urlsplit(owner).netloc)
                    cur.execute("SELECT status FROM source_passages WHERE owner_hash=%s AND source_id=%s",(digest(owner),digest(owner)))
                    if not cur.fetchone():
                        save(cur,owner,owner,title,"html",digest(owner),digest(owner),([],"failed",type(exc).__name__))
                    db.commit()
                    continue
            if body and owner not in known:
                save(cur,owner,owner,title,"html",version,digest(body),
                     ([dict(location="본문",text=body[:300000],method="text")],"read",""))
            for file in links:
                url,name=file["url"],file["name"]
                host=urlsplit(url).netloc
                if url in known or host in paused or not approved(url) or url==owner:
                    continue
                if board and not (re.fullmatch(re.escape(BOARDS[board])+r"\d+/download.do",url)
                                  or (file.get("inline") and host==urlsplit(owner).netloc and
                                      Path(urlsplit(url).path).suffix.lower() in (".jpg",".png",".jpeg"))):
                    continue
                ext=Path(name).suffix.lower()
                content=digest(url)
                try:
                    if SENSITIVE.search(re.sub(r"\s","",name)) or ext not in FORMATS:
                        result=([],"excluded","privacy_or_format")
                    else:
                        if cache:
                            path=cache/digest(url)
                            if not path.is_file():
                                continue
                            data=path.read_bytes()
                        else:
                            data=download(client,url)
                        content=sha256(data).hexdigest()
                        cur.execute("""SELECT passages,status,reason FROM source_passages WHERE content_hash=%s
                         AND extractor=%s AND status IN ('read','partial') LIMIT 1""",(content,VERSION))
                        hit=cur.fetchone()
                        result=(json.loads(hit[0]),hit[1],hit[2]) if hit else parse(data,name)
                except httpx.HTTPStatusError as exc:
                    if exc.response.status_code in (403,429):
                        paused.add(host)
                    result=([],"failed","http_"+str(exc.response.status_code))
                except Exception as exc:
                    result=([],"failed",type(exc).__name__)
                save(cur,owner,url,name,ext,version,content,result)
            if version:
                cur.execute("DELETE FROM source_passages WHERE owner_hash=%s AND version_hash<>%s",(digest(owner),version))
            db.commit()
            if i%50==0:
                print("processed",i,flush=True)
        print("completed",len(rows),"paused",len(paused),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--providers",action="store_true")
    parser.add_argument("--refresh",action="store_true")
    parser.add_argument("--cache",type=Path)
    args=parser.parse_args()
    load_dotenv(Path(__file__).resolve().parents[3]/"api/.env")
    if urlsplit(os.environ["DATABASE_URL"]).hostname not in ("localhost","127.0.0.1"):
        raise SystemExit("local database required")
    logging.disable(logging.WARNING)
    with connect_database() as db,httpx.Client(timeout=8) as client:
        index(db,client,**vars(args))
