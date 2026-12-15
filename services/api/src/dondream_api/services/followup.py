"""Typed detail requests and deterministic gates. No conversational text is generated here."""
from datetime import datetime, timezone, timedelta
from difflib import SequenceMatcher
import re

from .region_scope import detect_region_scope

# Map requestedInformation to the actual evidence fields, retaining multiple requirements.
FIELDS = {
    "selection": "선발기준|자체기준|심사기준|뽑아|성적|선발순위|선발방법|평가방식|배점",
    "quota": "몇명|배정인원|선발규모|모집인원|선발인원|정원",
    "documents": "서류|준비물|증빙|사본|첨부파일",
    "period": "언제|기간|기한|마감|일정",
    "method": "어디서신청|신청방법|신청경로|접수절차|신청절차|신청링크|어떻게신청",
    "amount": "얼마(?!나)|금액|지급액|지원규모|얼마나(?:줘|주|받)",
    "contact": "문의|전화번호|담당부서|연락처|어디에물어",
    "examples": "종목|어떤것들|예시|종류|자격증추천|정보보안",
    "coverage": "사용지역|이용지역|어느지역|어디서사용|적용범위|사용가능지역",
    "factcheck": "진짜|맞아|사실|폐지|재확인|다시확인|맞는거",
    "eligibility": "자격(?!증|시험)|조건|신청가능|지원대상|졸업|재학|휴학|신청할수",
    "search": "니가찾|네가찾|직접찾|다시검색|검색안|검색했|찾은거|찾아본|자료가없는|어디까지찾|검색범위",
}
OUTSIDE = re.compile("경기도?|수원|성남|고양시|부천|용인|안양|평택|인천|부산|대전|대구|광주|울산|제주|강원|경상[남북]도|충청[남북]도|전라[남북]도|경남|경북|충남|충북|전남|전북|청주|천안|전주|창원|춘천|포항")
KST = timezone(timedelta(hours=9))


def needs(text, intent):
    q = re.sub(r"\s+","",text)
    supplied = intent.requestedInformation if intent else []
    requested = [v for v in supplied if v in FIELDS]
    hints = q+" "+" ".join(v.replace(" ","") for v in supplied)
    return list(dict.fromkeys(requested+[k for k,v in FIELDS.items() if re.search(v,hints)]))[:4]


def update(state, text, intent=None):
    q = re.sub(r"\s+","",text)
    details = needs(text,intent)
    if re.search("니가찾|네가찾|더자세|구체적|다시찾|아니|그게맞|검색안|자료가없는",q):
        details = list(dict.fromkeys(details + state.unresolved + state.detailNeeds))[:4]
    state.detailNeeds = details
    if OUTSIDE.search(q) and not re.search("경기(?:대|장|관람|관전|종목|침체|활성)",q):
        state.outsideRegion = True
        state.regionScope = "national"
    if region := detect_region_scope(text):
        state.regionScope = region
        state.outsideRegion = False
    if re.search("졸업(?:을)?(?:미뤘|연기|유예|취소)",q):
        state.graduationYearMonth = None
        state.nextTermEnrollment = None
        state.requestedPeriod = None
    match = re.search(r"(20\d\d)년(1[0-2]|0?[1-9])월(?:에)?졸업",q)
    if match and not re.search("친구|동생|가정하면|예를들어",q):
        state.graduationYearMonth = f"{match[1]}-{int(match[2]):02d}"
    if re.search("졸업전|졸업하기전|졸업할때까지",q):
        state.requestedPeriod = "beforeGraduation"
    elif "다음학기" in q:
        state.requestedPeriod = "nextTerm"
    elif "이번학기" in q:
        state.requestedPeriod = "thisTerm"
    if re.search("다음학기.{0,8}(?:미등록|등록.{0,4}(?:불가|못|안해|안할|하지않)|등록할수없|등록안|등록하지못)|이번학기(?:를)?마치고졸업",q):
        state.nextTermEnrollment = "no"
    elif re.search("다음학기.{0,6}등록(?:할거|예정|했어|해요)",q):
        state.nextTermEnrollment = "yes"


