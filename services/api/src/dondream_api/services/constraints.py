"""Constraints shared by school, official and rule-based chat results."""
import re

ALIASES = {
    "k패스": ("k패스","케이패스","대중교통비환급지원"),
    "애플": ("apple","애플","맥북","아이패드"),
    "삼성": ("삼성","samsung","갤럭시"),
    "대출": ("대출","융자"),
    "교통비": ("교통비","교통카드","대중교통"),
    "월세": ("월세","임차료"),
}
GENERIC = {"근거","판정근거","설명","조건은","조건을","등록","학교","대학교","우리학교","지원","혜택","공고","대학생","내학과","학과","학년","학생","대학","조건","지역","정부","교내","지금","현재","모집","신청","접수","마감","아까","지난거"}


def norm(text):
    return re.sub(r"[\s·\-‐‑–]", "", text.lower())


def canonical(word):
    word = norm(word)
    return next((k for k,v in ALIASES.items() if word in v), word)


def matches(term, text):
    key = canonical(term)
    return any(w in norm(text) for w in ALIASES.get(key,(key,)))


def exclusions(text):
    found = []
    for m in re.finditer(r"([가-힣a-zA-Z0-9\-]{2,24}?)(?:은|는|을|를|이|가)?\s*(?:말고|빼고|제외|아니라|대신|싫어|원하지 않)",text):
        term = canonical(m[1])
        if term not in GENERIC and len(term)>1:
            found.append(term)
    return found


def selected_terms(values, text):
    return [canonical(w) for w in values if norm(w) in norm(text) and norm(w) not in GENERIC
            and re.fullmatch(r"[가-힣a-zA-Z0-9 -]{2,30}",w) and not re.search(r"\d{4}",w)]


def update(state, text, intent):
    q = norm(text)
    if re.search("제외취소|제외해제|조건초기화|필터해제|조건없이",q):
        state.excludedTerms, state.requiredTerms, state.availability = [], [], None
    excluded = exclusions(text) + selected_terms(intent.exclude if intent else [],text)
    include = selected_terms(intent.include if intent else [],text)
    for brand in ("애플","삼성"):
        if matches(brand,text) and brand not in excluded and (excluded or brand+"만" in q):
            include.append(brand)
    if re.search("다시포함|도포함|다시보여",q):
        state.excludedTerms = [t for t in state.excludedTerms if not matches(t,q)]
    state.excludedTerms = [t for t in dict.fromkeys(state.excludedTerms+excluded) if t not in include][-12:]
    state.requiredTerms = [t for t in dict.fromkeys(state.requiredTerms+include) if t not in state.excludedTerms][-6:]
    if re.search("지난공고|과거이력|다음모집|모집예상|마감된것도|전체다시",q):
        state.availability = None
    elif re.search(r"(신청|지원)(이?가능|할수있|할수있을|가능한것)|접수중|모집중|모집예정|접수예정",q) and re.search("만|보여|찾아|목록|뭐가|어떤|전부|모두",q):
        state.availability = "upcoming" if "예정" in q and "중" not in q else "open" if "접수중" in q or "모집중" in q else "eligible"
    elif intent and intent.availability and intent.action in ("discover","filter","recommend") and re.search("가능|접수|모집|신청|전체|해제",q):
        state.availability = None if intent.availability=="all" else intent.availability


def allowed(row, state):
    title = row.get("name","")
    if any(matches(w,title) for w in state.get("excludedTerms",[])):
        return False
    return all(matches(w,title+" "+(row.get("benefit") or "")+" "+(row.get("summary") or ""))
               for w in state.get("requiredTerms",[]))


