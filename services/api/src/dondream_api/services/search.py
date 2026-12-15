"""Discovery across school programs. Only reviewed public vocabulary can leave the API."""
from collections import defaultdict
from datetime import datetime, date
from html import unescape
from hashlib import sha256
import re

from .education_lookup import DIRECTORY
from .scholarships import KST, compact, forecast, raw_card, reference, current_only, wants_history

# Synonyms support title/body matching and recovery when the planner omits a term.
ALIASES = {
    "교환학생": ("교환학생", "해외교환", "교환장학생", "해외파견", "미래에셋", "국제교환"),
    "해외 인턴": ("해외인턴", "글로벌인턴", "해외현장실습", "국제인턴"),
    "해외연수": ("해외연수", "어학연수", "국외연수", "해외탐방"),
    "공모전": ("공모전", "경진대회", "아이디어대회"),
    "연구 지원": ("연구비", "연구장려", "학부연구생", "연구지원"),
    "창업 지원": ("창업지원", "창업동아리", "창업교육", "스타트업"),
    "봉사활동": ("봉사활동", "사회봉사", "자원봉사"),
    "멘토링": ("멘토링", "멘토모집", "멘티모집"),
    "어학시험": ("어학시험", "토익", "토플", "오픽", "어학성적"),
    "현장실습": ("현장실습", "학점인턴", "인턴십모집"),
}
COUNTRIES = "일본 미국 독일 프랑스 영국 캐나다 중국 대만 스페인 호주 싱가포르".split()
PUBLIC_WORDS = set(COUNTRIES + """
고려대학교 세종캠퍼스 대학생 대학 청년 학부생 학생 학교 국제교류 해외 국내 파견 후보자 지원금 지원 사업
교육비 수업료 장학금 장학 장학생 성적 전액 근로 학자금 이공계 국가우수 미래로 국가근로 청년창업농 국가장학금
장학재단 미래에셋박현주재단 신청 자격 방법 일정 접수 기한 기간 준비 서류 제출 모집 절차 공고 선발
교통비 K패스 기후동행카드 교통 통학 대중교통 월세 임대 전세 주거 주택 행복주택 이사비 자취
생활비 식비 등록금 학비 항공료 체류비 장려금 비용 보조금 일경험 인턴 인턴십 실습 취업 채용 면접
어학 시험 응시료 자격증 창업 연구 프로그램 교육 할인 구매 노트북 태블릿 전자기기 소프트웨어 오피스
애플 삼성 갤럭시 아이패드 스토어 인증 무료 이용 건강 의료 건강검진 심리상담 문화 공연 도서관 문화생활
비교과 학과 사업단 교내 교외 서울 세종 전국 복지 재단 공공 해외취업 자립 훈련 면접비 공공임대
""".split())
PUBLIC_WORDS.update(a for group in ALIASES.values() for a in group)


def public_words(text):
    return list(dict.fromkeys(w for w in re.findall(r"[가-힣A-Za-z]+", text) if w in PUBLIC_WORDS))


def subject_for(text):
    q = compact(re.split("말고|대신|아니라", text)[-1])
    return next((name for name, words in ALIASES.items() if any(w in q for w in words)), None)


def terms_for(subject, intent=None):
    terms = list(ALIASES.get(subject, (compact(subject),)))
    if intent:
        for value in intent.searchTerms:
            word = compact(value)
            if (len(word) >= 3 and re.fullmatch(r"[가-힣a-z0-9]+",word)
                    and word not in {"프로그램","지원사업","장학금","대학생","지원금","장학생","신청방법"}
                    and (subject not in ALIASES or any(t in word for t in terms))):
                terms.append(word)
    return list(dict.fromkeys(terms))[:6]


def relevance(title, body, terms):
    title, body = compact(title), compact(body)
    if any(t in title for t in terms):
        return 1.0
    if any(t in body for t in terms):
        return .7
    # Character bigrams tolerate punctuation and small wording differences.
    grams = {title[i:i+2] for i in range(len(title)-1)}
    return .55 if any(len(t) >= 5 and sum(t[i:i+2] in grams for i in range(len(t)-1)) >= .8*(len(t)-1)
                       for t in terms) else 0