def conflict(state, period, today=None):
    """Only apply to records requiring enrollment during the named semester."""
    today = today or datetime.now(KST).date()
    match = re.search(r"(20\d\d)학?년(?:도)?[^0-9]{0,50}([12])학기",period)
    if not match:
        return False
    start = f"{match[1]}-{'03' if match[2]=='1' else '09'}"
    upcoming = next(f"{year}-{month}" for year in (today.year,today.year+1) for month in ("03","09")
                    if f"{year}-{month}">today.strftime("%Y-%m"))
    return bool((state.graduationYearMonth and state.graduationYearMonth < start)
                or (state.nextTermEnrollment=="no" and start==upcoming))


def repeats(before, after):
    def norm(s):
        return re.sub("마다|별로","",re.sub(r"\W","",s))
    a,b=norm(before),norm(after)
    if not a or not b:
        return False
    if re.findall(r"\d+",a)!=re.findall(r"\d+",b):
        return False
    return a==b or (min(len(a),len(b))>=20 and SequenceMatcher(None,a,b,autojunk=False).ratio()>.91)

LABELS = dict(selection="선발 기준",quota="배정 인원",documents="제출 서류",period="신청 기간",method="신청 방법",
              amount="지원 금액",contact="문의처",examples="세부 종목",coverage="적용 범위",factcheck="공식 발표",
              eligibility="자격 요건",search="검색 범위")
TOPICS = {"국가근로":"장학금","국가기술자격":"취업","K-패스":"교통비"}
SIGNALS = {"국가근로":"국가근로|근로장학","국가기술자격":"국가기술자격|정보보안(?:기사|산업기사)|자격증.*응시료|응시료.*자격",
           "K-패스":"k-?패스|케이패스"}
CLEAR = r"새질문|처음부터|비교|말고|다른장학|전체장학|우리학교장학|관심등록|정부.*찾아"


def target(state,text,intent,labels):
    q = re.sub(r"\s+","",text.lower())
    if re.search(CLEAR,q) or ("국가장학" in q and "국가근로" in q):
        return None
    direct = next((name for name,pattern in SIGNALS.items() if re.search(pattern,q)),None)
    if direct:
        return direct
    if state.outsideRegion and OUTSIDE.search(q) and re.search("환승|교통",q):
        return "K-패스"
    if state.programName in TOPICS:
        if intent and intent.relation=="switch" and intent.topic and intent.topic!=TOPICS[state.programName]:
            return None
        if labels and TOPICS[state.programName] not in labels:
            return None
        if re.search("국가장학|푸른등대|성적장학|미래로|희망사다리",q):
            return None
        if state.detailNeeds or re.search("찾아|자세|그러면|그럼|그거|다시",q) or intent and intent.relation=="continue":
            return state.programName
    if state.focusedBenefitId=="national-work-study" and not labels and state.detailNeeds:
        return "국가근로"
    return None


def coverage(rows, requested):
    """Use the source fields, not the repeated question or the assistant's previous reply."""
    patterns=dict(selection="선발기준|면접|배점|우선선발|우선순위|평가항목",quota=r"(?:선발|배정|정원|모집).{0,16}\d+명",
                  documents="제출서류|증명서|증빙서류|신청서|사본",period="신청기간|접수기간|신청기한|마감일",
                  method="신청방법|신청절차|온라인신청|포털|홈페이지|큐넷",amount=r"\d+(?:만)?원|\d+%|시급",
                  contact="문의처|담당부서|문의전화",examples="산업기사|처리기사|보안기사|기능사",
                  coverage="이용범위|이용지역|이용가능|교통수단|광역버스",eligibility="재학생|신청대상|신청자격|지원대상|신청조건|학적|구간",
                  factcheck="공식발표|보도자료|사실관계|시행일")
    body = " | ".join(str(r.get(k,"")) for r in rows for k in ("summary","criteria","benefit","target","method","documents","period","notice","eligibility","check","extracts","criteriaEvidence","guide","forms"))
    body = re.sub(r"\s+","",body)
    return [key for key in requested if key in patterns and not re.search(patterns[key],body)]


