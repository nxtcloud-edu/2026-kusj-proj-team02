"""Reviewed campus notices, recurring rounds and guest-only preparation timelines."""
from datetime import datetime, date, timedelta, timezone
import re
from html import unescape
from statistics import median
from ..repositories.scholarships import load
from ..domain.conversation import TurnIntent

KST = timezone(timedelta(hours=9))
GENERAL = "정부|지자체|지역혜택|서울|교통비|통학비|응시료|월세|기후동행|케이패스|k패스|전자기기|노트북|아이패드|행복주택|건강검진|취업|면접|주거|오피스|일경험|중개보수|자격증"
TAGS = {
    "전액": "전액|등록금전부", "소득 무관": "소득.*(무관|안보|상관없|제약없|제한없|신경안|관계없|따지지|안따)|분위.*(무관|안보)",
    "성적": "성적|학점우수", "학과": "학과장학|학과전용|학과지원|학과만|학과·사업단", "사업단": "사업단",
    "근로": "근로", "생활비": "생활비", "교내": "교내|학교만", "교외": "교외",
}


def compact(text):
    return re.sub(r"\s+", "", text.lower())


def current_only(text):
    return bool(re.search(r"지금|현재|접수중|모집중|모집예정|접수예정|신청가능|최신|너무오래|지난거말고", compact(text)))


def wants_history(text):
    if current_only(text) or re.search("말고|빼고|제외|오래", compact(text)):
        return False
    return bool(re.search(
        r"(?:과거|지난|예전|이전|역대|작년)(?:의|에|년도)?(?:공고|모집|사례|이력|공지|회차)", compact(text))) or any(int(y) < datetime.now(KST).year for y in re.findall(r"(20\d{2})년", text))


def forecast(history, today):
    """Compare the same round across completed years using a common calendar."""
    if len(history) < 2:
        return None
    latest = history[0]["posted"]
    year = latest.year + 1
    if year < today.year:
        return None
    def comparable(d):
        return date(year, d.month, 28 if d.month == 2 and d.day == 29 else d.day)
    by_year = {r["posted"].year: comparable(r["posted"]) for r in history if r["posted"].year >= year - 3}
    sample = list(by_year.values())
    if len(sample) < 2 or max(sample) < today or (max(sample) - min(sample)).days > 60:
        return None
    center = date.fromordinal(int(median(d.toordinal() for d in sample)))
    confidence = "높음" if len(sample) == 3 and (max(sample) - min(sample)).days <= 30 else "보통"
    return {"confidence": confidence, "year": year, "start": min(sample).isoformat(), "end": max(sample).isoformat(),
            "center": center.isoformat(), "count": len(sample),
            "label": f"{year}년 {center.month}월 " + ("초" if center.day <= 10 else "중순" if center.day <= 20 else "말")}


def reference(row):
    return {"title": row["title"], "url": row["url"], "date": row["posted"].isoformat()}


def make_card(p, notices, now):
    history = [notices[i] for i in p["ids"] if i in notices]
    if not history:
        return None
    anchor = history[0]
    if p.get("pattern"):
        for row in notices.values():
            if row["posted"] <= anchor["posted"]:
                break
            if row["id"].split("-")[0] != anchor["id"].split("-")[0]:
                continue
            title = compact(row["title"])
            if re.search(p["pattern"], title) and not re.search("결과|지급|추가모집|오리엔테이션|2차.*국가근로", title):
                history.insert(0, row)
                break
    row = history[0]
    verified = row["id"] == p["ids"][0] and not row["prior_hash"] and row["checked"] is not None
    estimate = forecast(history, now.date()) if verified and p.get("forecast", True) else None
    status = "확인 필요"
    events = []
    if verified and p.get("end"):
        start = datetime.fromisoformat(p["start"]) if p.get("start") else None
        end = datetime.fromisoformat(p["end"])
        status = "마감" if now >= end else "확인 필요" if not start else "접수 예정" if now < start else "접수 중"
        if status != "마감":
            estimate = None
        for key, label in [("end", "신청 마감"), ("documentsDue", "서류 제출·가구원 동의 마감")]:
            if start and p.get(key) and datetime.fromisoformat(p[key]) > now:
                events.append({"title": p["name"] + " · " + label, "at": p[key], "url": row["url"], "estimated": False})
    elif estimate:
        status = "모집 예상" if estimate["count"] == 3 else "과거 이력"
    additional = [reference(notices[i]) for i in p.get("additional", []) if i in notices]
    return dict(deadline=p.get("end") if verified else None, additional=additional,
                eligibility="추가 확인 필요", id=p["id"], name=p["name"], category=p["category"], tags=p["tags"], status=status,
                summary=p["summary"] if verified else "최신 공고의 세부 조건을 확인하세요.",
                check=p["check"] if verified else "공고 검토 전이에요. 지원 가능 여부는 원문에서 확인하세요.",
                verified=verified, history=[reference(r) for r in history], estimate=estimate, events=events,
                files=row["attachments"] if row["checked"] else [], changed=str(row["changed"] or row["posted"]),
                contact=p.get("contact") if verified else None, apply=p.get("apply") if status == "접수 중" else None,
                income=p.get("income"), major=p.get("major"), reasons=[])


