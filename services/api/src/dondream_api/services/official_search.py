"""Read-only Gov24 lookup. Only a chosen topic leaves the server, never chat or profile."""
import json
import re
from datetime import date, datetime, timedelta, timezone
from ..domain.official_checks import precheck
from urllib.parse import urlsplit
import httpx
from ..core.config import get_settings
from .constraints import relevant_public
from ..repositories.mysql import imported_references
import pymysql

URL = "https://api.odcloud.kr/api/gov24/v3/serviceList"
TOPICS = ("대학생", "장학금", "교통비", "월세", "주거", "생활비", "취업", "교육비", "청년", "노트북", "근로", "학자금", "대출", "문화", "건강", "상담", "훈련", "창업", "자립", "의료")


EXTRA = ("응시료", "자격증", "면접", "임대", "행복주택", "취업교육", "건강검진", "일경험", "행정체험단", "중개보수",
         "인문100년", "예술체육", "국가기술자격", "대중교통", "이사비", "전세", "마음건강", "인턴", "아르바이트")
TOPICS += EXTRA
ALIASES = {"학비": "장학금", "등록금": "장학금", "자격시험": "응시료", "시험비": "응시료", "자격증": "응시료", "알바": "아르바이트",
           "행복 주택": "행복주택", "통학": "교통비", "장학": "장학금", "월셋집": "월세", "취직": "취업"}


def topic_for(text):
    text = re.split("말고|아니라", text)[-1]
    compact = re.sub(r"\s+", "", text)
    if "자격증" in compact and "응시료" in compact:
        return "응시료"
    for word in sorted((*TOPICS, *ALIASES), key=len, reverse=True):
        if word.replace(" ", "") in compact and word not in ("청년", "대학생"):
            return ALIASES.get(word, word)
    return next((word for word in ("대학생", "청년") if word in text), None)


def gov_key():
    settings = get_settings()
    return settings.data_go_kr_service_key or settings.gov24_service_key


def official_search(topic, scope, *, profile=None, local_only=False, limit=5):
    if topic not in TOPICS:
        return {"status": "unavailable", "results": []}
    try:
        rows = imported_references(topic, scope)
    except (pymysql.MySQLError, RuntimeError):
        rows = None
    return format_rows(rows,topic,scope,profile,local_only,limit)


def period_state(period, today=None):
    """Only explicit application intervals and unqualified year-round statements."""
    raw = re.sub(r"\s+", "", period or "")
    if raw in {"상시신청","상시접수","연중","연중신청","상시"}:
        return "open"
    stamp = today or datetime.now(timezone(timedelta(hours=9))).date()
    day = r"(20\d\d)[./-]?(\d\d)[./-]?(\d\d)"
    match = re.fullmatch(day+r"[~∼～]"+day,raw)
    if match:
        values = list(map(int,match.groups()))
        try:
            start, end = date(*values[:3]), date(*values[3:])
        except ValueError:
            return None
        if end >= start:
            return "upcoming" if stamp < start else "closed" if stamp > end else "open"
    return None


def format_rows(rows,topic,scope,profile,local_only,limit):
    results, names, urls = [], set(), set()
    hosts = {"gov24": {"gov.kr", "www.gov.kr", "plus.gov.kr"}, "youth": {"www.youthcenter.go.kr"},
             "bokjiro": {"www.bokjiro.go.kr"}, "local": {"www.bokjiro.go.kr"}, "lh": {"apply.lh.or.kr"}}
    for row in rows or []:
        try:
            url = urlsplit(row["url"])
        except ValueError:
            continue
        name = "".join(row["name"].split()).casefold()
        if (url.scheme != "https" or url.netloc not in hosts.get(row["source"], set())
                or name in names or row["url"] in urls):
            continue
        if row.get("source") == "gov24" and row.get("code") in {"161300000104", "GES000000120", "SD0000004508"}:
            continue
        row = row.copy()
        areas = json.loads(row.pop("scopes", '["national"]'))
        if "national" not in areas:
            row["area"] = " · ".join({"seoul": "서울", "sejong": "세종"}[a] for a in areas)
        code = row.pop("code", "")
        if code:
            row["id"] = row["source"] + ":" + code
        raw = row.pop("facts", None)
        facts = json.loads(raw) if raw else {}
        if not isinstance(facts, dict):
            continue
        if row["source"] == "gov24":
            check = precheck(code, facts.get("target", ""), profile)
            if check:
                row["check"] = check
        for key in ("target", "criteria", "benefit", "method", "documents", "forms", "notice", "summary", "period"):
            value = facts.get(key) or row.get(key)
            if value:
                plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", value)).strip()
                row[key] = plain[:350] + ("…" if len(plain) > 350 else "")
        period = period_state(row.get("period"))
        if period == "closed":
            continue
        if period:
            row["periodState"] = period
        if not relevant_public(topic,row):
            continue
        names.add(name)
        urls.add(row["url"])
        results.append(row)
    if results:
        results.sort(key=lambda item: ("불일치" in item.get("check", ""), topic not in item["name"],
                                      item.get("periodState")!="open",
                                      not item.get("check"), not item.get("area"), not item.get("target")))
        return {"status": "ok", "results": results[:limit]}
    if local_only or (rows is not None and not gov_key()):
        return {"status": "empty", "results": []}
    return live_search(topic, scope)


def live_search(topic, scope):
    key = gov_key()
    if not key or topic not in TOPICS:
        return {"status": "unavailable", "results": []}
    try:
        response = httpx.get(URL, params={"page": 1, "perPage": 100, "returnType": "JSON",
                                         "cond[서비스명::LIKE]": topic},
                             headers={"Authorization": "Infuser " + key}, timeout=4, follow_redirects=False)
        response.raise_for_status()
        data = response.json()["data"]
        if not isinstance(data, list):
            raise ValueError()
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return {"status": "unavailable", "results": []}
    regions = {"seoul": ["서울특별시"], "sejong": ["세종특별자치시"], "both": ["서울특별시", "세종특별자치시"]}
    found = {}
    for row in data:
        if not isinstance(row, dict):
            continue
        name, provider, link, code = (row.get(key) for key in ("서비스명", "소관기관명", "상세조회URL", "서비스ID"))
        if not all(isinstance(v, str) and v.strip() for v in (name, provider, link, code)):
            continue
        if row.get("소관기관유형") not in ("중앙행정기관", "중앙부처") and not any(
                provider.startswith(city) for city in regions.get(scope, [])):
            continue
        if topic not in name and topic not in str(row.get("서비스목적요약", "")):
            continue
        try:
            url = urlsplit(link)
        except ValueError:
            continue
        if url.scheme != "https" or url.netloc not in {"www.gov.kr", "gov.kr", "plus.gov.kr"} or not url.path.startswith("/portal/"):
            continue
        found[code] = {"name": name[:120], "provider": provider[:90], "url": link, "checked": date.today().isoformat()}
    return {"status": "ok" if found else "empty", "results": list(found.values())[:5]}
