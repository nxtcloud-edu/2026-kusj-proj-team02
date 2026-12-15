"""Resolve a named award independently of the current search and previous comparison."""
from datetime import datetime
import re
import json
from pathlib import Path
from . import scholarships as campus
from .answers import requested_sections
from .search import application_window
from .official_search import format_rows

# Reviewed evidence, not generated answers. Never apply a past donor's rules to the family.
GUIDES = json.loads(Path(__file__).with_name("program_guides.json").read_text(encoding="utf8"))
# Only these reviewed terms may leave the server for named scholarship searches.
PUBLIC_NAMES = ("푸른등대삼성기부", "푸른등대한수원", "푸른등대", "희망사다리", "예술체육비전", "인문100년")
FOLLOW = r"조건|자격|대상|서류|준비|얼마|금액|기간|신청|마감|접수|받을|설명|그거|그건|이거|선발|어떻게|문의|기부처|공고|지원내용"


def identify(text, intent):
    q = campus.compact(re.split("말고|대신|아니라",text)[-1])
    name = next((n for n in PUBLIC_NAMES if n in q),None)
    if name:
        return name
    # A model proposal only selects a name present in the question and in the DB.
    candidate = campus.compact(intent.subject or "") if intent else ""
    candidate = re.sub("장학금?$","",candidate)
    if not candidate or candidate not in q or "장학" not in q:
        return None
    if re.search("학교|학과|국가|학년|교내|교외|학기|성적|미래로|등록금|추천|소득|근로|우수|지원|이공계|생활비|대학|사업단|전액|장학", candidate):
        return None
    return candidate if re.fullmatch("[가-힣a-z0-9]{3,20}",candidate) else None


def goal_for(text, intent):
    q = campus.compact(text)
    if intent and intent.action in ("documents","application","eligibility","benefit","compare") and not re.search("성적은얼마나",q):
        return intent.action
    if re.search("서류|증빙|준비물",q):
        return "documents"
    if re.search("성적|선발기준|신청조건|조건|자격(?!증|시험)|신청대상|선발기준",q):
        return "eligibility"
    if re.search("지금|접수중|언제|마감",q):
        return "application"
    sections = requested_sections(text)
    if sections:
        return sections[0]
    return intent.action if intent and intent.action in ("eligibility","benefit","application","documents","compare") else "overview"


def collect(name, state, imported):
    notices = {} if name in ("국가기술자격","K-패스") else campus.catalog()[1]
    today = datetime.now(campus.KST).date()
    evidence = [GUIDES[name].copy()] if name in GUIDES else []
    if name=="K-패스":
        from .recommendations import load_catalog
        card = next((r for r in load_catalog() if r["id"]=="k-pass"),None)
        if card:
            evidence.append(dict(name=card["name"],url=card["officialUrl"],checked=str(card["verifiedAt"]),
                                 summary=card["summary"],benefit=card["benefit"],method=card["guide"].get("steps"),
                                 documents=card.get("documents"),manualChecks=card.get("manualChecks")))
    if evidence and "subjects" in evidence[0]:
        examples = evidence[0].pop("subjects")
        if "examples" in state.detailNeeds:
            evidence = examples + evidence
    if evidence and evidence[0].get("variants"):
        examples = evidence[0]["variants"]
        for field in ("eligibility", "benefit"):
            evidence[0]["criteria" if field=="eligibility" else field] = (
                "지난 "+examples["term"]+" 선발 예시 · "+
                " / ".join(row["name"]+" "+row[field] for row in examples["items"]))
    seen = set()
    def order(row):
        title = campus.compact(row["title"])
        body = campus.compact(row.get("body") or "")
        school = row["id"].startswith("ku-")
        key = ("selection" in state.detailNeeds and "선발기준" in body
               or "quota" in state.detailNeeds and re.search(r"(선발|배정|모집).{0,10}\d+명",body)
               or ("eligibility" in state.detailNeeds or state.graduationYearMonth) and "졸업예정" in body)
        priority = name=="국가근로" and bool(re.search("동계|학생신청|1차신청|1차학생|선발기준",title))
        return priority or bool(key),school,row["posted"]
    relevant = [r for r in notices.values() if name in campus.compact(r["title"])]
    for row in sorted(relevant,key=order,reverse=True):
        title = campus.compact(row["title"])
        if name not in title or not 0 <= (today-row["posted"]).days <= 365 or re.search("선발결과|지급결과",title):
            continue
        if name=="푸른등대" and ("삼성" in title or "한수원" in title):
            continue
        key = re.sub(r"\[.*?\]|안내|공지","",title)
        body = " ".join((row.get("body") or row.get("summary") or "").split())
        if key in seen or not (body or row.get("fields")):
            continue
        seen.add(key)
        extracts = {k:f["quote"] for k,f in row.get("fields",{}).items() if f.get("quote")}
        evidence.append(dict(name=row["title"],url=row["url"],status=application_window(row,today) or "학교 공지 · 접수 여부 미확인",
                             summary=body[:1100],checked=str(row["posted"]),notice=str(row["posted"])+" 게시",
                             criteriaEvidence=row.get("fields",{}),method=extracts.get("method"),
                             documents=extracts.get("documents"),period=extracts.get("period")))
        if len(seen)==(5 if name=="국가근로" else 3):
            break
    if name in ("국가근로","K-패스"):
        return evidence,[]
    rows = [r for r in imported(name,state.regionScope) if name in campus.compact(r["name"])
            and (name!="국가기술자격" or "응시료" in r["name"])]
    if state.outsideRegion:
        rows = [r for r in rows if "national" in json.loads(r.get("scopes","[]"))]
    official = format_rows(rows,name,state.regionScope,state.profile.model_dump(exclude_none=True),True,3)["results"]
    return evidence,official