def catalog():
    programs, notices = load()
    now = datetime.now(KST).replace(tzinfo=None)
    cards = {p["id"]: card for p in programs if (card := make_card(p, notices, now))}
    for p in programs:
        card, parent = cards.get(p["id"]), cards.get(p.get("requires"))
        if card and parent and card["estimate"]:
            card["changed"] += "/" + parent["changed"]
            if not parent["events"]:
                continue
            card["events"] = parent["events"] + card["events"]
            card["related"] = {"name": parent["name"], "url": parent["history"][0]["url"]}
    return cards, notices


def raw_card(row):
    from .search import DEPARTMENT_BOARDS, application_window
    board = row["id"].split("-")[0]
    department = board in DEPARTMENT_BOARDS
    category = "학과" if department else "사업단" if board=="semi" else "학교 공지"
    status = application_window(row,datetime.now(KST).date()) if department else None
    return dict(eligibility="추가 확인 필요", id=row["id"], name=" ".join(unescape(row["title"]).split()), category=category, tags=[t for t in ("전액", "성적", "근로", "생활비", "사업단", "학과") if t in row["title"]], status=status or "확인 필요", summary="학교 게시판 검색 결과",
                check="최신 모집 여부와 조건을 원문에서 확인하세요.", history=[reference(row)],
                events=[], files=row["attachments"] if row["checked"] else [], changed=str(row["changed"] or row["posted"]), reasons=[])


def updates(ids, tags):
    cards, notices = catalog()
    found = [cards[i] if i in cards else raw_card(notices[i]) for i in ids if i in cards or i in notices]
    if any(i.startswith(("series-","mirae-exchange")) for i in ids):
        from .search import series
        found.extend(c for c in series(notices.values(),datetime.now(KST).date()) if c["id"] in ids)
    for c in cards.values():
        if c["id"] not in ids and any(t in c["tags"] or t == c["category"] for t in tags):
            found.append(c)
    if tags:
        covered = {h["url"] for card in cards.values() for h in card["history"]}
        cutoff = datetime.now(KST).date() - timedelta(days=90)
        for row in notices.values():
            if row["posted"] < cutoff:
                break
            if row["id"] in ids or row["url"] in covered or re.search("결과|지급|발표", row["title"]):
                continue
            card = raw_card(row)
            if set(tags).intersection([card["category"], *card["tags"]]):
                found.append(card)
    return found


def personal_query(text):
    return bool(re.search("내학과|학과와|학과에맞|학과맞춤|심화전공|이중전공|융합전공|내학년|학년에맞|내전공|학과별|우리학과",compact(text)))


def campus_only(text):
    q = compact(text)
    return bool(re.search("우리학교장학|교내장학|학교장학금|학교에서주는장학",q)
                and not re.search("교외|국가|사업단|포함|근로|청년창업농|이공계|학교게시판",q))