def excerpt(row, terms):
    text = " ".join((row.get("body") or row.get("summary") or "").split())
    if not text:
        text = " ".join(v["quote"] for v in row.get("fields",{}).values())
    text = re.sub(r"https?://\S+|\S+@\S+|0\d{1,2}[- .]?\d{3,4}[- .]?\d{4}", "", text)
    start = max(0, next((text.find(t) for t in terms if t in text),0)-55)
    return unescape(text[start:start+450])


def series(rows, today):
    """Collapse re-posts, then compare the same season across years."""
    groups = defaultdict(dict)
    for r in rows:
        title = compact(r["title"])
        if re.search("결과|지급|발표|합격|오리엔테이션|추가모집|사전준비",title):
            continue
        number = re.search(r"제?(\d{1,3})기", title)
        if "미래에셋" in title and "해외교환" in title:
            family, label = "mirae-exchange", "미래에셋 해외교환 장학생"
        elif number and "장학" in title:
            label = re.sub(r"제?\d+기|20\d\d년?도?|선발|모집|요강|안내|공고|수정|공지|[\[\]()]", "",title)
            if len(label)<6:
                continue
            family = "series-" + sha256(label.encode()).hexdigest()[:16]
        else:
            continue
        key = number.group(1) if number else str(r["posted"])
        pair = groups[family,label].setdefault(key,[r,r])
        if r["posted"] < pair[0]["posted"]:
            pair[0] = r
        if r["posted"] > pair[1]["posted"]:
            pair[1] = r
    cards = []
    for (family,label), rounds in groups.items():
        if len(rounds)<2:
            continue
        history = sorted((pair[0] for pair in rounds.values()), key=lambda r:r["posted"],reverse=True)
        latest = max((pair[1] for pair in rounds.values()), key=lambda r:r["posted"])
        forecasts = [forecast([r for r in history if (r["posted"].month <= 6)==half],today) for half in (True,False)]
        estimate = min(filter(None,forecasts), key=lambda f:f["start"],default=None)
        card = raw_card(latest)
        card.update(id=family,name=label,category="비용 지원",status="과거 이력",estimate=estimate,
                    history=[reference(r) for r in history[:8]], summary=excerpt(latest,[]) or "지난 모집 요강 확인",
                    changed=latest["id"]+"/"+card["changed"], series=True,
                    check="지난 모집 기준이에요. 새 공고에서 신청 기간과 선발 요건을 확인하세요.",
                    reasons=[f"동일 사업의 모집 {len(rounds)}회 확인"])
        if latest != history[0]:
            card["history"][0].update(title=latest["title"], url=latest["url"])
        cards.append(card)
    return cards


