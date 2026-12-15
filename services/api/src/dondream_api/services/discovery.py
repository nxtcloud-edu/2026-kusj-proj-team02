"""Attach verifiable supporting material without promoting leads to eligibility."""
from datetime import datetime
import re
import time
from . import search, constraints, followup
from urllib.parse import urlsplit

import httpx

from ..core.config import get_settings
from .scholarships import KST, campus_only, personal_query

PUBLIC = ("www.gov.kr", "plus.gov.kr", "www.bokjiro.go.kr", "www.youthcenter.go.kr")
SITES = {
    "장학금": ("www.kosaf.go.kr",),
    "해외 인턴": ("www.worldjob.or.kr",),
    "현장실습": ("www.worldjob.or.kr",),
    "어학시험": ("www.toeic.co.kr", "www.ets.org"),
    "창업 지원": ("www.k-startup.go.kr",),
    "취업": ("www.work24.go.kr","www.q-net.or.kr"),
    "전자기기": ("www.apple.com", "www.samsung.com"),
    "교통비": ("korea-pass.kr", "www.korea-pass.kr"),
    "주거": ("apply.lh.or.kr",),
    "교육": ("www.microsoft.com", "www.adobe.com", "education.github.com"),
}
MATCH = {"전자기기":"교육 할인|교육할인|교육 스토어|노트북|캠퍼스|학생 할인",
         "장학금":"장학", "교육":"학생|교육", "주거":"월세|주거|주택", "교통비":"교통|패스"}


