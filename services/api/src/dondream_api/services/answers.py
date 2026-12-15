"""Render only catalog facts. Model suggestions never supply decision text or links."""
import re
from .recommendations import candidates, compact, named_benefits, recommend_benefits

INFORMATION = {"overview", "eligibility", "benefit", "application", "documents", "compare", "clarify", "explain"}


def requested_sections(text):
    if re.search("말고|아니라", text):
        text = re.split("말고|아니라", text)[-1]
    term = compact(text)
    tests = {
        "compare": "비교|차이|둘다",
        "overview": "뭐야|무엇|뭔지|어떤제도|제도설명|무슨뜻|그거설명|그게어떤|쉽게설명|뭔가요|뭐예|뭐에요",
        "documents": "준비|서류|필요한것",
        "application": "신청방법|어떻게신청|가입방법|신청하려|신청절차|신청기간|신청기한|언제까지|어디서신청|신청링크|마감",
        "benefit": "얼마|금액|지원규모|환급률",
        "eligibility": "조건|신청대상|자격(?!증|시험)|판정|추천이유|신청가능|받을수있어|신청할수있|지원가능",
    }
    return [key for key, pattern in tests.items() if re.search(pattern, term)][:3]


def describe(row, sections):
    reason = " · ".join(r["text"] for r in row["reasons"])
    steps = row.get("guide", {}).get("steps") or "자세한 절차는 기관 안내를 확인하세요."
    if row["periodState"] == "closed":
        steps = "이 공고는 접수가 끝났어요. 다음 모집은 기관 공지에서 확인하세요."
    status = {"eligible": "입력 조건 충족", "needs_review": "추가 확인 필요", "ineligible": "현재 신청 어려움"}[row["status"]]
    fields = {
        "compare": f'{row["summary"]}\n{status} · {row["period"]["label"]}',
        "overview": row["summary"],
        "benefit": row["benefit"] + " · " + row["sourceNote"],
        "application": row["period"]["label"] + " · " + steps,
        "documents": "준비할 것 · " + (" / ".join(row["documents"]) or "기관 안내에서 확인해 주세요."),
        "eligibility": f"{status} · 판정 근거\n{reason}",
    }
    return row["name"] + "\n" + "\n".join(fields[key] for key in sections)


def answer_information(state, catalog, text, intent, profile):
    sections = requested_sections(text)
    if not sections:
        sections = [{"clarify": "overview", "explain": "eligibility"}.get(intent.action, intent.action)]
    by_id = {row["id"]: row for row in catalog}
    named = named_benefits(catalog, text)
    context = candidates(catalog, state.query)
    ids = [row["id"] for row in named]
    comparison = "compare" in sections
    # A product or program that was not named in the catalog must not inherit the last focus.
    unknown_subject = re.match(r"^(.+?)(?:은|는|이|가)?(?:뭐야|무엇|뭔가요|뭐예요|뭐에요)", compact(text))
    if (not ids and unknown_subject and not candidates(catalog, text)
            and not re.search("그|이거|저거|아까|제도|말고|준비|서류|뜻|조건|차이|혜택", unknown_subject[1])):
        return {"kind": "message", "state": state.model_dump(exclude_none=True),
                "message": "그 이름으로 등록된 제도가 없어요. 이름을 다시 알려 주시거나 정부24에서 확인해 보세요."}
    if not ids and re.search(r"첫\s*번째|첫번째|첫째|1번", text):
        ranked = recommend_benefits(profile, state.query, catalog=catalog, region_scope=state.regionScope,
                                    sort=state.sort, filters=state.filters.model_dump())
        ids = [row["id"] for row in ranked["results"][:1]]
    if not ids and re.search("아까|이전|그전", text):
        ids = next((prior.ids for prior in reversed(state.recentTurns or [])
                    if prior.ids and state.focusedBenefitId not in prior.ids and prior.ids != state.comparisonIds), [])
    subjects = candidates(catalog, text)
    if not ids and len(subjects) == 1 and not comparison and requested_sections(text):
        ids = [subjects[0]["id"]]
    if not ids and not comparison and state.focusedBenefitId in by_id and "둘" not in text:
        ids = [state.focusedBenefitId]
    if not ids and state.comparisonIds and (comparison or "둘" in text):
        ids = state.comparisonIds
    if not ids and len(context) == 1:
        ids = [context[0]["id"]]
    if comparison and not ids and len(context) == 2:
        ids = [row["id"] for row in context]
    if (not ids or comparison) and not (len(context) > 1 and re.search("그거|그게|그건|저거", text)):
        ids = list(dict.fromkeys([*ids, intent.benefitId, intent.secondBenefitId]))
    ids = [key for key in ids if key in by_id][:2]
    if not ids or (comparison and len(ids) < 2):
        names = " / ".join(row["name"] for row in context[:4])
        return {"kind": "message", "state": state.model_dump(exclude_none=True),
                "message": ("비교할 두 혜택" if comparison else "궁금한 혜택") + "의 이름을 알려주세요. " + names}

    if not state.queryConfirmed or not context or not set(ids).issubset({row["id"] for row in context}):
        state.filters = type(state.filters)()
        state.askedCount = 0
        state.query = " ".join(by_id[key]["name"] for key in ids)[:300]
        state.queryConfirmed = True
    state.focusedBenefitId = ids[0] if len(ids) == 1 else None
    state.comparisonIds = ids if len(ids) == 2 else None
    if "compare" in sections and "overview" in sections:
        sections.remove("overview")
    rephrase = state.lastIntent == "overview" and "overview" in sections
    state.lastIntent = sections[0]
    ranked = recommend_benefits(profile, state.query, catalog=catalog, region_scope=state.regionScope,
                                sort=state.sort, filters=state.filters.model_dump())
    known = {row["id"]: row for row in ranked["results"]}
    missing = [by_id[key] for key in ids if key not in known]
    if missing:
        known.update({row["id"]: row for row in recommend_benefits(
            profile, "", catalog=missing, region_scope=state.regionScope)["results"]})
    rows = [known[key] for key in ids]
    message = "\n\n".join(describe(row, sections) for row in rows)
    labels = {"overview": "제도 소개", "benefit": "지원 내용", "application": "신청 기간과 방법",
              "documents": "준비 서류", "eligibility": "내 조건 확인", "compare": "혜택 비교"}
    blocks = []
    for row in rows:
        for key in sections:
            lines = describe(row, [key]).splitlines()[1:]
            if key == "application":
                period = row["period"]["label"]
                steps = lines[0].removeprefix(period + " · ")
                lines = [period, *steps.split(" → ")]
            if key == "documents" and row["documents"]:
                lines = row["documents"]
            if key == "eligibility":
                lines = [lines[0], *(r["text"] for r in row["reasons"])]
            blocks.append({"type": key, "title": labels[key] + " · " + row["name"], "lines": lines})
    if rephrase and len(rows) == 1:
        message = rows[0]["name"] + "의 핵심은 " + rows[0]["benefit"] + "입니다.\n" + rows[0].get("guide", {}).get("steps", "")
        blocks = [{"type": "overview", "title": "한눈에 보기", "lines": message.splitlines()}]
    if len(ids) > 1 and re.search("동시|중복|둘 다|둘다", text):
        message += "\n\n중복 신청이나 수혜 가능 여부는 각 기관의 공고를 확인해 주세요."
        blocks.append({"type": "notice", "title": "중복 신청", "lines": [message.splitlines()[-1]]})
    return {"kind": "results", "blocks": blocks, "state": state.model_dump(exclude_none=True), "references": rows,
            "message": message, "recommendation": ranked}