def school_results(subject, terms, state, data, text=""):
    programs, notices = data
    today = datetime.now(KST).date()
    scored = []
    for r in notices.values():
        title = compact(r["title"])
        if re.search("결과|지급안내|합격|수상자|선발자명단",title):
            continue
        if subject=="교환학생" and re.search("buddy|버디|도우미|멘토|외국인방문|방문교환",title):
            continue
        body = (r.get("summary") or "")+" "+(r.get("body") or "")+" "+" ".join(f["name"] for f in r["attachments"])
        body += " " + " ".join(v["quote"] for v in r.get("fields",{}).values())
        score = relevance(title,body,terms)
        if score<1 and subject in ALIASES and not any(t in compact(body[:250]) for t in terms):
            continue
        if score and not (score<1 and re.search("제외|불가",excerpt(r,terms)[:100]) and "장학" in title):
            scored.append((score,r))
    scored.sort(key=lambda pair:(pair[0],pair[1]["posted"]),reverse=True)
    # Keep the archive for recurrence analysis, never as a default recommendation.
    families = series([r for score,r in scored if score==1], today)
    if not wants_history(text):
        scored = [(score,r) for score,r in scored if (today-r["posted"]).days <= 365]
    direct = [r for score,r in scored if score==1]
    covered = {h["url"] for c in families for h in c["history"]}
    reviewed = [c for c in programs.values() if relevance(c["name"],"",terms)]
    covered.update(h["url"] for c in reviewed for h in c["history"])
    items = [(1,c) for c in reviewed+families]
    if subject=="교환학생" and families:
        covered.update(r["url"] for r in direct if "미래에셋" in r["title"])
    seen = set()
    for score,r in scored[:30]:
        if r["url"] in covered or (direct and score < 1):
            continue
        if subject=="교환학생" and ("교환" not in r["title"] and "파견" not in r["title"]):
            continue
        key = re.sub(r"\d+차|수정|\(.+?\)|공고|안내","",compact(r["title"]))
        if key in seen:
            continue
        seen.add(key)
        card = raw_card(r)
        is_program = not re.search("장학|지원금|장려금|연구비",r["title"])
        card.update(category="프로그램" if is_program else "비용 지원",
                    summary=excerpt(r,terms) or "제목만 확인된 공지예요. 자세한 요건은 공식 원문에서 확인하세요.",
                    status="과거 이력" if (today-r["posted"]).days>90 else "확인 필요")
        if r.get("fields"):
            card["criteriaEvidence"] = r["fields"]
        if score<1:
            card["matchNote"]="본문에서 관련 표현만 확인했어요."
        items.append((score,card))
    if current_only(text):
        items = [(s,c) for s,c in items if c["status"] in ("접수 중","접수 예정")]
    elif not wants_history(text):
        items = [(s,c) for s,c in items if c["status"] in ("접수 중","접수 예정")
                 or (today-date.fromisoformat(c["history"][0]["date"])).days <= 365]

    def priority(pair):
        score,c=pair
        fit = 0 if c["eligibility"]=="조건 불충족" else 1 if c["eligibility"]=="충족" else .5
        stage = {"접수 중":1,"접수 예정":.8}.get(c["status"],.6 if c.get("estimate") else .2)
        rank = .4*score+.25*fit+.2*stage+.1*bool(c.get("verified") or c.get("series"))+.05*bool(set(state.preferences or [])&set(c["tags"]))
        return (fit>0,not c.get("matchNote"),stage,rank,c["history"][0]["date"])
    ordered = [c for _,c in sorted(items,key=priority,reverse=True)]
    selected = []
    for kind in ("비용 지원","프로그램"):
        section = [c for c in ordered if (c["category"]=="프로그램")== (kind=="프로그램")]
        for c in section[:2]:
            c["reasons"].insert(0,subject+" 관련 "+kind+" 공지")
            if state.destination and state.destination not in c["summary"]+c["name"]:
                c["matchNote"]=state.destination+" 대상 여부 확인 필요"
            selected.append(c)
    return selected



DEPARTMENT_BOARDS = DIRECTORY["boards"]
SITES = {m["name"]: set(m["sites"]) for m in DIRECTORY["majors"]}
COLLEGES = {m["name"]:m.get("college") for m in DIRECTORY["majors"]}
PARENTS = {m["name"]:m.get("parent") for m in DIRECTORY["majors"]}


def boards_for(education):
    sites = SITES.get(education.get("majorName"),set()) | SITES.get(education.get("additionalMajor"),set())
    return {key for key,board in DEPARTMENT_BOARDS.items() if board["site"] in sites}


