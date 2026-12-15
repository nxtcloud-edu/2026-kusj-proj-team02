"""One publishing boundary for every online chat action."""
import json
import re
import time
import logging
import uuid

from . import conversation as flow, topics, discovery, ai_explanation, followup, details

PRIVATE = re.compile(r"[\w.+-]+@[\w.-]+|0\d{1,2}[- .]?\d{3,4}[- .]?\d{4}|(?:19|20)\d\d[./-]?\d\d[./-]?\d\d생?")
UNSAFE = re.compile(r"https?[:/]|www\.|\w+\.(?:kr|com|org|net)\b|@|0\d{1,2}[- ]?\d{3,4}[- ]?\d{4}|"
                    r"(?:자격|수급|선발|합격|지급|지원 대상)(?:이|은|으로)?\s*(?:확정|보장|됩니다|입니다|이에요)|"
                    r"(?:등록|저장|추가|신청|접수)(?:을|를)?\s*(?:완료|했어요|했습니다|됐어요)|무조건|100\s*%", re.I)
FIELDS = "variants contact name category summary benefit target criteria method forms notice period periodState status eligibility check reasons deadline estimate documents manualChecks guide verified matchNote".split()


def clean(text):
    return PRIVATE.sub("[비공개]", text)


def evidence(turn):
    records, sources, seen = {}, [], set()
    state = turn["state"]
    focus = [state.get(k) for k in ("schoolFocus", "officialFocus", "focusedBenefitId")]
    rows = [row for key in ("references", "secondary", "scholarships", "official") for row in turn.get(key) or []]
    if not turn.get("references"):
        rows += (turn.get("recommendation") or {}).get("results", [])
    if any("departmentMatch" in r for r in rows) and not state.get("schoolFocus"):
        rows = sorted(rows,key=lambda r:r.get("departmentMatch") is False)
    if turn.get("evidence"):
        rows = sorted(rows, key=lambda r:r.get("id") not in focus)[:6] + turn["evidence"]
    for row in sorted(rows, key=lambda r: not r.get("id") or r["id"] not in focus):
        history = row.get("history") or []
        url = row.get("officialUrl") or row.get("url") or (history and history[0]["url"])
        if not url or not url.startswith(("https://", "http://")) or url in seen:
            continue
        seen.add(url)
        key = f"s{len(records)+1}"
        facts = {k: row[k] for k in FIELDS if row.get(k) is not None}
        if row in (turn.get("secondary") or []):
            facts["topic"] = turn["secondaryTopic"]
        if row.get("departmentMatch") is not None:
            facts["scope"] = "학과 관련 후보" if row["departmentMatch"] else "교내 공통 후보"
        if row.get("criteriaEvidence"):
            facts["extracts"] = {field:" … ".join(clean(v["quote"])[:200] for v in (entry.get("passages") or [entry])[:3]) for field,entry in row["criteriaEvidence"].items()
                                 if field in ("target","major","period","year","track","benefit","documents","method","selection","quota","exceptions","conditions","contact")}
        if history:
            facts["attachments"] = [file["name"] for file in row.get("files", [])[:8]]
            facts["additional"] = [item["date"] for item in row.get("additional", [])[:4]]
            facts["posted"] = [item["date"] for item in history[:8]]
        records[key] = dict(id=key, focused=bool(row.get("id") and row["id"] in focus), **facts)
        sources.append(dict(id=key, name=row["name"], url=url))
        if len(records) == 8:
            break
    return records, sources


def numbers(text):
    return {n.lstrip("0") or "0" for n in re.findall(r"\d+(?:\.\d+)?", text.replace(",", ""))}


def claims_open(text):
    # Exclude only the negated clause. A later positive statement still needs evidence.
    clause = re.sub(
        r"접수\s*중(?:인|이)\s*(?:교내\s*|학교\s*)?(?:모집\s*)?(?:공고|사업|장학금|회차|유형|상태|것|기간|일정|항목|모집)?"
        r"\s*(?:은|는|이|가|으로)?\s*(?:없|아니|보이지 않|확인되지 않|확인하기 어렵|아닌)", "", text)
    return bool(re.search(r"접수\s*중(?:이에|입니다|이니|이므로|인|이고|이며|으로)|(?:지금|현재|바로)\s*신청(?:이?\s*가능|하?실?\s*수\s*있|할\s*수\s*있)", clause))