def before_graduation(state, row):
    label = str(row.get("name",""))
    text = " ".join(str(row.get(k) or "") for k in ("target","summary","check","criteria","notice"))
    return bool(re.search(r"졸업\s*예정|졸업\s*전|당해 학기|이번 학기",label+" "+text)
                and not re.search(r"졸업\s*예정.{0,10}(?:불가|제외|제한)",text)
                and not conflict(state,(row.get("deadline") or "")[:4]+"년 "+label)
                and not conflict(state,label+" "+text))


def guard(turn):
    """Remove out-of-period student awards before the answer and UI are assembled."""
    from ..domain.conversation import ChatState
    state=ChatState.model_validate(turn["state"])
    if not state.graduationYearMonth and state.nextTermEnrollment!="no":
        return
    def keep(row):
        if state.requestedPeriod=="beforeGraduation" and not state.programName and state.explore=="school":
            return before_graduation(state,row)
        period = str(row.get("period") or row.get("name",""))
        if row.get("id") in ("work","national"):
            period = (row.get("deadline") or "")[:4]+"년 "+row.get("name","")
        student = row.get("id") in ("national","work","national-scholarship-1","national-work-study") or "재학생" in str(row.get("target",""))
        return not (student and conflict(state,period))
    for key in ("references","scholarships","official"):
        if turn.get(key):
            turn[key] = [r for r in turn[key] if keep(r)]
    ranked = turn.get("recommendation")
    if ranked:
        results = [r for r in ranked["results"] if keep(r)]
        if len(results)<len(ranked["results"]):
            ranked["results"]=results
            ranked["count"]=ranked["totalCount"]=len(results)
            ranked["evidence"]=[r for r in ranked.get("evidence",[]) if r["benefitSlug"] in {c["id"] for c in results}]


def research(turn, records, today=None):
    from ..domain.conversation import ChatState
    state = ChatState.model_validate(turn["state"])
    today = today or datetime.now(KST).date()
    keys = [k for k in state.detailNeeds if k in LABELS]
    if not (keys or state.lastIntent in ("overview","compare","eligibility","documents","application","benefit") or state.programName or state.outsideRegion or state.graduationYearMonth or state.nextTermEnrollment):
        return {}
    year = today.year + int(today.month >= 9)
    term = f"{year}년 {2 if 3 <= today.month < 9 else 1}학기"
    missing = coverage(records, keys)
    work = state.programName == "국가근로"
    if work:
        matching = [r for r in records if re.search(term.replace("년 ",r"(?:학)?년(?:도)?[^0-9]{0,30}"),r.get("name",""))]
        for k in coverage(matching, keys):
            if k in ("quota","selection") and k not in missing:
                missing.append(k)
    turn["state"]["unresolved"] = missing
    for topic in turn["state"].get("topics",[]):
        if topic["id"] == state.activeTopicId:
            topic["unresolved"] = missing
    turn["research"] = dict(requested=[LABELS[k] for k in keys], missing=[LABELS[k] for k in missing],
                            outsideRegion=state.outsideRegion, sources=len(records), web=turn["searchStatus"])
    winter = next((r["id"] for r in records if work and r.get("id") and "동계" in r.get("name","") and str(year-1) in r["name"] and "1학기" in term
                   and r.get("status")=="마감" and "졸업예정" in re.sub(r"\s+","",r.get("summary",""))), None)
    incompatible = work and conflict(state,term,today)
    if incompatible:
        turn["research"]["blockedTerm"] = term
    if incompatible and winter and set(keys).isdisjoint({"selection","quota","contact","documents","amount"}):
        source = next(r for r in records if r["id"]==winter)
        quote = source.get("extracts",{}).get("target","")
        quote = re.split(r"\d+\.\s*신청\s*기간| … ",quote)[0]
        quote = re.sub(r"^.*?신청\s*대상\s*[-:：]?\s*","",quote).strip()
        if "재학" in quote and "졸업" in quote:
            turn["research"]["closedNotice"] = dict(name=source["name"],quote=quote)
    return dict(enrollmentBlocked=incompatible, winterNotice=winter, research=turn["research"], today=today.isoformat(), nextTerm=term,
                graduationYearMonth=state.graduationYearMonth, nextTermEnrollment=state.nextTermEnrollment,
                requestedPeriod=state.requestedPeriod, enrollmentConflict=incompatible and set(keys).isdisjoint({"selection","quota","search","contact","documents","amount"}))


