"""Manual reference import. Never writes rule-verified programs or handles guest inputs."""
import argparse
import csv
import json
import logging
import os
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from .main import connect_database
from .public_data import government, housing, welfare

KEYS = dict.fromkeys(("central", "local", "gov24", "lh"), "DATA_GO_KR_SERVICE_KEY")
KEYS["youth"] = "YOUTH_CENTER_API_KEY"
YOUTH = "https://www.youthcenter.go.kr/go/ythip/getPlcy"


def fetch(source, key, pages):
    if source == "gov24":
        yield from government(key, pages)
        return
    if source in {"central", "local"}:
        yield from welfare(source, key, pages)
        return
    if source == "lh":
        yield from housing(key, pages)
        return
    seen = set()
    for page in range(1, pages + 1):
        response = httpx.get(YOUTH, params={"apiKeyNm": key, "pageNum": page,
                                            "pageSize": 100, "rtnType": "json"}, timeout=15)
        response.raise_for_status()
        result = response.json()["result"]
        rows = result["youthPolicyList"]
        total = result.get("pagging", {}).get("totalCount")
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError()
        if not rows:
            break
        signature = json.dumps(rows, sort_keys=True)
        if signature in seen:
            raise ValueError()
        seen.add(signature)
        yield from rows
        if total is not None and page * 100 >= int(total):
            break


def normalize(source, row):
    def field(key):
        return str(row.get(key) or "").strip()

    scopes = ["national"]
    facts = {}
    withdrawn = False
    if source in ("central", "local"):
        code, name = field("servId"), field("servNm")
        link, summary = field("servDtlLink"), field("servDgst")
        hosts, prefix = {"www.bokjiro.go.kr"}, "/ssis-tbu/"
        modified, period = field("lastModYmd"), ""
        provider = field("jurMnofNm")
        if source == "local":
            provider = " ".join([field("ctpvNm"), field("sggNm")]).strip()
            scopes = [scope for city, scope in (("서울특별시", "seoul"), ("세종특별자치시", "sejong"))
                      if field("ctpvNm") == city]
        else:
            source = "bokjiro"
        facts = {"target": field("tgtrDtlCn") or field("sprtTrgtCn"), "criteria": field("slctCritCn"),
                 "benefit": field("alwServCn"), "method": field("aplyMtdCn") or field("aplyMtdNm"),
                 "forms": field("forms")}
    elif source == "lh":
        code, name = field("PAN_ID"), field("PAN_NM")
        if field("UPP_AIS_TP_CD") not in ("", "06", "13") or not re.search("청년|대학생|행복주택|매입임대|전세임대", name):
            return None
        provider, summary = "한국토지주택공사", field("AIS_TP_CD_NM")
        link, modified = field("DTL_URL"), field("PAN_NT_ST_DT")
        hosts, prefix = {"apply.lh.or.kr"}, "/"
        scopes = [scope for city, scope in (("서울", "seoul"), ("세종", "sejong")) if city in field("CNP_CD_NM")]
        period = field("CLSG_DT")
        withdrawn = bool(re.search("취소|마감|종료", field("PAN_SS") + name))
        facts = {"notice": field("PAN_SS")}
    elif source == "bokjiro":
        code, name, provider = field("서비스아이디"), field("서비스명"), field("소관부처명")
        link, summary, modified = field("서비스URL"), field("서비스요약"), field("최종수정일")
        period = ""
        hosts = {"www.bokjiro.go.kr"}
        prefix = "/ssis-tbu/"
    elif source == "gov24":
        code, name, provider = field("서비스ID"), field("서비스명"), field("소관기관명")
        link, summary = field("상세조회URL"), field("서비스목적요약")
        modified, period = field("수정일시"), field("신청기한")
        facts = {"target": field("지원대상"), "criteria": field("선정기준"), "benefit": field("지원내용"),
                 "method": field("신청방법"), "documents": field("구비서류"), "applyUrl": field("온라인신청사이트URL")}
        hosts, prefix = {"gov.kr", "www.gov.kr", "plus.gov.kr"}, "/portal/"
        if field("소관기관유형") not in {"중앙행정기관", "중앙부처"}:
            scopes = [scope for city, scope in (("서울특별시", "seoul"), ("세종특별자치시", "sejong"))
                      if provider.startswith(city)]
    else:
        code, name, provider = field("plcyNo"), field("plcyNm"), field("sprvsnInstCdNm")
        summary, modified, period = field("plcyExplnCn"), field("lastMdfcnDt"), field("aplyYmd")
        hosts, prefix = {"www.youthcenter.go.kr"}, "/youthPolicy/ythPlcyTotalSearch/ythPlcyDetail/"
        link = "https://www.youthcenter.go.kr" + prefix + code
        facts = {"benefit": field("plcySprtCn"), "method": field("plcyAplyMthdCn"),
                 "documents": field("sbmsnDcmntCn"), "applyUrl": field("aplyUrlAddr")}
        codes = set(re.findall(r"\b\d{5}\b", field("zipCd")))
        if "00000" not in codes:
            scopes = [scope for area, scope in (("11", "seoul"), ("36", "sejong"))
                      if any(value.startswith(area) for value in codes)]
    try:
        url = urlsplit(link)
    except ValueError:
        return None
    if (not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", code) or not scopes or not name or not provider
            or url.scheme != "https" or url.netloc not in hosts or not url.path.startswith(prefix)
            or len(name) > 500 or len(provider) > 250 or len(modified) > 64):
        return None
    if re.search("대학교|대학원", provider) and not ("고려대학교" in provider and "세종" in provider):
        return None
    closed = None
    if re.fullmatch(r"(?:\d{4}[./-]?\d{2}[./-]?\d{2}\s*[~-]\s*)?\d{4}[./-]?\d{2}[./-]?\d{2}", period):
        try:
            closed = date.fromisoformat(re.sub(r"\D", "", period)[-8:])
        except ValueError:
            pass
    return (source, code, name, provider, summary, link, json.dumps(scopes), period or None,
            modified or None, date.today(), json.dumps({k: v for k, v in facts.items() if v},
            ensure_ascii=False) if any(facts.values()) else None, closed, withdrawn)