def validate(response, records, question, clarification="", *, year_level=None, profile=None, graduation=None):
    if not isinstance(response, dict) or set(response) - {"paragraphs", "suggestions"}:
        raise ValueError
    paragraphs = response.get("paragraphs")
    if not isinstance(paragraphs, list) or not 1 <= len(paragraphs) <= 5:
        raise ValueError
    used = set()
    for part in paragraphs:
        if not isinstance(part, dict) or set(part) != {"text", "sourceIds"}:
            raise ValueError
        text, ids = part["text"], part["sourceIds"]
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 600 or UNSAFE.search(text):
            raise ValueError
        if not isinstance(ids, list) or len(ids) > 8 or any(not isinstance(i, str) or i not in records for i in ids):
            raise ValueError
        if not ids and re.search(r"장학금은.{0,40}(?:지급|지원해)|신청할 수 있어|접수가 끝|접수 중이에|마감됐|지급해|대상이세요", text):
            raise ValueError
        used.update(ids)
        cited = [records[i] for i in ids]
        # A paragraph containing an actionable fact must bind it to one record.
        if re.search(r"\d|접수|모집|마감|지원 대상|(?<!기술)자격(?!증|시험)|제출|서류|장학금액|지급|신청 가능|준비물|신청 방법", text) and ids:
            if len(set(ids)) != 1:
                raise ValueError
            named = {k for k,r in records.items() if r.get("name") and r["name"] in text}
            if named and (ids[0] not in named or any(records[k]["name"] not in records[ids[0]]["name"] for k in named)):
                raise ValueError
        supported=[]
        for row in cited:
            facts={k:v for k,v in row.items() if k not in ("id","proof")}
            facts["quotes"]=[hit["quote"] for hits in row.get("proof",{}).values() for hit in hits
                             if hit["method"] not in ("preview","ocr")]
            supported.append(facts)
        basis=json.dumps(supported,ensure_ascii=False,default=str)
        if re.search(r"(?:신청|지원)(?:이)? 가능(?:합니다|해요)|자격을 충족(?:해요|합니다)|지원 대상이에요", text) and (not cited or not all(
                r.get("status") == "eligible" and r.get("periodState") == "open" for r in cited)):
            raise ValueError("unsupported_eligibility")
        if cited:
            for track in re.findall(r"((?:심화|이중|융합)전공)(?:을 이수하는| 이수| 과정| 학생|자|인|만|으로|의| )*\s*(?:대상|전용|한정|자격|한해)",text):
                if track not in basis.replace(" ","") or re.search(track+r".{0,18}(?:제외|불가|안됩니다)",basis):
                    raise ValueError
        if question and question.get("field") in ("majorId","yearLevel","majorTrack","additionalMajor"):
            if re.search("내 조건 수정|입력 버튼|프로필 편집|조회했|검색했",text):
                raise ValueError
        literal_basis = basis + (question or {}).get("prompt", "") + clarification
        # A repeated profile value is not an award amount or an eligibility rule.
        checked_text = text
        personal = dict(profile or {}, yearLevel=year_level)
        for field, unit in (("yearLevel","학년"), ("incomeBracket","구간"), ("age","세"), ("gradeScore","점")):
            value = personal.get(field)
            if type(value) is not int:
                continue
            # Remove only an acknowledged personal value. A threshold or a rule still needs a source.
            pattern = rf"(?<![\d.,~\-]){value}\s*{unit}"
            if re.search(pattern + r"\s*(?:까지|부터|이상|이하|미만|초과|한정|만|~|-|인?\s*(?:학생|대학생|자|분|경우|사람)?.{0,10}(?:대상|제한|충족|자격|가능|제외|지원받|선발|받을 수))", text):
                continue
            checked_text = re.sub(pattern + r"(?=\s|인|의|으로|이|에|을|를|학생|[,·])", "", checked_text)
        if graduation:
            year,month = graduation.split("-")
            checked_text = re.sub(rf"{year}년\s*0?{int(month)}월(?=\s*졸업)", "", checked_text)
        for amount, unit in re.findall(r"(?<![\d.])(\d+(?:\.\d+)?)\s*(구간|세(?!대)|점|학년)",checked_text):
            if not re.search(rf"(?<![\d.]){re.escape(amount)}\s*{unit}",literal_basis):
                raise ValueError("unsupported_number")
        if numbers(checked_text) - numbers(literal_basis):
            raise ValueError("unsupported_number")
        for document in re.findall(r"학업계획서|자기소개서|재학증명서|성적증명서|주민등록등본|가족관계증명서|통장사본|추천서|증빙서류", text.replace(" ", "")):
            if document not in basis.replace(" ", ""):
                raise ValueError
        if re.search(r"소득.{0,12}(?:무관하게|제약 없이|제한 없이|상관없이|관계없이|보지 않고).{0,35}(?:지급|지원|대상|선발|받을|신청|장학금이 있어)", text):
            if not re.search(r"소득.{0,10}(?:무관|제약 없이|제한 없이|상관없이|관계없이)", basis):
                raise ValueError
        # Expand only an explicit same-month end day within the cited record.
        for y,m,d,end in re.findall(r"(20\d\d)년\s*(\d{1,2})월\s*(\d{1,2})일\s*(?:\([월화수목금토일]\))?\s*[~∼～-]\s*(\d{1,2})일",basis):
            if int(d)<=int(end):
                from datetime import date
                basis += " "+date(int(y),int(m),int(end)).isoformat()
        for year, month, day in re.findall(r"(20\d{2})(?:년\s*|-)(\d{1,2})(?:월\s*|-)(\d{1,2})", text):
            if f"{year}-{month.zfill(2)}-{day.zfill(2)}" not in basis and f"{year}년 {int(month)}월 {int(day)}일" not in basis:
                raise ValueError
        for amount in re.findall(r"\d[\d,.]*\s*(?:만|천|억)?\s*원", text):
            if re.sub("[ ,]", "", amount) not in re.sub("[ ,]", "", basis):
                raise ValueError
        if claims_open(text) and not any(
                r.get("status") == "접수 중" or r.get("periodState") == "open" for r in cited):
            raise ValueError
    if records and not question and not used:
        raise ValueError("missing_source")
    return paragraphs, used