def lookup(state, text, rows, budget, intent=None):
    topic = state.get("activeTopicId")
    if state.get("outsideRegion") and not state.get("programName"):
        return "not_requested", []
    if state.get("programName") in followup.TOPICS:
        name = state["programName"]
        if state.get("outsideRegion") and "factcheck" in state.get("detailNeeds",[]):
            return "not_requested",[]
        settings = get_settings()
        if not settings.web_search_enabled or not settings.tavily_api_key:
            return "disabled",[]
        if budget<1:
            return "unavailable",[]
        domains, base, anchors = {
            "국가근로":(["sejong.korea.ac.kr","www.kosaf.go.kr"],"고려대학교 세종캠퍼스 국가근로장학금",["국가근로","근로장학"]),
            "국가기술자격":(["www.q-net.or.kr","www.cq.or.kr"],"국가기술자격 응시료",["국가기술자격","정보보안기사","정보처리기사"]),
            "K-패스":(["korea-pass.kr","www.korea-pass.kr","www.molit.go.kr"],"K-패스 대중교통",["K-패스","K패스","케이패스"])
        }[name]
        fields=[followup.LABELS[k] for k in state.get("detailNeeds",[]) if k!="search"]
        goal=" ".join(fields[:4]) or "신청 방법 지원 대상"
        if state.get("_deep"):
            goal+=" 모집요강 첨부 세부기준"
        started=time.monotonic()
        status, refs=fetch(base+" "+goal,domains,budget,topic,anchors)
        refs=[r for r in refs if any(search.compact(a) in search.compact(r["name"]+r["summary"][:250]) for a in anchors)]
        left=budget-(time.monotonic()-started)
        if name=="국가근로" and left>=1 and status!="unavailable" and set(state.get("detailNeeds",[])) & {"quota","selection","eligibility"}:
            other, more=fetch("국가근로 희망근로지 "+goal,["sejong.korea.ac.kr"],left,topic,anchors)
            refs.extend(r for r in more if "국가근로" in search.compact(r["name"]) and r["url"] not in {s["url"] for s in refs})
            if other=="unavailable" and not refs:
                return other,[]
        return ("ok" if refs else "unavailable" if status=="unavailable" else "empty"),refs
    if state.get("programName"):
        from .programs import PUBLIC_NAMES
        name = state["programName"]
        if name not in PUBLIC_NAMES or budget < 1:
            return "not_requested", []
        settings = get_settings()
        if not settings.web_search_enabled or not settings.tavily_api_key:
            return "disabled", []
        goal = {"eligibility":"신청 자격 선발 기준","benefit":"지원 금액","documents":"제출 서류","application":"신청 기간 방법"}.get(state.get("lastIntent"),"사업 안내")
        goal = " ".join(followup.LABELS[k] for k in state.get("detailNeeds",[]) if k!="search") or goal
        if state.get("_deep"):
            goal+=" 세부 기준 첨부파일 모집요강"
        status, refs = fetch(name+" 장학금 "+goal,["www.kosaf.go.kr","sejong.korea.ac.kr"],budget,"장학금",[name])
        refs = [r for r in refs if name in search.compact(r["name"]) and not (name=="푸른등대" and re.search("한수원|삼성",r["name"]))]
        return ("empty" if status=="ok" and not refs else status),refs
    if not topic or topic=="기타" or not (search.public_words(topic) or topic in search.ALIASES):
        return "not_requested", []
    gaps = followup.coverage(rows,state.get("detailNeeds",[]))
    missing = state.get("_deep") or gaps or not rows or any(not (r.get("period") or r.get("deadline"))
                              or "상이" in str(r.get("period")) for r in rows)
    if not state.get("_deep") and not gaps and not search.current_only(text) and rows and state.get("subject") and any(r.get("deadline") or r.get("estimate") for r in rows) and not re.search("최신|최근|언제|다음|웹|다른|신규|더 찾아|지원금|정부|서류",text):
        return "not_requested", []
    if not search.current_only(text) and not missing and not re.search("추가|다른|더 찾아|최근|최신|준비|서류|문의|언제|다음|웹 검색|지원금",text):
        return "not_requested", []
    settings = get_settings()
    if not settings.web_search_enabled or not settings.tavily_api_key:
        return "disabled", []
    if budget < 1:
        return "unavailable", []
    school = state.get("explore") == "school"
    sites = ["sejong.korea.ac.kr"] if school else list(SITES.get(topic, ()))
    if school and topic=="교환학생":
        sites.append("foundation.miraeasset.com")
    if school and topic in ("장학금","해외 인턴","현장실습","어학시험","창업 지원"):
        sites.extend(SITES[topic])
    if not school and (not sites or topic in ("교통비","주거","장학금") or state.get("officialFocus")):
        sites.extend(PUBLIC)
    if state.get("officialFocus") and topic=="전자기기":
        sites = list(PUBLIC)
    region = state.get("regionScope")
    if not school and region in ("seoul","both"):
        sites.extend(["www.seoul.go.kr", "youth.seoul.go.kr"])
    if not school and region in ("sejong","both"):
        sites.append("www.sejong.go.kr")
    # Construct queries solely from approved public terms, even for model-supplied plans.
    subject = state.get("subject")
    safe = search.public_words
    base = safe(topic) or safe(" ".join(search.terms_for(topic)[:2]))
    base.extend(followup.LABELS[k] for k in gaps[:2])
    if not school and region in ("seoul","sejong"):
        base.insert(0,"서울" if region=="seoul" else "세종")
    if state.get("requestedPeriod")=="beforeGraduation":
        base.append("졸업예정자")
    if state.get("destination") in search.COUNTRIES:
        base.append(state["destination"])
    inputs = [text,state.get("query",""),*(state.get("preferences") or [])]
    if intent:
        inputs += intent.searchTerms + intent.goals
    extras = safe(" ".join(inputs))
    if topic=="장학금":
        extras.extend(k for k in ("이공계","전액","성적","근로","미래로") if k in "".join(inputs))
    queries = intent.webQueries if intent else []
    if subject in search.ALIASES:
        extras.extend(safe(" ".join(search.terms_for(subject)[:2])))
    prefix = "고려대학교 세종캠퍼스" if school else "대학생"
    first = list(dict.fromkeys(base+safe(queries[0] if queries else "")+extras))[:9]
    if school and intent and "foundation" in intent.sourceTypes and "foundation.miraeasset.com" in sites:
        first.append("재단")
    query = prefix + " " + " ".join(first)
    if re.search("준비|서류|인증", text):
        query += " 준비 서류"
    if search.current_only(text) or re.search("언제|다음|최근|신청|마감", text):
        query += f" {datetime.now(KST).year} 모집 공고"
    anchor = search.terms_for(subject) if subject else []
    started = time.monotonic()
    status, refs = fetch(query,sites,budget,topic,anchor)
    if status!="empty" or not (subject or len(queries)>1):
        return status,refs
    remaining = budget-(time.monotonic()-started)
    if remaining<1:
        return status,refs
    other = safe(queries[1]) if len(queries)>1 else safe(" ".join(anchor[1:]))
    expanded = " ".join(dict.fromkeys(base+other+["장학생" if school else "지원금","모집"]))
    return fetch(expanded,sites,remaining,topic,anchor)