def recommend(text, state, focus=False, data=None):
    cards, notices = data or catalog()
    from .search import subject_for, terms_for, school_results
    subject = None if personal_query(text) else subject_for(text)
    if subject:
        return school_results(subject,terms_for(subject),state,(cards,notices),text)
    q = compact(text)
    tags = [t for t, pattern in TAGS.items() if re.search(pattern, q)]
    names = [c for c in cards.values() if any(k in q for k in c["tags"] if k in (
        "미래로", "면학", "청년창업농", "국가장학금", "국가근로", "성적우수", "마이크로디그리", "프로그램장학금", "인문100년", "반도체", "특별장학금"))]
    if personal_query(text):
        names = []
    if "이공계" in q or "국가우수" in q:
        names = [c for c in cards.values() if c["id"].startswith("stem-")]
        if re.search("한학기|일시지원|2년|재학중우수", q):
            target = "stem-one" if re.search("한학기|일시지원", q) else "stem-two"
            names = [c for c in names if c["id"] == target]
        if not names:
            return []
    if focus:
        # Preserve order and recompute the original match reasons for follow-ups.
        previous = {c["id"]: c for c in recommend(state.query, state, data=(cards, notices))}
        return [previous[i] for i in state.schoolIds if i in previous]
    results = []
    from ..domain.eligibility import compare
    from .recommendations import load_catalog
    linked = {"work":"national-work-study","national":"national-scholarship-1"}
    bracket = state.profile.incomeBracket
    rules = {}
    if type(bracket) is int and linked.keys() & cards.keys():
        rules = {b["id"]: r for b in load_catalog() for r in b["rules"] if r["field"]=="incomeBracket"}
    from .followup import conflict
    for card in names or cards.values():
        if (not names and card["id"] in linked and
                conflict(state,(card.get("deadline") or "")[:4]+"년 "+card["name"])):
            continue
        if type(bracket) is int:
            rule = rules.get(linked.get(card["id"]))
            if rule and compare(bracket,rule) is False:
                if not names:
                    continue
                card["eligibility"] = "조건 불충족"
                card["reasons"].append("등록된 기준과 불일치 · "+rule["label"])
            elif rule:
                card["reasons"].append("지원구간 기준 충족 · "+rule["label"])
            elif card["id"]=="mirae" and bracket>4:
                card["matchNote"]="지난 회차 전액 지원 구간 밖 · 다음 회차 기준 미확인"
            else:
                card["reasons"].append("소득 제한 여부는 공고에서 추가 확인이 필요해요.")
        if campus_only(text) and not names:
            if card["category"] != "교내" and not (card.get("major") and
                    card["major"] in (state.education.majorName,state.education.additionalMajor)):
                continue
        keys = [*card["tags"], card["category"]]
        if not names and "교내" in tags and card["category"] not in ("교내", "학과", "사업단"):
            continue
        if not names and "소득 무관" in tags and card.get("income"):
            continue
        hits = [t for t in tags if t in keys]
        if not names and set(tags) - {"소득 무관", "교내"} and not set(hits) - {"교내"}:
            continue
        if "소득 무관" in tags:
            card["reasons"].append("소득 기준이 있어요." if card.get("income") else "소득 제한이 없는지는 원문 추가 확인이 필요해요.")
        if hits:
            card["reasons"].append("관심 분야와 일치해요 · " + " · ".join(hits))
        if card["major"] and state.education.majorName:
            if card["major"] not in (state.education.majorName,state.education.additionalMajor):
                continue
            card["reasons"].append("선택한 학과의 공고예요.")
        if card["id"] == "farm" and card["verified"]:
            level = state.education.yearLevel
            if type(level) is int:
                card["reasons"].append(f"{level}학년 · " + ("일반대학 학년 기준에 맞아요." if level >= 3 else "선발 학기 진학 예정 또는 예외 확인이 필요해요."))
            if type(state.profile.gradeScore) is int:
                card["reasons"].append(f"백분위 {state.profile.gradeScore}점 · " +
                                       ("70점 이상이에요." if state.profile.gradeScore >= 70 else "70점에 미달해요."))
        if card["id"] == "farm" and card["verified"]:
            if state.profile.citizenship == "other" or (type(state.profile.gradeScore) is int and state.profile.gradeScore < 70):
                card["eligibility"] = "조건 불충족"
                if state.profile.citizenship == "other":
                    card["reasons"].append("신규 선발은 대한민국 국적이 필요해요.")
        if card["id"].startswith("stem-") and card["verified"]:
            if type(state.profile.gradeScore) is int:
                card["reasons"].append(f"입력한 백분위 {state.profile.gradeScore}점 · 지난 백분위 기준은 87점 이상이었어요.")
            if state.education.yearLevel:
                card["reasons"].append(f"지난 모집은 3학년 대상 · 입력한 학년은 {state.education.yearLevel}학년이에요.")
            if state.education.extraSemester:
                card["reasons"].append("지난 모집에서는 정규 수업연한 초과자가 제외됐어요.")
            if state.gpaScale and state.gpa is not None:
                threshold = 3.5 if state.gpaScale == "4.5" else 3.3 if card["id"] == "stem-one" else None
                card["reasons"].append(f"지난 평점 기준 {threshold}점과 비교하면 " + ("충족해요." if state.gpa >= threshold else "백분위 기준도 확인하세요.") if threshold else "지난 공고에 해당 만점 기준이 없어요.")
        if not card["reasons"]:
            card["reasons"].append("현재 신청 기간이에요." if card["status"] == "접수 중" else
                                   "같은 시기 모집 이력이 있어요." if card.get("estimate") else "학교에서 안내한 관련 공고예요.")
        results.append(card)
    def priority(c):
        group = (0 if c["status"] == "접수 중" else 1 if c["status"] == "접수 예정" else
                 2 if c.get("estimate") else 3 if c.get("additional") else 4)
        return (c["eligibility"] == "조건 불충족" or bool(c.get("matchNote")), group,
                (c.get("estimate") or {}).get("confidence") != "높음",
                -len(set(tags).intersection(c["tags"])), not c.get("major") if state.education.majorName else False,
                c.get("deadline") if group <= 1 else (c.get("estimate") or {}).get("start", "9999"),
                c["id"])
    results = [c for c in results if names or c["eligibility"]!="조건 불충족"]
    results = [c for c in results if names or c["status"] != "마감" or c.get("estimate") or c.get("additional")]
    from .constraints import rank_score
    snapshot = state.model_dump(exclude_none=True)
    results.sort(key=lambda c:(priority(c)[:2], -rank_score(c,snapshot), priority(c)[2:]))
    if not names and personal_query(text):
        from .search import personal_results
        return personal_results(state, results, notices)
    if not names and not tags and not campus_only(text) and not re.search("학교장학|교내장학", q):
        terms = [k for k in re.findall(r"[가-힣a-zA-Z0-9]{3,}", re.sub("장학금|장학생|장학", " ", text))
                 if not re.match("우리학교|대학생|고려대|세종캠|신청|찾아|알려|추천|보여|가능|있어|받을|내년|지원|학기|모집|뭐가", k)]
        terms = [re.sub("(에서|은|는|이|가|을|를)$", "", k) for k in terms]
        today = datetime.now(KST).date()
        extra = [raw_card(row) for row in notices.values()
                 if (wants_history(text) or (not current_only(text) and (today-row["posted"]).days <= 365))
                 and any(t in row["title"] for t in terms if len(t)>=2 and t not in {"학교","대학교","우리학교","학과","학년","학교에서","혜택","전공","모집","지원","학생","사업","신청","프로그램","관련","궁금해","있을까"})
                 and not re.search("결과|지급", row["title"])][:3]
        if extra:
            return extra
        if terms and not re.search("장학|등록금|학비|전체|모든|우리학교|맞춤|추천",q):
            return []
        if re.search(r"[가-힣A-Za-z]{2,}장학(?:금|회|재단)", q) and not re.search(
                "학교|대학|지원|있는|받는|받을|싶은|다른|이번|학기|내년|가능|추천|전체|맞는|세종|관한|나온|등록금|무슨|어떤", q):
            return []
    return results