def application_window(row, today):
    """Use only labelled application periods. A yearless range can rule out a past round, never open one."""
    text = compact((row.get("body") or "") + " " + row.get("fields",{}).get("period",{}).get("quote",""))
    text = re.sub(r"\([월화수목금토일]\)", "", text)
    label = r"(?:(?:접수|신청|제출|모집)(?:기간|기한|일정|일시|마감)|모집방법1[).]기간)[:：]?"
    day = r"(?:(20\d{2})[년./-])?(\d{1,2})[월./-](\d{1,2})[일.]?"
    clock = r"(?:(\d\d?):(\d\d))?"
    # One month printed only once, e.g. "신청기간 가. 2026년 12월 7일 ~ 9일".
    short = re.search(label+r"(?:가[.)])?(20\d{2})년(\d{1,2})월(\d{1,2})일[~∼～-](\d{1,2})일",text)
    if short:
        y,m,start_day,end_day = map(int,short.groups())
        try:
            start, end = date(y,m,start_day),date(y,m,end_day)
            if start<=end<today and row["posted"]<=end:
                return "마감"
        except ValueError:
            return None
        return None
    match = re.search(label+day+clock+r"[~∼～-]"+day+clock, text)
    if not match:
        deadline = re.search(label+r"(?:~)?(20\d{2})[년./-](\d{1,2})[월./-](\d{1,2})",text)
        if deadline:
            try:
                if date(*map(int,deadline.groups())) < today:
                    return "마감"
            except ValueError:
                pass
        return None
    y,m,d,h,minute,yy,mm,dd,hh,mi = match.groups()
    try:
        start = date(int(y or row["posted"].year),int(m),int(d))
        end = date(int(yy or start.year),int(mm),int(dd))
    except ValueError:
        return None
    if end<start or end<row["posted"]:
        return None
    if end<today:
        return "마감"
    if not y or not row.get("checked") or re.search("조기마감|선착순|예산소진|모집취소",text):
        return None
    if start>today:
        return "접수 예정"
    if (h and today==start) or (hh and today==end):
        return None
    return "접수 중"


def academic_match(target, edu):
    reasons = []
    if edu.majorTrack and edu.majorTrack!="미정" and re.search(edu.majorTrack+r".{0,18}(제외|불가|안됩니다|지원할수없)",target):
        return None
    year = re.search(r"(?<!\d)([1-4])(?:학년)?(?:[~∼-]([1-4]))?학년(이상|이하|만|에한함|진입|1학기진입)?",target)
    if year and type(edu.yearLevel) is int and len(re.findall("학년",target))==1 and not re.search("또는|및|포함|제외|[,·][1-4]학년",target):
        low,high = int(year[1]),int(year[2] or year[1])
        if year[3]=="이상":
            high = 4
        if year[3]=="이하":
            low = 1
        if year[2] or year[3]:
            if not low<=edu.yearLevel<=high:
                return None
            reasons.append(f"{edu.yearLevel}학년 범위에 해당해요.")
    if edu.extraSemester and re.search("초과학기.{0,15}(제외|불가|제한)",target):
        return None
    if edu.majorTrack and edu.majorTrack!="미정":
        if "심화전공만" in target and edu.majorTrack!="심화전공":
            return None
    if re.search("학기진입|학기기?수료|이수학기",target):
        reasons.append("이수 학기와 해당 학기 진입 요건을 별도로 확인하세요.")
    return reasons


