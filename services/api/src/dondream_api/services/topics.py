"""Transient search scopes. Never restore a pending consent or cached eligibility."""
import re
from contextvars import ContextVar
from . import search, scholarships, constraints, ai_explanation, academic, programs, followup
from .official_search import format_rows
from ..repositories.mysql import imported_references

from ..domain.conversation import ChatState, SearchState, Topic, TurnIntent
from . import conversation as flow
from .scholarships import TAGS, YES, compact

plan = ContextVar("search_plan", default=None)

PATTERNS = {
    "장학금": "장학|이공계|국가근로|미래로|등록금|학자금|성적우수",
    "전자기기": "전자기기|태블릿|노트북|맥북|아이패드|스마트폰|애플|갤럭시|컴퓨터",
    "교통비": "교통|통학|기후동행|케이패스|k-?패스|버스비|지하철",
    "주거": "월세|주거|행복주택|전세|자취|중개보수",
    "생활비": "생활비|식비",
    "취업": "취업|면접|자격증|응시료|인턴|일경험",
    "교육": "교육비|수강료|소프트웨어|오피스",
    "건강": "건강|의료|심리상담",
    "문화": "문화|도서관",
    "기타": "항공권|여행경비",
}
BACK = r"아까|이전|처음에|먼저보던|다시보|돌아가|좀전에|원래보던"
prepared = flow.prepared


def named(text):
    q = compact(text)
    return sorted((k for k, p in PATTERNS.items() if re.search(p, q)),
                  key=lambda k: re.search(PATTERNS[k], q).start())


def remember(state):
    if not state.activeTopicId:
        return state
    snapshot = Topic(id=state.activeTopicId, **state.model_dump(include=set(SearchState.model_fields)))
    state.topics = [snapshot, *(t for t in state.topics if t.id != snapshot.id)][:6]
    return state


def switch(state, target, resume=False):
    state = remember(state.model_copy(deep=True))
    previous = next((t for t in state.topics if t.id == target), None) if resume else None
    fields = previous.model_dump(exclude={"id"}) if previous else {
        "explore": "school" if target == "장학금" else "public"}
    return ChatState(**fields, activeTopicId=target, topics=state.topics, profile=state.profile,
                     education=state.education, gpa=state.gpa, gpaScale=state.gpaScale,
                     graduationYearMonth=state.graduationYearMonth,nextTermEnrollment=state.nextTermEnrollment)


def interpret(req):
    state = req.state
    catalog = [] if state.explore=="school" else flow.catalog_for_scope(flow.load_catalog(), state.regionScope)
    schema = TurnIntent.model_json_schema()
    schema["required"] = ["action", "relation", "topic"]
    data = state.model_dump(exclude_none=True, exclude={"education", "topics"})
    data["topics"] = [t.id for t in state.topics]
    question = None if state.explore == "school" else flow.current_question(data["profile"], state, catalog)
    if state.academicField:
        question = {"field":state.academicField,"prompt":academic.PROMPTS[state.academicField]}
    response = flow.invoke_explainer({
        "task": "interpret", "message": req.message, "history": flow.composing.get() or [],
        "schema": schema, "state": data, "question": question,
        "catalog": [{k:r[k] for k in ("id","name","category","provider")} for r in catalog],
    }, read_timeout=6)
    return TurnIntent.model_validate(response["intent"])