def school_intent(message, state, invoke):
    # Only a bounded search term or reference to a previous card can affect the flow.
    try:
        response = invoke({"task": "interpret", "message": message, "question": None,
                           "state": {"profile": {}, "explore": "school", "query": state.query,
                                     "focusedBenefitId": state.schoolFocus},
                           "catalog": [{"id": c["id"], "name": c["name"], "category": c["category"]}
                                       for c in updates(state.schoolIds or [], [])],
                           "schema": TurnIntent.model_json_schema()}, read_timeout=6)
        return TurnIntent.model_validate(response["intent"])
    except Exception:
        return None


PUBLIC = "정부·지역도 찾아줘"
SAVE = "다음 모집 관심에 추가"
DECLINE = "학교 장학금만 볼게요"
YES = r"^(응|네|넵|예|좋아|그래|ㅇㅇ|웅|해줘|보여줘|찾아줘)(요|주세요|해줘|보여줘|찾아줘|부탁해)?[.!?~]*$"
NAMED = r"이공계|국가우수|미래로|면학|국가장학|국가근로|성적우수|청년창업농|마이크로디그리|특별장학|인문100년|반도체|프로그램장학"
FOLLOW = r"그장학금|그공고|그제도|그거|이거|그건|그럼|이건|둘|두개|그중|아까|준비|서류|언제|마감|작년|지난|문의|전화|비교|차이|신청|접수|자격|왜|이유|얼마|일정|관심|지원가능|불가능|다음|다시열|지금|지금도|설명|뭐야|무슨|무엇|쉽게|대상|가능해|가능한가|받을수|기준|추가모집"