def check_answer(message, decision):
    if decision.get("enrollmentBlocked") and re.search(
            r"(?:신청|참여)(?:을|를|가)?\s*(?:하실 수 있|할 수 있|가능(?:해|합|하신))", message):
        raise ValueError("term_conflict")
    if decision.get("enrollmentConflict"):
        if not re.search("졸업|등록|재학|학적",message) or re.search("소득.{0,10}(알려|몇)|졸업.{0,20}참여.{0,4}가능해",message):
            raise ValueError("term_conflict")
        if decision.get("winterNotice") and re.search("동계.{0,18}(?:접수 중|신청 가능|신청할 수 있)",message):
            raise ValueError("term_conflict")
        if decision.get("winterNotice") and not decision["research"].get("closedNotice") and not (re.search("동계|방학",message) and re.search("마감|끝났|종료|지났",message)):
            raise ValueError("term_conflict")
    research = decision.get("research",{})
    requested = research.get("requested",[])
    if decision.get("recheck") and not re.search("검색|조회|찾아|찾지|조사|확인한|살펴|공식 자료|웹",message):
        raise ValueError("search_status")
    if research.get("web") in ("not_requested","disabled","unavailable","empty") and re.search(
            "웹.{0,8}검색.{0,6}(?:성공|정상|완료)|웹.{0,5}검색.{0,5}(?:통해|결과).{0,15}(?:찾았|확인했)",message):
        raise ValueError("search_status")
    if decision.get("programName")=="K-패스" and "적용 범위" in requested and not research.get("outsideRegion"):
        if not re.search("전국|거주지 (?:외|밖)|다른 지역",message):
            raise ValueError("missing_detail")
    if research.get("outsideRegion") and "공식 발표" in requested and not re.search("범위|서울|세종|전국 공통",message):
        raise ValueError("outside_region")
    if "배정 인원" in research.get("missing",[]) and re.search(
            r"(?:근로지|기관|부서|학과)(?:별로|마다|별|당)\s*(?:각각|모두|각)?\s*\d+\s*명|(?:아직|현재)\s*(?:공고|공지|공개)되지 않",message):
        raise ValueError("unsupported_scope")
    if decision.get("deeperSearch"):
        if "배정 인원" in research.get("missing",[]) and re.search(r"\d+\s*명",message) and not re.search("지난|당시|과거|예시|이전",message):
            raise ValueError("missing_detail")
        return
    if decision.get("programName") == "국가근로" and "배정 인원" in research.get("missing",[]):
        if not re.search("확인.{0,10}(?:어렵|어려|못|없|필요|되지|할 수 없)|제시되지|안내되지|알려지지|공고되지|제공되지|확정되지|공개된.{0,10}없|미확인|나오지|자료.{0,6}없|명시되지|알 수 없|공개되지|부족|찾지 못|불분명",message):
            raise ValueError("missing_detail")
        if re.search(r"면접|백분위|배점|[0-9]구간",message) and not re.search("지난|이전|과거|당시|예시|전 학기|2학기",message):
            raise ValueError("missing_detail")
    if decision.get("programName") and len(requested)>1:
        for key,pattern in {"quota":"인원|정원|명|배정|규모","selection":"선발|기준|심사|면접|배점",
                            "documents":"서류|제출|증빙|사본|증명","period":"기간|일정|기한|마감|월|일자"}.items():
            if LABELS[key] in requested and not re.search(pattern,message):
                raise ValueError("missing_detail")