def detailed_turn(req, state, subject, intent, returning):
    text = req.message or state.query
    q = compact(text)
    relation = "continue"
    if state.activeTopicId != subject:
        resume = bool(returning and any(t.id==subject for t in state.topics))
        state = switch(state,subject,resume)
        if not resume:
            state.explore = "public" if req.state.explore=="public" and not req.state.activeTopicId else "school"
        relation = "resume" if resume else "switch"
    if not state.activeTopicId or state.explore is None:
        state.explore = "school"
    constraints.update(state, text, intent)
    state.activeTopicId = state.subject = subject
    state.query, state.queryConfirmed = subject, True
    destination = next((name for name in search.COUNTRIES if name in text),None)
    if destination:
        state.destination = destination
        if relation == "continue":
            relation = "refine"
    terms = search.terms_for(subject,intent)
    negative = re.search("말고|제외|안봐|빼줘|싫|지마|지말|않|필요없|아니요|원치|안해|안찾|안보|됐어",q)
    public = (re.search("정부|지자체|지역(에서도|으로|도|혜택|지원)",q) and not negative
              or state.offer=="public" and re.match(YES,q))
    if (negative and re.search("정부|지역|지자체",q)) or re.search("학교만|학교에서만|학교로|교내로|학교다시",q):
        state.explore = "school"
    if public or state.explore=="public":
        state.explore, state.offer, state.schoolIds, state.schoolFocus = "public", None, None, None
        state.regionScope = flow.resolve_region_scope(message=text,query="",current=state.regionScope)
        rows = imported_references(terms,state.regionScope)
        cards = format_rows(rows,terms[0],state.regionScope,state.profile.model_dump(exclude_none=True),True,30)["results"]
        cards = [c for c in cards if search.relevance(c["name"],c.get("summary") or "",terms)]
        return flow.official_answer(state,text,subject,cards[:5],flow.requested_sections(text),state.officialFocus),relation,None
    state.officialFocus = None
    cards = search.school_results(subject,terms,state,scholarships.catalog(),text)
    state.schoolIds = [c["id"] for c in cards]
    focus = next((c for c in cards if c["id"]==state.schoolFocus),None)
    if re.search("첫번째|두번째|1번|2번",q):
        index = int(bool(re.search("두번째|2번",q)))
        focus = cards[index] if index<len(cards) else None
    elif re.search("파견절차|파견프로그램|학교프로그램",q):
        focus = next((c for c in cards if c["category"]=="프로그램"),None)
    elif "장학" in q and not re.search("프로그램|파견|교환학생|교환장학",q):
        focus = next((c for c in cards if c["category"]!="프로그램"),None)
    state.schoolFocus = focus["id"] if focus else None
    families = [c for c in cards if c.get("series")]
    watch = []
    save = re.search("관심.*(추가|등록|담아|저장)|다음모집.*알려줘|소식받기",q) or state.offer=="watch" and re.match(YES,q)
    if req.action=="message" and save and not negative and not req.resumeTopicId and not re.search("방법|어떻게|취소|해제|하지|말아|하지마|빼",q):
        if focus and not "다음모집" in q:
            watch = [focus["id"]]
        elif len(families)==1:
            watch = [families[0]["id"]]
    state.offer = None if watch or negative or focus and not focus.get("series") else "watch" if len(families)==1 else "public" if not cards else None
    actions = ["파견 프로그램 절차","장학금 준비 서류"] if subject=="교환학생" else ["신청 방법","준비 서류"]
    if state.offer=="watch":
        actions.append("다음 모집 관심에 추가")
    actions.append("정부·지역도 찾아줘")
    return scholarships.reply(state,"",cards,actions if cards else ["정부·지역도 찾아줘","우리 학교 장학금"],watch),relation,None