def reply(state, message, cards=None, actions=None, watch=None):
    result = {"state": state.model_dump(exclude_none=True), "kind": "message" if cards is None else "results",
              "message": message, "actions": actions or []}
    if cards is not None:
        result["scholarships"] = cards
    if watch:
        result["watchIds"] = watch
    return result


def academic_input(q, state):
    year = re.search(r"(-?\d+(?:\.\d+)?)학년(?!도)", q)
    score = re.search(r"백분위(?:점수)?(?:는|가)?(-?\d+(?:\.\d+)?)", q)
    scale = re.search(r"(4\.[35])(?:만점|기준)", q)
    grade = re.search(r"(?:평점|학점)(?:은|이|는|가)?(-?\d+\.\d+)", q)
    slash = re.search(r"(-?\d+(?:\.\d+)?)/(4\.[35])", q)
    if year and (not year[1].isdigit() or not 1 <= int(year[1]) <= 4):
        return "학년은 1~4학년 중 알려 주세요. 정규 학기를 넘겼다면 ‘초과학기’라고 입력해 주세요."
    if (score and (not score[1].isdigit() or int(score[1]) > 100)) or ("백분위" in q and not score and not re.search("기준|뭐|궁금", q)):
        return "성적표의 백분위를 0~100 사이 정수로 알려 주세요. 예를 들면 ‘백분위 85’예요."
    if not slash and not grade and re.fullmatch(r"\d+\.\d+(?:점|이야|야)?",q):
        return "만점이 4.3인가요, 4.5인가요? ‘3.8/4.5’처럼 알려 주세요."
    if slash or grade or "평점" in q:
        value = slash[1] if slash else grade[1] if grade else None
        base = slash[2] if slash else scale[1] if scale else None
        if not value or not base or not 0 <= float(value) <= float(base):
            return "평점과 만점 기준을 ‘3.8/4.5’ 또는 ‘3.8/4.3’처럼 함께 알려 주세요. 백분위로 바꾸지 않아요."
        state.gpa, state.gpaScale = float(value), base
    if year:
        state.education.yearLevel, state.education.extraSemester = int(year[1]), False
    if "초과학기" in q:
        state.education.yearLevel, state.education.extraSemester = None, True
    if score:
        state.profile.gradeScore = int(score[1])
    return bool(year or score or slash or grade or "초과학기" in q)


def explain_card(c, q):
    lines = [c["name"]]
    if c["status"] == "마감":
        lines.append(c["deadline"].replace("T", " ") + "에 접수가 끝났어요.")
    elif c["status"] == "접수 중":
        lines.append(c["deadline"].replace("T", " ") + "까지 신청할 수 있어요. 선발 조건은 별도로 확인해 주세요.")
    elif c["status"] == "접수 예정":
        lines.append("아직 접수 전이에요.")
    else:
        lines.append("현재 접수 중인지는 확인되지 않았어요.")
    if re.search("언제|작년|지난|다음|마감|일정|추가모집", q):
        lines.append("지난 공지일 · " + " / ".join(h["date"] for h in c["history"]))
        if c.get("additional"):
            lines.append("추가 모집 이력 · " + ", ".join(h["date"] for h in c["additional"]) + " (재모집 미정)")
        if not c.get("estimate"):
            lines.append("다음 모집 일정은 아직 확인되지 않았어요.")
    if c.get("estimate"):
        e = c["estimate"]
        lines.append(f'최근 3년 중 {e["count"]}회 공지 · 다음 공지 예상 범위 {e["start"]} ~ {e["end"]} (미확정)')
    if not re.search("지금|불가능|언제|마감|다음|작년", q) or re.search("자격|조건|서류|비교|방법|얼마|이유", q):
        lines.extend([c["summary"], c["check"]])
    if re.search("서류|준비|첨부", q):
        lines.append("공고 첨부 · " + (" / ".join(f["name"] for f in c["files"]) or "별도 양식은 원문에서 확인하세요."))
    if re.search("전화|문의", q):
        lines.append(c.get("contact") or "일반 장학 문의 · 학생생활지원팀 044-860-1033")
    if re.search("어떻게|신청방법|신청할래", q) and c.get("apply"):
        lines.append("상세 보기의 공식 신청 사이트에서 신청하세요.")
    if re.search("학년|평점|백분위|자격|왜|이유|초과학기|학점|/4", q):
        lines += c["reasons"]
    return "\n".join(lines)