def personal_results(state, reviewed, notices):
    edu = state.education
    names = [m for m in (edu.majorName, edu.additionalMajor) if m]
    majors = [compact(m) for m in dict.fromkeys(names+[PARENTS.get(n) for n in names]) if m]
    colleges = [compact(COLLEGES[n]) for n in names if COLLEGES.get(n)]
    boards = boards_for(edu.model_dump())
    today = datetime.now(KST).date()
    covered = {h["url"] for c in reviewed for h in c["history"]}
    direct, general = [], []
    for card in reviewed:
        if card.get("eligibility")=="조건 불충족":
            continue
        if card.get("major") and compact(card["major"]) in majors:
            direct.append(card)
        elif card["category"]=="교내" and not card.get("major"):
            general.append(card)
    seen = set()
    for row in notices.values():
        if row["url"] in covered or not 0 <= (today-row["posted"]).days <= 365:
            continue
        title = compact(row["title"])
        if re.search("결과|합격|지급안내|수상자|선발자명단|대학원생|종료|취소|조기마감|설명회|학점포기|수강포기|수강신청|설문|만족도|교원|채용|등록금납부|보고서|증명서발급|실태조사|포탈.*오픈|참여조사|납부안내",title):
            continue
        board = row["id"].split("-")[0]
        fields = row.get("fields",{})
        target = compact(" ".join(dict.fromkeys(fields.get(k,{}).get("quote","") for k in ("target","major","year","track"))))
        body = compact(row.get("body") or "")
        evidence_text = title + " " + target + " " + body
        major = next((name for name in majors if name in evidence_text and
                      (name!="약학과" or re.search("(?<!신)약학과",evidence_text))),None)
        shared = bool(re.search("세종캠퍼스(?:소속)?(?:전체)?학부재학생|세종캠퍼스전체재학생",body+target))
        college = next((n for n in colleges if re.search(n+r"(?:소속|재학|학생|학부생|재학생)",target+title)),None)
        if not (major or board in boards or college or shared and board in ("ku","academic","campus","general","career")):
            continue
        if not re.search("장학|지원금|장려금|지원사업|연구비|활동비|응시료|인턴|특성화대학|마일리지|curt|현장실습|학습도우미|공모전|모니터링단|학기제|지원프로그램|해외연수",title) and not re.search("지원금|활동비|만원지급|장학금지급",body):
            continue
        conditions = (target+" "+body[:750]) if target and target not in body else body[:1000] or target
        if board in boards and not shared and not major and any(compact(name) in conditions for name in SITES if name not in (edu.majorName,edu.additionalMajor)):
            continue
        if state.profile.studentStatus=="leave" and re.search("휴학생.{0,8}(제외|불가)|참여제한.{0,15}휴학생",conditions):
            continue
        reasons = academic_match(conditions,edu)
        if reasons is None:
            continue
        status = application_window(row,today)
        if not status and (today-row["posted"]).days>90:
            if not wants_history(state.query):
                continue
            status = "과거 이력"
        if status=="마감" and not (major or shared or wants_history(state.query)):
            continue
        key = re.sub(r"\[.*?\]|안내|공고|홍보|수정|학생모집","",title.replace("학생모집","모집")) or title
        if key in seen:
            continue
        seen.add(key)
        card = raw_card(row)
        evidence = "학과명이 모집 자료에 명시돼 있어요." if major else "학과 게시판 공지 · 지원 대상 확인 필요"
        if college and not major:
            evidence = college+" 소속 대상 공고 · 세부 자격 확인 필요"
        if shared:
            evidence = "세종캠퍼스 학부 재학생 대상 공고예요."
        if status=="마감":
            evidence += " 지난 모집이에요."
        if re.search("이중전공.{0,16}(제외|불가|안됩니다)",body):
            reasons.append("이중전공 관련 제한이 있어요. 신청 전 원문을 확인하세요.")
        card.update(status=status or "확인 필요", category="교내" if shared else "단과대학" if college and not major else "학과",
                    reasons=[evidence,*reasons],summary=excerpt(row,majors+["지원자격","모집 대상"]) or evidence,
                    criteriaEvidence=fields,check=" ".join(reasons) or "모집 요강의 세부 자격을 확인하세요.")
        if re.search("심화전공|이중전공|융합전공",conditions+body) and not edu.majorTrack and status!="마감":
            card["needsTrack"] = True
        (general if shared or (college and not major) else direct).append(card)
    for card in direct:
        card["departmentMatch"] = True
    for card in general:
        card["departmentMatch"] = False
        if card["status"]=="확인 필요" and not card.get("estimate"):
            card["matchNote"] = "교내 공통 후보 · 학과 및 학년별 요건 확인 필요"
    def rank(card):
        return ({"접수 중":0,"접수 예정":1,"마감":4,"과거 이력":5}.get(card["status"],3)
                if not card.get("estimate") else 2,not card["departmentMatch"],
                (card.get("estimate") or {}).get("confidence")!="높음",
                -date.fromisoformat(card["history"][0]["date"]).toordinal())
    general = [c for c in general if c["status"]!="마감" or c.get("estimate")
               or c["id"].split("-")[0] in boards or wants_history(state.query)]
    # Restrict before the response cap so older valid rows are not crowded out.
    from .constraints import allowed
    filters = state.model_dump(exclude_none=True)
    modes = {"open":"접수 중","eligible":"접수 중","upcoming":"접수 예정"}
    period = modes.get(state.availability)
    matches = [c for c in direct+general if allowed(c,filters) and (not period or c["status"]==period)]
    return sorted(matches,key=rank)[:12]