def fetch(query, sites, budget, topic, anchor):
    settings = get_settings()
    try:
        result = httpx.post("https://api.tavily.com/search",
            headers={"Authorization":"Bearer " + settings.tavily_api_key},
            json={"query":query, "search_depth":"basic", "include_domains":sites,
                  "include_domains_mode":"restrict", "include_answer":False,
                  "include_raw_content":"text", "max_results":5},
            follow_redirects=False, timeout=min(3.0,budget))
        result.raise_for_status()
        items = result.json()["results"]
        if not isinstance(items,list):
            raise ValueError
    except (httpx.HTTPError, TypeError, KeyError, ValueError):
        return "unavailable", []
    seen, refs = set(), []
    for item in items[:5]:
        if not isinstance(item,dict):
            continue
        url, title, raw = (item.get(key) for key in ("url","title","raw_content"))
        if not all(isinstance(v,str) and v.strip() for v in (url,title,raw)):
            continue
        try:
            parsed = urlsplit(url)
        except ValueError:
            continue
        if parsed.scheme!="https" or parsed.netloc not in sites or url in seen or len(url)>1000:
            continue
        if ";jsessionid=" in url.lower() or re.search(r"/(?:19|20)\d{2}/",parsed.path) and str(datetime.now(KST).year) not in parsed.path:
            continue
        if title.startswith(("http://","https://")):
            title = parsed.hostname + " 공식 자료"
        if parsed.netloc in ("www.apple.com","www.samsung.com") and not parsed.path.startswith(("/kr","/sec/")):
            continue
        body = " ".join(raw[:60000].split())
        if anchor and not search.relevance(title,body,anchor):
            continue
        if anchor and topic=="교환학생" and not re.search("교환학생|해외교환|해외파견",search.compact(title+body[:1000])):
            continue
        hit = re.search("|".join(map(re.escape,anchor)) if anchor else MATCH.get(topic,re.escape(topic)), body)
        if not hit or len(body)<50 or ("이공계" in query and "이공계" not in title+body):
            continue
        seen.add(url)
        from .details import excerpt, LABELS
        relevant=[excerpt(body,key) for key,label in LABELS.items() if label in query]
        summary=" ".join(dict.fromkeys(filter(None,relevant))) or body[max(0,hit.start()-100):hit.end()+450]
        refs.append(dict(name=title[:120], url=url, summary=summary,
                         status="공식 원문 참고 · 모집 및 자격 미확인", checked=datetime.now(KST).date().isoformat()))
        if len(refs)==2:
            break
    return ("ok" if refs else "empty"), refs


def group(row):
    status, period = row.get("status"), row.get("periodState")
    if "불일치" in (row.get("check") or "") or status=="ineligible" or row.get("eligibility")=="조건 불충족":
        return "excluded"
    if row.get("matchNote"):
        return "alternative"
    if period=="open" or status=="접수 중":
        return "open" if status=="eligible" else "review"
    if period=="upcoming" or status=="접수 예정":
        return "upcoming"
    if row.get("estimate") or row.get("additional"):
        return "forecast"
    if status in ("마감","과거 이력") or period=="closed":
        return "past"
    return "unverified"