def collect(source, rows):
    records = {}
    count = 0
    for row in rows:
        count += 1
        record = normalize(source, row)
        if record:
            records[record[1]] = record
    if not records:
        raise ValueError()
    with connect_database() as conn, conn.cursor() as cursor:
        cursor.executemany("""INSERT INTO imported_benefits
            (source_code, external_id, name, provider, summary, official_url, scopes, period_text,
             source_modified, checked_at, facts, closes_on, withdrawn) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) AS incoming
            ON DUPLICATE KEY UPDATE name=incoming.name, provider=incoming.provider, summary=incoming.summary,
            official_url=incoming.official_url, scopes=incoming.scopes, period_text=incoming.period_text,
            source_modified=COALESCE(incoming.source_modified, imported_benefits.source_modified), checked_at=incoming.checked_at,
            facts=COALESCE(incoming.facts, imported_benefits.facts), closes_on=incoming.closes_on, withdrawn=incoming.withdrawn""", list(records.values()))
        conn.commit()
    return {"source": source, "read": count, "accepted": len(records), "excludedOrDuplicate": count - len(records)}


def main():
    # Youth Center requires a query credential. Suppress client URL logging.
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)
    parser = argparse.ArgumentParser()
    parser.add_argument("source", choices=["bokjiro", *KEYS])
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--pages", type=int, default=1)
    parser.add_argument("--local", action="store_true", help="Load services/api/.env and require loopback MySQL")
    args = parser.parse_args()
    if args.local:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).resolve().parents[3] / "api/.env")
        if urlsplit(os.getenv("DATABASE_URL", "")).hostname not in ("localhost", "127.0.0.1"):
            parser.error("로컬 MySQL 주소가 필요합니다.")
    if not 1 <= args.pages <= 200:
        parser.error("--pages must be between 1 and 200")
    if args.source == "bokjiro" and not args.csv:
        parser.error("복지로 중앙부처 파일을 --csv로 지정하세요.")
    key = os.getenv(KEYS.get(args.source, "")) or (os.getenv("GOV24_SERVICE_KEY") if args.source == "gov24" else None)
    if args.source in KEYS and not key:
        parser.error(KEYS[args.source] + " 환경 변수가 필요합니다.")
    try:
        if args.source == "bokjiro":
            with args.csv.open(encoding="utf-8-sig", newline="") as handle:
                print(collect(args.source, csv.DictReader(handle)))
        else:
            print(collect(args.source, fetch(args.source, key, args.pages)))
    except Exception as exc:
        # HTTP errors may contain the query-string API key.
        raise SystemExit(f"{args.source} 수집 실패 ({type(exc).__name__}). 인증, 데이터 형식과 DB를 확인하세요.") from None


if __name__ == "__main__":
    main()