def consultation(req, state, intent, labels):
    if req.resumeTopicId:
        prior = next((t for t in state.topics if t.id==req.resumeTopicId and t.id!=state.activeTopicId),None)
        if prior and prior.programName and (prior.programName in followup.TOPICS or re.fullmatch("[가-힣a-z0-9]{3,20}",prior.programName)):
            state = switch(state,prior.id,True)
            refs,official = programs.collect(prior.programName,state,imported_references)
            state.lastIntent = "overview"
            return flow.output(state,"results","",evidence=refs,official=official,actions=["신청 조건","지원 금액","신청 방법"]), "resume",None
        return None
    if req.action != "message" or state.academicField:
        return None
    q = compact(req.message)
    if state.retryField=="incomeBracket" and state.explore=="school" and q in ("나","가","다","라","마","모름","몰라","모르겠어","모르겠어요"):
        state.profile.incomeBracket = q if len(q)==1 else "unknown"
        state.retryField = state.retryCount = None
        state.query = state.query or "우리 학교 장학금"
        state.queryConfirmed = True
        cards = scholarships.recommend(state.query,state)[:12]
        state.schoolIds = [c["id"] for c in cards]
        return scholarships.reply(state,"",cards,["성적 장학금","다른 장학금"]), "refine",None
    if q in ("나","모름","몰라","모르겠어","모르겠어요") and not state.retryField:
        pending = state.explore == "public" and not state.comparisonIds and not state.programName and state.queryConfirmed and flow.current_question(
            state.profile.model_dump(exclude_none=True),state,flow.catalog_for_scope(flow.load_catalog(),state.regionScope))
        if not pending:
            return flow.output(state,"message","",actions=["내 조건으로 확인","신청 조건","다른 장학금"]), "clarify", None
    bracket = re.search(r"(?<![\d.~+-])(\d{1,3})구간(?=인데|이야|이에요|입니다|이고|이거든|이라고|인나|이라|인내|$)",q)
    if state.retryField=="incomeBracket" and re.fullmatch(r"\d{1,3}",q):
        bracket = re.fullmatch(r"(\d+)",q)
    if bracket and (state.explore=="school" or state.activeTopicId=="장학금" or "장학금" in labels) and not re.search("기준|신청조건|장학금은|뜻|가정|친구",q):
        value = int(bracket[1])
        if not 1<=value<=10:
            question = dict(field="incomeBracket",prompt=flow.GUIDANCE["incomeBracket"][0],benefitCount=0,canSkip=True)
            return flow.retry_question(state,question),"continue",None
        state.profile.incomeBracket = value
        state.retryField = state.retryCount = None
        if not state.programName and (state.explore=="school" and state.activeTopicId in (None,"장학금") or state.comparisonIds and state.activeTopicId=="장학금"):
            goal = state.query if state.explore=="school" and state.query and not state.schoolFocus else "우리 학교 장학금"
            if state.explore!="school":
                state = switch(state,"장학금")
            state.activeTopicId = "장학금"
            state.schoolFocus = state.comparisonIds = state.focusedBenefitId = state.officialFocus = None
            state.query, state.queryConfirmed, state.lastIntent = goal, True, "discover"
            cards = scholarships.recommend(goal,state)[:12]
            state.schoolIds = [r["id"] for r in cards]
            state.offer = "public"
            return scholarships.reply(state,"",cards,["성적 장학금","근로 장학금","정부·지역도 찾아줘"]), "refine",None
    if state.outsideRegion and followup.OUTSIDE.search(q) and "factcheck" in state.detailNeeds:
        if labels and state.activeTopicId not in labels:
            state = switch(state,labels[0])
            state.detailNeeds = followup.needs(req.message,intent)
            state.outsideRegion = True
            state.regionScope = "national"
        return flow.output(state,"message","",actions=["전국 공통 혜택","서울 혜택","세종 혜택"]),"refine",None
    name = programs.identify(req.message,intent)
    if not name:
        name = followup.target(state,req.message,intent,labels)
    if name in followup.TOPICS:
        changed = name != state.programName
        if changed:
            before = state
            state = switch(state,followup.TOPICS[name])
            state.detailNeeds = before.detailNeeds
            state.outsideRegion = before.outsideRegion and bool(followup.OUTSIDE.search(q))
            state.requestedPeriod = before.requestedPeriod if name=="국가근로" else None
        state.regionScope = "national" if state.outsideRegion else state.regionScope
        state.programName = state.query = name
        state.queryConfirmed = True
        state.lastIntent = programs.goal_for(req.message,intent)
        refs,official = programs.collect(name,state,imported_references)
        actions = {"국가근로":["우리 학교 자체 선발 기준","근로지별 배정 인원","신청 방법"],
                   "국가기술자격":["어떤 종목이 있어?","정보보안 자격증","신청 방법"],
                   "K-패스":["사용 지역","신청 방법","환급 금액"]}[name]
        return flow.output(state,"results","",evidence=refs,official=official,actions=actions),"switch" if changed else "refine",None
    if state.outsideRegion and followup.OUTSIDE.search(q) and not name:
        state = switch(state, next(iter(labels),"기타"))
        state.outsideRegion = True
        state.regionScope = "national"
        state.query = "전국 공통"
        state.queryConfirmed = True
        topic = {"주거":"월세","장학금":"장학금","취업":"취업","생활비":"생활비"}.get(state.activeTopicId)
        if topic and "factcheck" not in followup.needs(req.message,intent):
            state.explore = "public"
            rows = imported_references(topic,"national")
            cards = format_rows(rows,topic,"national",state.profile.model_dump(exclude_none=True),True,10)["results"]
            cards = [c for c in cards if topic in compact(c["name"]) and re.search("청년|대학생|학부생",c["name"]+str(c.get("target") or ""))]
            if cards:
                state.query = topic
                return flow.official_answer(state,req.message,topic,cards[:3],flow.requested_sections(req.message),None),"switch",None
        return flow.output(state,"message","",actions=["전국 공통 장학금","전국 교통비 혜택"]),"switch",None
    if state.graduationYearMonth and state.requestedPeriod=="beforeGraduation" and "졸업" in q and not name:
        state = switch(state,"장학금")
        state.requestedPeriod = "beforeGraduation"
        state.query, state.queryConfirmed = "졸업 전 학교 혜택", True
        cards = scholarships.recommend("학교 게시판 장학금",state)
        cards = [r for r in cards if r["status"]=="접수 중" and not r.get("estimate") and
                 followup.before_graduation(state,r)]
        state.schoolIds = [r["id"] for r in cards[:12]]
        state.offer = "public"
        return scholarships.reply(state,"",cards[:12],["졸업 전 국가근로 가능해?","정부·지역도 찾아줘"]), "refine",None
    if not name and state.programName not in followup.TOPICS and state.programName and (not labels or (set(labels)=={"장학금"} and re.search("그장학금|이장학금|해당장학금",q))) and not re.search("정부|지역|다른|전체|말고|돌아|관심",q):
        if re.search(programs.FOLLOW,q) or bracket or state.detailNeeds and not (intent and intent.relation=="switch") or intent and intent.relation=="continue":
            name = state.programName
    if name and re.fullmatch("[가-힣a-z0-9]{3,20}", name) and not re.search("말고$|제외|관심등록",q):
        refs,official = programs.collect(name,state,imported_references)
        if refs or official or name in programs.PUBLIC_NAMES:
            changed = name != state.programName
            if changed:
                state = switch(state,"장학금")
                followup.update(state,req.message,intent)
            state.programName = state.query = name
            state.queryConfirmed = True
            state.lastIntent = programs.goal_for(req.message,intent)
            actions = [a for k,a in (("eligibility","신청 조건"),("benefit","지원 금액"),("application","신청 방법"),("documents","준비 서류")) if k!=state.lastIntent]
            return flow.output(state,"results","",evidence=refs,official=official,actions=actions), "switch" if changed else "continue",None
    if state.programName and labels and "장학금" not in labels:
        return None  # switch() snapshots this named program for a later resume.
    if state.programName:
        state.programName = None
        state.query, state.queryConfirmed = "", False
    return None