def enrich(turn, text, budget, intent=None):
    state = turn["state"]
    preferences = state.get("preferences") or []
    turn["searchConstraints"] = preferences + ["제외 · "+v for v in state.get("excludedTerms",[])] + ["필수 · "+v for v in state.get("requiredTerms",[])]
    groups, components = {}, []
    school = turn.get("scholarships") or []
    for row in school:
        if "소득 무관" in preferences:
            row["matchNote"] = "소득 제한이 없는지 확인이 필요해요." if not row.get("income") else "소득 조건이 있어요."
        elif "전액" in preferences and "전액" not in row.get("tags",[]):
            row["matchNote"] = "전액 지원 여부가 확인되지 않았어요."
    followup.guard(turn)
    constraints.restrict(turn,group)
    school = turn.get("scholarships") or []
    ranked = turn.get("references") or (turn.get("recommendation") or {}).get("results",[])
    official = turn.get("official") or []
    rows = school + ranked + official
    for r in rows:
        if r.get("id"):
            groups.setdefault(group(r),[]).append(r["id"])
    for row in school + official:
        row["resultGroup"] = group(row)
    turn["resultGroups"] = groups
    if turn.get("secondaryTopic"):
        components.append(dict(type="topic",label=turn["secondaryTopic"],
                               lines=[r["name"] for r in turn["secondary"] if group(r) not in ("past","excluded")]))
    if len(rows)>=2 and re.search("비교|차이|둘 다",text):
        state["lastIntent"]="compare"
    for component in components:
        if component["type"]=="topic" and not component["lines"]:
            component["lines"] = ["현재 확인한 모집이 없어요. 이 주제로 더 찾아볼 수 있어요."]
    turn["components"] = [c for c in components if c["lines"]]
    turn["suggestedActions"] = turn.get("actions",[])
    status, refs = "not_requested", []
    missing_major = (state.get("explore")=="school" and personal_query(state.get("query",""))
                     and not state.get("education",{}).get("majorName"))
    comparing = state.get("comparisonIds") and turn.get("references")
    if not comparing and not missing_major and not turn.get("watchIds") and turn["topicRelation"]!="aside" and (rows or turn.get("kind")=="results"):
        status, refs = lookup({**state,"_deep":True} if turn.get("_deep") else state,text,rows,budget,intent)
    if turn["topicRelation"]=="aside" and re.search("소득|지원구간",text.replace(" ","")):
        refs = [dict(name="한국장학재단 · 학자금 지원구간",url="https://www.kosaf.go.kr/ko/tuition.do?pg=tuition04_09_07",
                     summary="학자금 지원구간은 가구의 소득과 재산을 월 소득으로 환산하여 계산한 월 소득인정액을 해당 학기 경곗값과 비교하여 정한다. 기준중위소득에 따라 경곗값이 조정된다.",
                     checked="2026-12-13",status="제도 설명")]
    if state.get("explore")=="school" and campus_only(state.get("query","")) and refs:
        refs = [r for r in refs if any(c["name"].split(" · ")[0] in r["name"]+r["summary"] for c in school)
                and not re.search("국가장학|국가근로|청년창업농",r["name"])]
        if not refs and status=="ok":
            status="empty"
    if state.get("explore")=="school" and personal_query(state.get("query","")):
        major = state.get("education",{}).get("majorName")
        refs = [ref for ref in refs if major and search.compact(major) in search.compact(ref["name"]+ref["summary"])]
        if not refs and status=="ok":
            status = "empty"
    if state.get("subject") and not search.wants_history(text) and refs:
        year = datetime.now(KST).year
        def timely(ref):
            years = re.findall(r"(?<!\d)20\d{2}(?!\d)", ref["name"]) or re.findall(
                r"(?<!\d)20\d{2}(?=년|학년도|[./-]\d)", ref["summary"])
            return not years or max(map(int, years)) >= year - int(not search.current_only(text))
        refs = [ref for ref in refs if timely(ref)]
        if not refs and status == "ok":
            status = "empty"
    if refs and turn.get("_deep"):
        from hashlib import sha256
        refs=[r for r in refs if sha256(r["url"].encode()).hexdigest() not in state.get("researchOwners",[])]
        if not refs and status=="ok":
            status="empty"
    if refs:
        refs = [r for r in refs if constraints.allowed(r,state)]
        if state.get("requestedPeriod")=="beforeGraduation" and not state.get("programName") and state.get("explore")=="school":
            from ..domain.conversation import ChatState
            profile = ChatState.model_validate(state)
            refs = [r for r in refs if followup.before_graduation(profile,r)]
        if not refs:
            status = "empty"
    refs = refs[:3 if turn.get("_deep") else 2]
    web_count = len(refs)
    if state.get("programName") or turn.get("_deep"):
        originals = turn.get("evidence") or []
        refs = originals + [r for r in refs if r["url"] not in {s["url"] for s in originals}]
    turn["searchStatus"] = status
    turn["evidence"] = refs
    subject = state.get("programName") or state.get("subject") or state.get("activeTopicId")
    if subject:
        turn["subject"] = subject
    turn["searchSummary"] = dict(school=len(school), official=len(official), benefits=len(ranked), web=web_count)
    if missing_major:
        turn["searchSummary"]["needsMajor"] = True
    if state.get("explore")=="school" and personal_query(state.get("query","")) and turn["kind"]=="results":
        from ..repositories.scholarships import board_coverage
        from datetime import timedelta
        boards = search.boards_for(state.get("education",{}))
        if boards:
            count = board_coverage(boards,datetime.now(KST).replace(tzinfo=None)-timedelta(days=2))
            turn["searchSummary"]["departmentBoard"] = count==len(boards)
            turn["searchSummary"]["departmentCoverage"] = (
                f"학과 게시판 {count}/{len(boards)}곳 최근 수집 · 교내 공통 공지 포함" +
                (" · 일부 게시판은 최신 자료를 확인하지 못했어요." if count<len(boards) else ""))
        elif not missing_major:
            turn["searchSummary"].update(departmentBoard=False,departmentCoverage="연결된 학과 게시판이 없어 학교 공통 공지에서 확인했어요.")
    turn["evidenceStatus"] = ("sufficient" if any(group(r) in ("open","review") for r in rows)
                              else "partial" if rows or refs else "missing")
    if school:
        turn["programs"] = [r for r in school if r.get("category")=="프로그램"]
        turn["relatedBenefits"] = [r["id"] for r in school if r.get("category")!="프로그램"]
        turn["matchReasons"] = {r["id"]:r.get("reasons",[]) for r in school}
        turn["missingConditions"] = {r["id"]:[r["check"]] for r in school if r.get("check")}
        turn["programHistory"] = {r["id"]:r["history"] for r in school if r.get("history")}
        turn["nextOpportunity"] = {r["id"]:r["estimate"] for r in school if r.get("estimate")}
    turn["alternatives"] = groups.get("alternative",[])