def campus_turn(state, message, action, invoke=None):
    if action == "confirm" and state.explore == "school":
        message = state.query or "우리 학교 장학금"
    elif action != "message":
        return None
    q = compact(message).replace("k-패스", "k패스")
    if state.explore != "school":
        if not re.search("교내|학교장학|우리학교|사업단|미래로|이공계|청년창업농|성적우수", q):
            return None
        state.explore, state.query = "school", ""
    state.focusedBenefitId = state.comparisonIds = state.officialFocus = None
    decline = re.search("학교장학금만|학교만|정부.*(말고|빼|제외|싫)|^아니(요|괜찮아)?$|^됐어", q)
    yes = re.match(YES, q)
    if decline and not re.search("말고.+장학|학교만.+찾아", q):
        state.offer = None
        return reply(state, "학교 공고만 볼게요. 원하는 조건을 바꾸거나 지난 모집 기준을 물어보세요.", actions=["우리 학교 장학금", "성적 장학금"])
    if yes and not state.offer:
        return reply(state, "어떤 내용을 이어서 볼까요?", actions=["지난 모집 기준", "우리 학교 장학금", PUBLIC])
    expand = bool(state.offer and (yes and (state.offer == "public" or re.search("찾아|보여",q)) or re.search("정부|지역도", q))) or q == compact(PUBLIC)
    explicit = re.search(GENERAL, q) and not re.search("우리학교|교내|사업단|학교장학|세종캠퍼스", q)
    if state.offer and re.search("찾아보지|찾지마|찾지말|안볼|보여주지|필요없|하지마|검색하지|싫어|안해",q):
        state.offer = None
        return reply(state, "기존 관심과 학교 공고를 그대로 둘게요.", actions=["우리 학교 장학금"])
    if state.offer and re.fullmatch("(응|그래|좋아|네)?(더|같은조건으로)?(보여|찾아)(줘|주세요)[.!?]*",q):
        expand = True
    if re.search("(정부|지역).*(하지마|찾지마|찾지말|원하지않|관심없|말아|안볼|빼줘|필요없|보여주지)",q):
        state.offer = None
        return reply(state,"학교에서 찾은 결과를 유지할게요.", actions=["우리 학교 장학금"])
    if action != "confirm" and (expand or explicit or q == "청년지원혜택"):
        if "장학" in q and not state.offer:
            expand = True
        if expand and state.schoolIds and all(i.startswith("stem-") for i in state.schoolIds):
            state.preferences = list(dict.fromkeys([*(state.preferences or []), "이공계"]))[:12]
        state.explore, state.schoolIds, state.schoolFocus = "public", None, None
        state.query, state.queryConfirmed, state.askedCount = "", False, 0
        state.filters = type(state.filters)()
        state.offer = None
        if expand:
            state.query = "장학금"
            state.queryConfirmed = True
        return None
    academic = academic_input(q, state) if action == "message" else False
    if isinstance(academic, str):
        return reply(state, academic)
    save = action == "message" and bool(yes and state.offer == "watch" or re.search("관심.*(추가|등록|넣어|저장)|알려줘.*등록", q))
    if re.search("추가하지|등록하지|넣지|관심없", q):
        state.offer = None
        return reply(state, "관심에 추가하지 않을게요. 기존 조건은 유지했어요.", actions=[PUBLIC])
    index = next((i for i, pattern in enumerate(("첫번째|첫째|1번", "두번째|둘째|2번", "세번째|셋째|3번"))
                  if re.search(pattern, q)), None)
    if state.schoolIds and {"stem-one","stem-two"}.intersection(state.schoolIds) and re.search("한학기|2년|일시지원|재학중우수",q) and "이공계" not in q:
        message = "이공계 " + message
        q = compact(message)
    named = re.search(NAMED, q)
    tags = [t for t,p in TAGS.items() if re.search(p,q)]
    broad = re.search("우리학교장학|다른것|다른장학금|전체장학|학교장학금|대안", q)
    follow = bool(state.schoolIds and not named and not broad and (save or academic or index is not None
                  or re.search(FOLLOW, q) and not tags))
    if action == "message" and invoke and not (named or follow or broad or tags or academic or save):
        intent = school_intent(message, state, invoke)
        if intent is None:
            return dict(kind="fallback", state=state.model_dump(exclude_none=True), message="", failure="provider")
        if intent and state.schoolIds and intent.action in ("overview","eligibility","application","documents","compare","benefit","clarify","explain"):
            follow = True
            if intent.benefitId in state.schoolIds:
                index = state.schoolIds.index(intent.benefitId)
            q += {"documents":"서류","compare":"비교","application":"신청방법","eligibility":"자격"}.get(intent.action,"")
        elif intent and intent.query:
            tags = [t for t,p in TAGS.items() if re.search(p,compact(intent.query))]
            message += " " + " ".join(tags)
            if not tags and not re.search("장학|학비|등록금|인턴|학과", q):
                return reply(state, "현재 학교 공고에서 어떤 분야를 찾아볼까요? 등록금이나 생활비처럼 알려 주세요.",
                             actions=["등록금 전액","생활비",PUBLIC])
        elif not re.search("장학|학비|등록금|인턴|학과", q):
            return reply(state, "학교 장학금과 관련해 어떤 도움이 필요한지 조금 더 알려 주세요. 지금 보던 조건은 그대로예요.", actions=["우리 학교 장학금","등록금 전액","근로"])
    if save and re.search("하면|어떻게|뭐야|뭔지|무슨|방법|되나요|뜻",q):
        return reply(state, "관심에 추가하면 같은 기기에서 다시 방문할 때 새 공고와 마감 소식을 볼 수 있어요. 아직 저장하지 않았어요.",
                     actions=[SAVE] if state.schoolIds else ["우리 학교 장학금"])
    if save and not state.schoolIds and not named:
        return reply(state, "먼저 관심에 담을 장학금을 찾아볼까요?", actions=["우리 학교 장학금","근로"])
    if action == "confirm":
        follow = False
    if not follow:
        keep = named or re.search("그중|아까|추가로|같은조건", q)
        preferences = list(dict.fromkeys([*(state.preferences or [] if keep else []), *tags]))
        state.preferences = preferences[:12]
        state.query = message[:300].strip()
        state.queryConfirmed, state.schoolFocus = True, None
    cards = recommend(state.query, state, focus=follow)[:12]
    state.schoolIds = [c["id"] for c in cards]
    state.offer = None
    if index is not None and index >= len(cards):
        return reply(state, "그 순번의 공고가 없어요. 지금 목록에서 다시 골라 주세요.", cards)
    if index is not None:
        state.schoolFocus = cards[index]["id"]
    if len(cards) == 1:
        state.schoolFocus = cards[0]["id"]
    if re.search("둘|비교|차이|모두", q):
        state.schoolFocus = None
    selected = [c for c in cards if c["id"] == state.schoolFocus] or cards
    if save and selected:
        if len(selected) > 1 and not all(c["id"].startswith("stem-") for c in selected) and "모두" not in q:
            return reply(state, "어떤 장학금을 관심에 추가할까요? 공고를 선택하거나 순번을 알려 주세요.", cards,
                         [f"{i+1}번 관심 등록" for i in range(min(len(cards),3))])
        state.offer = "public"
        return reply(state, "관심 목록에서 다음 공지를 확인할 수 있어요. 같은 조건으로 정부·지역 장학금도 찾아볼까요?", cards,
                     [PUBLIC,DECLINE], [c["id"] for c in selected])
    active = [c for c in selected if c["status"] == "접수 중" and c["eligibility"] != "조건 불충족"]
    stem = bool(selected and all(c["id"].startswith("stem-") for c in selected))
    if not cards:
        text = "이 조건으로 확인된 학교 모집과 반복 이력이 없어요."
    elif stem or len(selected) == 1 or follow and len(selected) <= 3 or re.search("비교|차이", q):
        intro = "두 유형 모두 이번 모집은 끝났어요.\n" if stem and len(selected)==2 and all(c["status"]=="마감" for c in selected) else ""
        if stem and not follow and len(selected)==2 and not re.search("비교|차이|자격|준비|마감|언제|가능|지금",q):
            text = "말씀하신 건 국가우수장학금(이공계) 같아요. 세종캠퍼스에서는 두 유형을 모집했어요.\n" + "\n".join(
                c["name"] + " · " + c["summary"] for c in selected)
            text += "\n" + (intro.strip() or "자세한 모집 상황은 아래 공고에서 확인하세요.")
        else:
            text = intro + "\n\n".join(explain_card(c,q) for c in selected[:2])
    elif follow and not re.search("신청|접수|지금|가능",q):
        return reply(state, "어떤 장학금에 대해 궁금하세요? 목록에서 선택하거나 순번을 알려 주세요.", cards,["첫 번째 준비 서류","두 번째 신청 방법"])
    else:
        text = ("현재 신청 기간인 후보는 " + ", ".join(c["name"] for c in active[:3]) + "예요. 최종 자격은 별도로 확인해 주세요." if active else "지금 접수 중이라고 확인된 학교 공고가 없어요.")
        if "성적" in tags and any(c["id"]=="merit" for c in cards):
            text += "\n성적우수장학금은 학과장 또는 전공 주임 추천도 필요해요. 이공계 국가우수장학금은 학년과 이수학점도 봐요."
        if not state.education.yearLevel and not state.education.extraSemester and any(c["id"]=="farm" for c in active):
            text += "\n청년창업농장학금은 학년 조건이 있어요. 지금 몇 학년인가요?"
    if "소득 무관" in tags and not follow:
        text += "\n소득 제한이 없다는 근거는 확인되지 않아 성적만으로 받을 수 있다고 단정하기 어려워요."
    actions = ["첫 번째 준비 서류","첫 번째 신청 방법"] if len(selected)>1 else ["준비 서류","신청 방법"]
    if len(selected)>1:
        actions.append("첫 번째랑 두 번째 비교")
    if state.profile.gradeScore is not None and "백분위" in q and len(selected)>2:
        text += f"\n백분위 {state.profile.gradeScore}점을 반영했어요."
    if active and academic and len(selected)>2:
        text += "\n" + " ".join(r for c in active for r in c["reasons"] if "학년" in r or "백분위" in r)
    if re.search("부담|막막|힘들|걱정",q):
        text = "비용 부담을 줄일 수 있도록, 지금 할 수 있는 일부터 짚어볼게요.\n" + text
    if not active:
        upcoming = next((c for c in selected if c.get("estimate") or c.get("additional")), None)
        if upcoming and not stem and len(selected)>1:
            text += "\n다음 모집 후보로는 " + upcoming["name"] + "의 지난 공지를 확인해 보세요."
        if selected and (stem or len(selected)==1) and (upcoming or stem) and not re.search("지금|불가능|접수|마감",q):
            state.offer = "watch"
            text += "\n새 공고가 올라오면 확인할 수 있도록 관심에 추가할까요?"
            actions = [SAVE, PUBLIC, "지난 모집 기준"]
        else:
            state.offer = "public"
            text += "\n같은 조건으로 정부·지역 장학금도 찾아볼까요?"
            actions = ([SAVE] if stem or len(selected)==1 and upcoming else []) + [PUBLIC,DECLINE] + (["이공계 우수 장학금"] if "성적" in tags else [])
    if not follow and campus_only(state.query):
        state.offer = None
        actions = ["성적우수장학금","미래로장학금","국가장학금과 국가근로 비교해줘","교외 장학금"]
    if not follow and any("departmentMatch" in c for c in cards):
        state.offer = "public"
        actions = ["우리 학교 장학금","정부·지역도 찾아줘"]
        if any(c.get("departmentMatch") and c.get("estimate") for c in cards):
            actions.insert(0,"첫 번째 관심에 추가")
    return reply(state, text, cards, actions)