def resolve(req):
    state = req.state.model_copy(deep=True)
    q = compact(req.message if req.action == "message" else state.query)
    if state.explore=="school" and q=="우리학교장학금":
        state.excludedTerms, state.requiredTerms, state.availability = [], [], None
    if q in ("전체다시보기","모집조건해제") and state.availability:
        state.availability = None
        req = req.model_copy(update={"message":state.activeTopicId if state.subject else "우리 학교 장학금" if state.explore=="school" else state.query,"state":state})
        q = compact(req.message)
    labels = named(q)
    if req.action=="message" and not req.resumeTopicId:
        followup.update(state,req.message)
    active = state.activeTopicId
    if not active and state.queryConfirmed and state.query and req.action != "onboard":
        active = state.activeTopicId = next(iter(named(state.query)), None)
    previous = [t.id for t in state.topics if t.id != active]
    control = req.action != "message" or req.resumeTopicId or re.match(YES, q) or re.fullmatch("관심에?추가|관심등록해줘", q) or re.fullmatch(
        "학교만|학교장학금만볼게요|정부·지역혜택|정부·지역도찾아줘|우리학교장학금|아니요?|모름", q)
    text = req.message or state.query
    explicit = search.subject_for(text)
    control = control or re.fullmatch(r"[-+0-9./]+(?:점|학년|구간)?",q) or re.fullmatch("관심.*(추가|등록)|다음모집관심에추가",q)
    if state.academicField:
        control = control or academic.norm(text) in academic.MAJORS or text in academic.VALUES.get(state.academicField,[])
    # Exact named lookups and unambiguous replies need one generation, not two.
    if not state.academicField and req.action=="message" and not req.resumeTopicId:
        known = programs.identify(text,None)
        direct = any(re.search(pattern,q) for pattern in followup.SIGNALS.values())
        simple = (followup.target(state,text,None,labels) and (direct or state.detailNeeds and len(q)<26) and not re.search("비교|같이|말고|제외|변경|수정",q)
                  or known and not state.programName and not re.search("비교|같이|차이|말고|제외",q)
                  or state.programName and not labels and re.fullmatch(r"(?:그럼|그거|그건)?(?:신청)?(?:조건|방법|자격|지원금액|금액|준비서류|서류|얼마|지금신청|신청기간)(?:이뭐야|이뭔데|알려줘|나주는데|할수있어|이야)?[?.!]*",q)
                  or q in ("나","모름") or re.fullmatch(r"(?:아니)?\d{1,3}구간인데뭐(?:줘|주냐고)[?!]*",q))
        if simple:
            special = consultation(req,state,None,labels)
            if special:
                return special
    intent = None
    if not control or req.action=="onboard" and text:
        try:
            intent = interpret(req.model_copy(update={"state":state,"message":text}))
            plan.set(intent)
        except (ConnectionError, ai_explanation.ProviderUnavailable):
            raise
        except Exception:
            if not (explicit or labels or state.subject or active=="장학금" and re.search("지금|언제|서류|마감",q)):
                return flow.output(state,"fallback","",failure="provider"), "continue", None
    if intent:
        followup.update(state,text,intent)
    special = consultation(req,state,intent,labels)
    if special:
        return special
    academic_turn = academic.collect(req,state,intent)
    if academic_turn is not None:
        return academic_turn, "continue" if active=="장학금" else "switch", None
    detail = explicit
    if req.resumeTopicId:
        if req.resumeTopicId not in previous:
            raise ValueError("unknown previous topic")
        detail = req.resumeTopicId if req.resumeTopicId not in PATTERNS else None
    elif state.subject and not explicit and (not labels or set(labels)<= {"장학금","생활비"}):
        changing = (intent and intent.relation=="switch" and intent.subject and intent.subject in text
                    and not re.search("정부|지역|관심|장학금",q) and not any(k in text for k in search.COUNTRIES))
        if not changing and not re.search("우리학교장학|전체장학|국가근로|국가장학|이공계|성적장학|미래로|소득.*(뜻|뭐)",q):
            detail = state.subject
    if intent and not detail and not req.resumeTopicId and intent.action=="discover" and not labels:
        detail = search.subject_for(intent.subject or intent.query or "")
    if intent and not detail and not labels and not req.resumeTopicId and intent.action=="discover":
        phrase = (intent.subject or "").strip()
        if re.fullmatch("[가-힣 ]{2,28}",phrase) and phrase not in PATTERNS and compact(phrase) in q and intent.topic in ("기타","교육",None):
            detail = phrase
    if state.explore=="school" and re.search("내학과|학과와|심화전공|내학년|내전공",q) and not explicit:
        detail = None
    if state.explore=="school" and re.search("우리학교|교내|학교에서",q):
        detail = detail or next((w for w in ("면접비","응시료","교통비","노트북","월세") if w in q),None)
    if detail and not re.search("소득(분위|구간).*(뜻|뭐)",q):
        turn, relation, _ = detailed_turn(req,state,detail,intent,req.resumeTopicId or re.search(BACK,q))
        another = next((name for name,aliases in search.ALIASES.items() if name != detail
                        and any(a in q for a in aliases)),None)
        if another and not re.search("말고|대신|제외",q) and re.search("같이|이랑|각각|함께|그리고|비교|둘다",q):
            return turn,"compound",another
        other = next((value for value in labels if value not in ("취업","교육","장학금","생활비","기타")),None)
        if other and re.search("이랑|하고|같이|둘다|함께|각각|그리고|동시에",q) and not re.search("말고|대신|제외",q):
            return turn,"compound",other
        return turn,relation,None
    target = req.resumeTopicId or next(iter(labels), None)
    if len(labels)>1 and re.search("말고|대신",q):
        target = labels[-1]
    if not target and intent and intent.topic != "기타" and (not active or intent.relation in ("switch","resume","compound")):
        target = intent.topic
    returning = req.resumeTopicId or re.search(BACK, q) or (intent and intent.relation == "resume")
    if returning and not target and len(previous)>1:
        state.offer = None
        return flow.output(state,"message","", actions=[f"아까 {t} 다시 보여줘" for t in previous]), "clarify", None
    if returning and not target and previous:
        target = previous[0]
    if req.resumeTopicId and target not in previous:
        raise ValueError("unknown previous topic")
    relation = "continue"
    second = None
    if re.search("소득분위|소득구간|지원구간|백분위|초과학기", q) and re.search("뭐|무슨|뜻|의미|설명", q) or (
            intent and intent.relation == "aside" and not labels):
        state.offer = None
        return flow.output(state,"message",""), "aside", None
    if intent and intent.action == "out_of_scope" and not labels and not returning:
        state.offer = None
        return flow.output(state,"message",""), "aside", None
    if (active and active!="장학금" and not labels and re.search("정부|지역|지자체",q)
            and re.search("찾|보여|검색|알려|넓혀",q) and not re.search("말고|빼|안해|하지마|싫|제외|지마|않",q)):
        subject = {"전자기기":"노트북","교육":"교육비","주거":"월세"}.get(active,active)
        state.explore, state.query, state.offer = "public", subject, None
        state.regionScope = flow.resolve_region_scope(message=req.message, query="", current=state.regionScope)
        lookup = flow.official_search(subject,state.regionScope,profile=state.profile.model_dump(exclude_none=True),local_only=True)
        if lookup["status"]=="unavailable" and subject!="기타":
            raise ConnectionError("public catalog unavailable")
        return flow.official_answer(state,req.message,subject,lookup["results"][:3],[]), "refine", None
    if active == "장학금" and re.search("정부|지역",q) and not labels:
        target = active
    if not active and target and target not in ("장학금","생활비") and state.explore=="school" and not re.search("학교|교내",q):
        state.explore = "public"
    if state.explore == "school" and target == "생활비" and not active and len(labels)==1:
        target = "장학금"
    if active == "장학금" and target == "생활비" and re.search("전액|아니어도|대신|까지주",q):
        target, labels = "장학금", ["장학금"]
    if "장학금" in labels and re.search("생활비성|생활비장학|장학금.*생활비까지",q):
        target, labels = "장학금", ["장학금"]
    if req.action=="message" and re.search("아까|이전",q) and target==active and active=="장학금" and state.explore=="public" and re.search("학교|교내|이공계",q):
        state.explore="school"
        req = req.model_copy(update={"message":"이공계 장학금" if "이공계" in (state.preferences or []) or "이공계" in q else "우리 학교 장학금"})
        relation="resume"
    if returning and target in previous and target not in PATTERNS:
        return detailed_turn(req,state,target,intent,True)
    if returning and target in previous:
        state = switch(state, target, True)
        relation = "resume"
        if state.explore == "school" and state.schoolIds:
            req = req.model_copy(update={"message":"그중 " + (re.sub("장학금|이공계", "", req.message) if not req.resumeTopicId else "다시 설명")})
        elif state.officialFocus and state.query == "장학금":
            cards = flow.public_scholarships(state)
            return flow.official_answer(state, req.message, "장학금", cards, flow.requested_sections(req.message), state.officialFocus), relation, None
        elif not flow.requested_sections(req.message) or req.resumeTopicId:
            return flow.advance(state), relation, None
    elif target and active and target != active:
        state = switch(state, target)
        relation = "switch"
    elif not active:
        state.activeTopicId = target or ("장학금" if state.explore == "school" else None)
    if target=="장학금" and "국가장학금" in q and "국가근로" in q and re.search("비교|차이|둘다",q):
        state.explore = "public"
        state.offer = None
        state.schoolFocus = state.schoolIds = None
    if req.action == "message" and not returning and not re.search("말고|대신|제외",q):
        if len(labels)>1 and (re.search("이랑|하고|도같이|둘다|함께|각각|그리고|비교|도부담|도많이|과|랑|동시에", q) or intent and intent.relation=="compound"):
            second = labels[1]
        elif intent and intent.relation=="compound" and intent.secondaryTopic in PATTERNS and intent.secondaryTopic != target:
            second = intent.secondaryTopic
        if second:
            relation = "compound"
            # Only the primary subject may change state. Do not reuse profile edits or
            # consent inferred from a sentence containing multiple independent requests.
            primary = req.message[:re.search(PATTERNS[second], req.message, re.I).start()] if re.search(PATTERNS[second], req.message, re.I) else target
            req = req.model_copy(update={"message":(primary or target or req.message).strip()})
            intent = TurnIntent(action="discover", query=target)
    if state.explore == "school" and state.preferences and re.search("빼|말고|상관없|있어도|아니어도|해제|제외|괜찮",q) and not re.search("정부|관심|지역",q):
        keep = [v for v in state.preferences if not (v=="소득 무관" and "소득" in q or v in q)]
        if "위주" in q:
            keep = [k for k in keep if k=="소득 무관"]
        add = [k for k,p in TAGS.items() if re.search(p,q) and k not in state.preferences]
        state.preferences = list(dict.fromkeys(keep+add))[:12]
        state.offer = None
        req = req.model_copy(update={"message":" ".join(state.preferences) or "우리 학교 장학금"})
        relation = "refine"
    elif relation == "continue" and intent and intent.relation == "refine":
        relation = "refine"
    if (state.explore=="school" and active=="장학금" and not state.offer and target==active
            and state.schoolIds and re.search("정부|지역도", q)
            and re.search("찾|보여|검색|알려",q) and not re.search("말고|빼|안해|하지마|싫|제외|지마|않",q)):
        req = req.model_copy(update={"message":"정부·지역도 찾아줘"})
    if not returning:
        constraints.update(state, text, intent)
    token = prepared.set(intent)
    try:
        turn = flow.chat(req.model_copy(update={"state":state}))
    finally:
        prepared.reset(token)
    return turn, relation, second