def relevant_public(topic, row):
    title = norm(row["name"])
    if re.search("파기|폐기|중지신청|변경신청|해지신청|반환신청|선정결과|지급결과|지원중단",title):
        return False
    audience = norm((row.get("target") or "")[:250])
    if re.search("검정시설|장비구입|산재근로자|체불청산|사업주지원|검정과목의면제", title):
        return False
    if re.search("수행기관|실시기관|위탁받은기관|연구단|사업주만|시설사용기관",audience) and not re.search("대학생|학부생|개인신청",audience):
        return False
    if not isinstance(topic,str):
        return True
    purpose = title + norm((row.get("benefit") or "")[:240])
    anchors = {"국가기술자격":"응시료|시험비|검정료","국가근로":"국가근로|근로장학","노트북":"노트북|컴퓨터|태블릿|스마트기기|정보화기기",
               "교통비":"교통비|통학비|교통카드|대중교통|버스비|교통요금|교통패스",
               "월세":"월세|임차료", "응시료":"응시료|시험비|검정료|자격시험",
               "장학금":"장학|학자금|등록금"}
    if topic in anchors and not re.search(anchors[topic],purpose):
        return False
    if topic in ("교통비","월세") and not re.search(anchors[topic],title):
        return False
    return not (topic in anchors and re.search("산재근로자|광업종사|신혼부부|전세(?:사기)?피해|한부모가족|초등학생|고등학생",title)
                and not re.search("대학생|대학재학",title))


def restrict(turn, group):
    """Apply the same final gate to all sources, including resumed and ordinal turns."""
    state = turn["state"]
    mode = state.get("availability")
    permitted = {"eligible":{"open"}, "open":{"open","review"}, "upcoming":{"upcoming"}}.get(mode)
    def keep(row):
        return allowed(row,state) and (not permitted or group(row) in permitted)
    for key in ("official","scholarships","references","secondary"):
        if turn.get(key):
            turn[key] = [r for r in turn[key] if keep(r) and not (
                key=="official" and group(r)=="excluded")]
    ranked = turn.get("recommendation")
    if ranked:
        rows = ranked["results"]
        ranked["results"] = [r for r in rows if keep(r)]
        if len(rows) != len(ranked["results"]):
            ranked["count"] = ranked["totalCount"] = len(ranked["results"])
            ids = {r["id"] for r in ranked["results"]}
            ranked["evidence"] = [e for e in ranked.get("evidence",[]) if e["benefitSlug"] in ids]
    empty = not any((turn.get("scholarships"), turn.get("official"), (ranked or {}).get("results"), turn.get("references")))
    if mode and empty and turn.get("kind")=="results":
        turn["message"] = "요청한 기간과 조건이 확인된 결과가 없어요."
        turn.pop("blocks", None)
        if turn.get("scholarships") is None:
            turn["actions"] = ["전체 다시 보기"]
    if turn.get("scholarships") is not None:
        ids = [r["id"] for r in turn["scholarships"]]
        state["schoolIds"] = ids
        if state.get("schoolFocus") not in ids:
            state.pop("schoolFocus",None)
        if turn.get("watchIds"):
            turn["watchIds"] = [i for i in turn["watchIds"] if i in ids]
        if not ids and mode:
            state["offer"] = "public"
            turn["actions"] = ["전체 다시 보기","정부·지역도 찾아줘"]
            turn["message"] = "선택한 모집 조건과 자격을 모두 확인한 학교 공고가 없어요."
    if state.get("excludedTerms") or state.get("requiredTerms") or mode:
        ids = {r.get("id") for r in (turn.get("official") or []) + (ranked or {}).get("results",[])}
        for key in ("officialFocus","focusedBenefitId"):
            if state.get(key) not in ids and state.get(key)!="list":
                state.pop(key,None)
        if state.get("comparisonIds"):
            state["comparisonIds"] = [i for i in state["comparisonIds"] if i in ids]
    for topic in state.get("topics",[]):
        if topic["id"]==state.get("activeTopicId"):
            for key in ("schoolIds","schoolFocus","officialFocus","focusedBenefitId","comparisonIds"):
                topic.pop(key,None)
                if key in state:
                    topic[key] = state[key]


def rank_score(row, state):
    title = row.get("name","")
    topic = state.get("subject") or state.get("activeTopicId","")
    quality = sum(bool(row.get(k)) for k in ("summary","verified","deadline","target","documents"))/5
    match = 1 if topic and matches(topic,title) else .8 if row.get("verified") else .6
    fit = 1 if (row.get("status")=="eligible" or row.get("major") and
                row["major"] == state.get("education",{}).get("majorName")) else .5
    period = 1 if row.get("periodState")=="open" or row.get("status")=="접수 중" else .5 if row.get("estimate") else 0
    pref = int(bool(set(row.get("tags",[])) & set(state.get("preferences",[]))))
    return 35*match + 30*fit + 15*period + 10*pref + 10*quality
