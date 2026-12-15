"""Collect only missing academic conditions for the current school search."""
import difflib
import re

from . import scholarships
from .education_lookup import DIRECTORY

PROMPTS = {
    "majorId": "학과 공지와 교내 공통 혜택을 함께 살펴볼게요. 어느 학과에 재학 중이세요?",
    "yearLevel": "학년별 모집 조건을 확인하려고 해요. 현재 몇 학년이세요? 1~4학년 또는 초과학기로 알려 주세요.",
    "majorTrack": "전공 이수 방식에 따라 지원 조건이 달라져요. 심화전공, 이중전공, 융합전공 중 어떤 과정인가요? 미정이어도 괜찮아요.",
    "additionalMajor": "함께 이수하는 전공 이름을 알려 주세요.",
}
VALUES = {"yearLevel": ["1학년","2학년","3학년","4학년","초과학기"],
          "majorTrack": ["심화전공","이중전공","융합전공","미정"]}


def norm(text):
    return re.sub(r"[\s·ㆍ.?!,]", "",text).casefold()


MAJORS = {norm(m["name"]): m for m in DIRECTORY["majors"]}


def candidates(text):
    key = re.sub("(이야|이에요|입니다|인데|야)$","",norm(text))
    if key=="인사보":
        return ["인공지능사이버보안학과"]
    matches = [m for m in MAJORS if len(key)>=2 and key in m]
    return [MAJORS[k]["name"] for k in (matches or difflib.get_close_matches(key,MAJORS,4,.48))[:5]]


def mentioned_majors(text):
    # Match complete official names; a suffix like 약학과 in an unknown department is not proof.
    parts = re.split(r"[\s,/]|저는|나는|학과는|전공은|아니라|말고|고려대학교|세종캠퍼스",text)
    q = norm(text)
    names = [name for name in MAJORS if (q==name or any(norm(part).startswith(name) for part in parts))
             and not re.search(name+r"(?:이?아니|말고|가아니|가아닌)",q)]
    return [name for name in names if not any(name!=other and name in other for other in names)]


def ask(state, field, choices=None, error=""):
    state.academicField = field
    prompt = error + PROMPTS[field]
    question = dict(field=field,prompt=prompt,benefitCount=0,canSkip=True,
                    suggestedReplies=[dict(label=v,text=v) for v in (choices or VALUES.get(field,[]))])
    return dict(state=state.model_dump(exclude_none=True),kind="question",message=prompt,question=question)