def answer_turn(request, progress=lambda stage: None):
    # Stage durations only. Never log questions, search strings, IDs or model content.
    request_id = uuid.uuid4().hex[:10]
    started = time.monotonic()
    marks = {}
    def report(stage):
        marks[stage] = int((time.monotonic()-started)*1000)
        progress(stage)
    if ai_explanation.remaining_backoff():
        return flow.output(request.state,"fallback","",failure="rate_limit",retryAfter=ai_explanation.remaining_backoff())
    try:
        result = _answer_turn(request,report)
    except ai_explanation.ProviderUnavailable:
        result = flow.output(request.state,"fallback","",failure="unavailable")
    if result.get("kind")=="fallback" and ai_explanation.remaining_backoff():
        result.update(failure="rate_limit",retryAfter=ai_explanation.remaining_backoff())
    logging.getLogger("uvicorn.error").info(
        "chat=%s phase_ms=%s counts=%s result=%s web=%s",
        request_id, marks, {k:v for k,v in (result.get("searchSummary") or {}).items() if k in ("school","official","benefits","web") and type(v) is int}, result.get("failure","published"),
        result.get("searchStatus","not_requested"))
    return result


def _answer_turn(request, progress):
    started = time.monotonic()
    deep=request.action=="research_more"
    if deep:
        request=request.model_copy(update={"message":"원문에서 추가 확인할 항목 " + " · ".join(
            followup.LABELS[k] for k in request.state.unresolved)})
    progress("intent")
    history = [dict(user=clean(p.user)[:500], assistant=clean(p.assistant)[:750]) for p in request.history]
    safe_state = request.state.model_copy(update={"query": clean(request.state.query)})
    token = flow.composing.set(history)
    plan_token = topics.plan.set(None)
    try:
        if deep:
            from ..repositories.mysql import indexed_owners
            from .programs import collect, PUBLIC_NAMES
            safe_state.detailNeeds=list(safe_state.unresolved)
            refs,official=[],[]
            if safe_state.programName in (*PUBLIC_NAMES,*followup.TOPICS):
                refs,official=collect(safe_state.programName,safe_state,topics.imported_references)
            urls={r["url"] for r in refs}
            refs.extend(r for r in indexed_owners(safe_state.researchOwners) if r["url"] not in urls)
            turn=flow.output(safe_state,"results","",evidence=refs,official=official,_deep=True)
            relation,second="refine",None
        else:
            turn, relation, second = topics.resolve(request.model_copy(update={"message": clean(request.message), "state": safe_state}))
        if turn["kind"] != "fallback":
            if request.action=="message" and not request.resumeTopicId and not turn["state"].get("detailNeeds"):
                turn["state"]["detailNeeds"] = followup.needs(request.message,topics.plan.get())
            topics.finish(turn, relation, second)
    finally:
        intent = topics.plan.get()
        topics.plan.reset(plan_token)
        flow.composing.reset(token)
    failure = turn.get("failure") or "provider"

    def failed():
        return flow.output(request.state, "fallback", "", failure=failure)

    if turn["kind"] == "fallback":
        return failed()
    progress("sources")
    discovery.enrich(turn, request.message or request.state.query, min(5,11 - (time.monotonic() - started)), intent)
    turn.pop("_deep",None)
    question = turn.get("question")
    examples = question.pop("_examples", None) if question else None
    if examples:
        examples["catalog"] = examples["catalog"][:8]
        examples["officialSources"] = examples["officialSources"][:2]
    progress("evidence")
    records, sources = evidence(turn)
    if records and details.fields(turn["state"]):
        progress("documents")
    details.attach(turn,records,sources,deep)
    proof_links={}
    for row in records.values():
        for hits in row.get("proof",{}).values():
            for hit in hits:
                proof_links[id(hit)]=hit.pop("url")
        if row.get("proof"):
            row["summary"]=(row.get("summary") or "")[:420]
            row["extracts"]={k:v[:225] for k,v in row.get("extracts",{}).items()
                             if any(k in details.COLUMNS[key] for key in details.fields(turn["state"]))}
    verified_choices = question.pop("suggestedReplies", []) if question else []
    state = turn["state"]
    context = dict(request=clean(request.message or request.state.query or request.action),
                   action=request.action, history=history, relation=relation, topic=state.get("activeTopicId"), secondaryTopic=second, records=list(records.values()),
                   availability=state.get("availability"), constraints=turn.get("searchConstraints",[]),
                   offer=state.get("offer"), question=question, examples=examples,
                   decision=dict(kind=turn["kind"], intent=state.get("lastIntent"),
                                 preferences=state.get("preferences"), retry=state.get("retryField"),
                                 watchRequested=bool(turn.get("watchIds")), choices=turn.get("actions"),
                                 profile=state.get("profile"), year=state.get("education", {}).get("yearLevel")))
    context.update(searchStatus=turn["searchStatus"], subject=turn.get("subject"), destination=state.get("destination"),
                   goals=intent.goals if intent else [], requestedInformation=intent.requestedInformation if intent else [],
                   evidenceStatus=turn.get("evidenceStatus"))
    if state.get("explore")=="school":
        if state.get("academicField") or "departmentBoard" in turn["searchSummary"]:
            context["decision"]["originalGoal"] = clean(state["query"])
        edu = state.get("education",{})
        context["decision"]["education"] = {k:edu[k] for k in ("majorName","majorTrack","additionalMajor","yearLevel","extraSemester") if k in edu}
        if turn["searchSummary"].get("needsMajor"):
            context["decision"]["needsMajor"] = True
        if any("departmentMatch" in r for r in turn.get("scholarships") or []):
            if state.get("academicField") is None and request.state.academicField:
                # The last short answer is a profile update, never a new search or a program requirement.
                context["request"] = clean(state["query"])
                context["history"] = []
                context["decision"]["education"].pop("majorTrack",None)
            context["decision"]["departmentSearch"] = {
                "covered":turn["searchSummary"].get("departmentBoard",False),
                "direct":sum(bool(c.get("departmentMatch")) for c in turn["scholarships"]),
                "alternatives":sum(c.get("departmentMatch") is False for c in turn["scholarships"])}
        if not question and "majorTrack" not in state.get("academicSkipped",[]) and any(r.get("needsTrack") for r in turn.get("scholarships") or []):
            context["decision"]["clarification"] = "관련 공고의 전공 이수 유형을 확인하세요."
            turn["suggestedActions"] = turn["actions"] = ["심화전공","이중전공","융합전공","미정"]
    income_search = (state.get("profile",{}).get("incomeBracket") is not None
                     and state.get("lastIntent")=="discover" and bool(turn.get("scholarships"))
                     and relation=="refine")
    if income_search:
        context["decision"]["recommendByIncome"] = True
    if state.get("comparisonIds") and turn.get("references"):
        context["decision"]["compareOnly"] = [r["name"] for r in turn["references"]]
    if state.get("programName"):
        context["decision"]["programName"] = state["programName"]
        if relation=="switch":
            context["history"] = history = []
            context["goals"] = []
    if relation=="clarify":
        context["decision"]["clarification"] = "입력의 의미가 불분명합니다. 프로필을 변경하지 말고 무엇을 원하는지 선택지와 함께 한 번만 되물으세요."
    if relation == "aside":
        context["decision"]["intent"] = "용어 설명 또는 서비스 범위 안내"
    if question and turn.get("blocks"):
        context["decision"]["clarification"] = clean(turn["message"])
    if "소득 무관" in (state.get("preferences") or []) and re.search("소득|분위", context["request"]):
        context["decision"]["incomeExemption"] = "미확인"
    if relation!="clarify" and state.get("explore") == "school" and not records and not context["decision"].get("departmentSearch"):
        context["decision"]["clarification"] = clean(turn["message"])
    # Keep untrusted long public notices and history inside the model input budget.
    for key in ("examples", "history", "records"):
        if len(json.dumps(context, ensure_ascii=False, default=str)) <= 27500:
            break
        if key == "examples":
            context[key] = examples = None
        elif key == "history":
            context[key] = history[-2:]
        else:
            while len(context[key]) > 1 and len(json.dumps(context,ensure_ascii=False,default=str)) > 25500:
                context[key].pop()
            records = {row["id"]:row for row in context[key]}
    context["decision"].update(followup.research(turn,list(records.values())))
    details.build(turn,records,sources,deep,proof_links)
    if deep:
        context["decision"]["deeperSearch"]=True
        context["decision"]["newFindings"]=[dict(value=item["value"][:155],id=item["sourceIds"][0],
            status=item["status"]) for block in turn.get("components",[]) for item in block.get("items",[])[:1]][:3]
        context["decision"]["intent"]="추가 근거 확인"
        context["decision"]["clarification"]="신규 근거의 실제 세부 내용과 한계를 제시하고 이전 답변은 생략하세요."
    for row in context["records"]:
        row.pop("criteriaEvidence",None)
    if deep and context["decision"]["newFindings"]:
        context["history"]=[{"user":p["user"]} for p in history[-2:]]
        context["decision"]["priorSummary"]=history[-1]["assistant"][:100] if history else ""
        for record in context["records"]:
            if record.get("proof"):
                record["summary"]=(record.get("summary") or "")[:120]
                record.pop("extracts",None)
    context["records"] = details.writing_records(turn, records, deep)
    records = {row["id"]: row for row in context["records"]}
    if history and relation not in ("switch","clarify") and re.search("니가 찾|네가 찾|다시 찾|직접 찾|다시 검색|검색안|검색 안",request.message):
        context["decision"]["recheck"] = True
    # Retry only writing, never replay a state change, search or interest action.
    for attempt in range(2):
        progress("rewrite" if attempt else "compose")
        remaining = 18 - (time.monotonic() - started)
        if remaining < (3 if attempt else 1):
            return failed()
        try:
            response = flow.invoke_explainer({"task": "compose_answer", "context": context},
                                             read_timeout=min(15, remaining))
        except ai_explanation.ProviderUnavailable:
            raise
        except Exception:
            failure = "provider"
            return failed()
        try:
            progress("verify")
            paragraphs, used = validate(response, records, question, context["decision"].get("clarification", ""),
                                        year_level=context["decision"].get("year"), graduation=state.get("graduationYearMonth"), profile=state.get("profile"))
            message = "\n\n".join(p["text"] for p in paragraphs)
            if income_search and not any(r["name"].split(" · ")[0] in message for r in turn["scholarships"]):
                raise ValueError("missing_candidate")
            if deep and history:
                previous=history[-1]["assistant"].splitlines()
                fresh=[p for p in paragraphs if not any(followup.repeats(old,p["text"]) for old in previous)]
                if fresh and any(p["sourceIds"] for p in fresh):
                    paragraphs=fresh
                    used={i for p in fresh for i in p["sourceIds"]}
                    message="\n\n".join(p["text"] for p in fresh)
            followup.check_answer(message,context["decision"])
            if history and followup.repeats(clean(message),history[-1]["assistant"]) and history[-1]["user"] != clean(request.message):
                raise ValueError("repeated_answer")
            if state.get("programName") and records and not deep:
                if state.get("lastIntent")=="eligibility" and any(r.get("variants") for r in turn.get("evidence",[])):
                    if not re.search("지난|과거|이전|예시|당시|해당 학기|기부처별|기부처에 따라",message):
                        raise ValueError("missing_conditions")
                if not used:
                    raise ValueError("missing_source")
                if state.get("lastIntent") == "eligibility" and not re.search("대상|자격|조건|요건|기준|학적|재학|성적|구간|지원자|신청자",message):
                    raise ValueError("missing_conditions")
            if context["decision"].get("recheck") and not question:
                previous = history[-1]["assistant"].splitlines()
                fresh = [p for p in paragraphs if not any(followup.repeats(old,p["text"]) for old in previous)]
                if not fresh:
                    raise ValueError("repeated_answer")
                if any(p["sourceIds"] for p in fresh) and all(
                        p in fresh or re.search("지난|이전|과거|사업입니다|사업이에요",p["text"])
                        for p in paragraphs):
                    paragraphs = fresh
                    used = {i for p in fresh for i in p["sourceIds"]}
                    message = "\n\n".join(p["text"] for p in fresh)
            if len(message) > 2400:
                raise ValueError
            break
        except ValueError as exc:
            code = str(exc) if str(exc) in {"missing_source","unsupported_eligibility","missing_candidate","unsupported_number","repeated_answer","missing_conditions","term_conflict","outside_region","missing_detail","search_status","unsupported_scope"} else "unsupported_claim"
            logging.getLogger(__name__).warning("chat validation=%s attempt=%d",code,attempt+1)
            failure = "invalid_response"
            if attempt:
                return failed()
            # Do not feed rejected model text or an old assistant claim back as evidence.
            context = {**context, "rewrite": True, "rewriteReason": code, "examples": None,
                       "history": [{"user": pair["user"]} for pair in context["history"][-2:]]}
            examples = None
    if question:
        question["suggestedReplies"] = flow.validate_suggestions(question, examples, response) if examples else verified_choices
        question["prompt"] = paragraphs[-1]["text"]
    turn.pop("assistantMessage", None)
    turn.pop("blocks", None)
    for component in turn.get("components",[]):
        for item in component.get("items",[]):
            used.update(item["sourceIds"])
    return dict(turn, generated=True, paragraphs=paragraphs, message=message,
                sources=[s for s in sources if s["id"] in used])