def finish(turn, relation, second):
    state = ChatState.model_validate(turn["state"])
    if state.activeTopicId is None:
        state.activeTopicId = next(iter(named(state.query)), None)
    if second:
        other = switch(state, second, True)
        if not other.query:
            other.query, other.queryConfirmed = second, True
        if second in search.ALIASES:
            other.explore = state.explore
            other.subject = second
            other.query = second
            extra, _, _ = detailed_turn(flow.ChatRequest(state=other,message=second),other,second,None,False)
        elif other.explore == "school":
            extra = flow.campus_turn(other, other.query, "message")
        else:
            extra = flow.advance(other)
        if extra:
            snapshot = remember(ChatState.model_validate(extra["state"]))
            state.topics = snapshot.topics
            rows = extra.get("scholarships") or extra.get("official") or (extra.get("recommendation") or {}).get("results", [])
            turn["secondary"] = rows[:3]
            turn["secondaryTopic"] = second
    turn["topicRelation"] = relation
    turn["state"] = remember(state).model_dump(exclude_none=True)
    if turn.get("proposal") and turn["proposal"].get("profile"):
        proposal = ChatState.model_validate(turn["proposal"])
        proposal.topics = state.topics
        proposal.activeTopicId = state.activeTopicId
        turn["proposal"] = remember(proposal).model_dump(exclude_none=True)