def collect(req,state,intent):
    text = req.message if req.action=="message" else state.query if req.action=="onboard" else ""
    q = norm(text)
    field = state.academicField
    previous = scholarships.personal_query(state.query) and state.explore=="school"
    quoted = {k:norm(v) for k,v in (intent.quotes if intent else {}).items() if v and v in text}
    names = mentioned_majors(text)
    if len(names)>1 and quoted.get("majorId") in names and quoted.get("additionalMajor") in names and quoted["majorId"]!=quoted["additionalMajor"]:
        names = [quoted["majorId"]]
    skip = req.action=="continue" or re.fullmatch("모름|잘?모르겠어(요)?|패스|건너뛰기?|몰라(요)?",q)
    year = re.search(r"(?<![\d.])(-?\d+(?:[.]\d+)?)학년(?!도)", re.sub(r"\s","",text))
    track = re.search(r"(심화전공|이중전공|융합전공|미정)(?=이야|이에요|이수|중|입니다|하고있|$)",q)
    if not track and (names or year):
        track = re.search(r"(심화전공|이중전공|융합전공)(?=장학|지원|혜택|이고|인데|학생)",q)
    if not track and quoted.get("majorTrack") and not re.search("전공(및|과|에맞|이뭐|이란|도궁금)",q):
        track = re.fullmatch("(심화전공|이중전공|융합전공|미정)",quoted["majorTrack"])
    if field=="yearLevel" and re.fullmatch(r"-?\d+",text.strip()):
        year = re.fullmatch(r"(-?\d+)",q)
    fresh = (scholarships.personal_query(text) or names and re.search("혜택|장학|지원금",q)) and not re.fullmatch("심화전공|이중전공|융합전공",q)
    correcting = previous and (year or track or names or "초과학기" in q) and not re.search("신청|가능|대상|뭐|언제|비교|해외|교환학생",q)
    if not fresh and not field and not correcting and not (previous and req.action=="confirm"):
        return None
    if field and not (fresh or names or year or track or skip):
        from .topics import named
        from .search import subject_for
        if (named(text) or subject_for(text)) and (not candidates(text) or re.search("할인|궁금|알려|추천|싶어",q)):
            state.academicField = None
            return None
    if req.resumeTopicId or re.search("정부·?지역|교환학생|해외연수|우리학교장학금$|전공이뭐|차이가뭐",q) or (
            field and not (fresh or correcting or skip or names or year or track) and intent and
            intent.relation in ("switch","aside") and re.search("알려|궁금|찾아|뭐|어떻게|추천|보여|싶어",q)):
        state.academicField = None
        return None
    if field and re.search("학번",q) and not year and field=="yearLevel":
        return ask(state,field,error="학번만으로 현재 학년을 정할 수 없어요. ")
    if fresh and not (previous and correcting) and req.action!="confirm":
        if state.activeTopicId and state.activeTopicId!="장학금":
            from .topics import remember
            remember(state)
            state.destination = state.officialFocus = state.focusedBenefitId = state.comparisonIds = None
        from .constraints import update
        state.query = (text if scholarships.personal_query(text) else "내 학과 "+text)[:300]
        state.academicSkipped = []
        state.schoolIds, state.schoolFocus, state.offer, state.subject = [], None, None, None
        state.preferences, state.requiredTerms, state.excludedTerms, state.availability = [], [], [], None
        update(state,text,None)
        field = None
    state.queryConfirmed, state.activeTopicId, state.explore = True, "장학금", "school"
    edu = state.education
    if edu.majorName:
        current = MAJORS.get(norm(edu.majorName))
        if current:
            edu.majorId,edu.majorName = current["id"],current["name"]
        else:
            edu.majorId = edu.majorName = None
    if edu.additionalMajor and norm(edu.additionalMajor) not in MAJORS:
        edu.additionalMajor = None
    if skip and field:
        state.academicSkipped = list(dict.fromkeys([*state.academicSkipped,field]))
    elif names:
        if len(names)>1:
            return ask(state,"majorId",[MAJORS[k]["name"] for k in names[:5]],"기본전공을 하나만 확인할게요. ")
        major = MAJORS[names[0]]
        if field=="additionalMajor":
            if major["name"]==edu.majorName:
                return ask(state,field,error="기본전공과 다른 전공을 입력해 주세요. ")
            edu.additionalMajor = major["name"]
        else:
            edu.majorId,edu.majorName = major["id"],major["name"]
    elif field in ("majorId","additionalMajor") and text and not (year or track or "초과학기" in q):
        return ask(state,field,candidates(text),"학과명을 정확히 확인하지 못했어요. ")
    if year and "초과학기" in q:
        return ask(state,"yearLevel",error="정규 학년과 초과학기 중 현재 상태 하나만 알려 주세요. ")
    if year:
        if year[1] not in ("1","2","3","4"):
            return ask(state,"yearLevel",error="학년 범위를 벗어났어요. ")
        edu.yearLevel,edu.extraSemester = int(year[1]),False
    elif "초과학기" in q:
        edu.yearLevel,edu.extraSemester = None,True
    if track and (not field or field=="majorTrack" or track[1]!="미정"):
        if edu.majorTrack!=track[1]:
            edu.additionalMajor = None
        edu.majorTrack = track[1]
    if edu.majorTrack in ("이중전공","융합전공") and quoted.get("additionalMajor") in MAJORS:
        additional = MAJORS[quoted["additionalMajor"]]["name"]
        if additional != edu.majorName:
            edu.additionalMajor = additional
    state.academicField = None
    for key,missing in (("majorId",not edu.majorName),("yearLevel",not (type(edu.yearLevel) is int or edu.extraSemester)),
                        ("majorTrack",not edu.majorTrack and re.search("전공",state.query)),
                        ("additionalMajor",edu.majorTrack in ("이중전공","융합전공") and not edu.additionalMajor)):
        if missing and key not in state.academicSkipped:
            return ask(state,key)
    cards = scholarships.recommend(state.query,state)[:12]
    if not edu.majorTrack and "majorTrack" not in state.academicSkipped and any(c.get("needsTrack") for c in cards):
        return ask(state,"majorTrack")
    state.schoolIds = [c["id"] for c in cards]
    state.offer = None if any(c["status"]=="접수 중" for c in cards) else "public"
    return scholarships.reply(state,"공식 공고의 모집 기간과 지원 대상을 확인했어요." if cards else
                              "수집된 학교 공고에서 조건에 맞는 모집을 확인하지 못했어요.",cards,
                              ["정부·지역도 찾아줘"] if state.offer else [])
