from datetime import date
from typing import Any

UNKNOWN = (None, "", "unknown")


def compare(actual: Any, rule: dict[str, Any]) -> bool | None:
    if actual in UNKNOWN or actual in ("가", "나", "다", "라", "마"):
        return None
    operation, expected = rule["op"], rule["value"]
    if operation == "eq":
        return actual == expected
    if operation == "oneOf":
        return actual in expected
    if operation == "gte":
        return float(actual) >= float(expected)
    if operation == "lte":
        return float(actual) <= float(expected)
    if operation == "between":
        return float(expected[0]) <= float(actual) <= float(expected[1])
    raise ValueError(f"unsupported operator: {operation}")


def period_state(period: dict[str, Any], today: date | None = None) -> str:
    if period.get("type") == "always":
        return "open"
    stamp = (today or date.today()).isoformat()
    if stamp < period["start"]:
        return "upcoming"
    if stamp > period["end"]:
        return "closed"
    return "open"


def evaluate(benefit: dict[str, Any], profile: dict[str, Any], today: date | None = None) -> dict[str, Any]:
    checks = [{"label": "새 학자금 지원구간 기준" if rule["field"] == "incomeBracket"
               and profile.get("incomeBracket") in ("가", "나", "다", "라", "마") else rule["label"],
               "passed": compare(profile.get(rule["field"]), rule)} for rule in benefit["rules"]]
    period = period_state(benefit["period"], today)
    failed = any(check["passed"] is False for check in checks)
    pending = not checks or any(check["passed"] is None for check in checks)
    status = "ineligible" if failed or period == "closed" else "needs_review" if pending or benefit.get("manualChecks") or period == "upcoming" else "eligible"
    reasons = []
    for check in checks:
        tone = "pass" if check["passed"] is True else "fail" if check["passed"] is False else "pending"
        suffix = "조건 충족" if tone == "pass" else "조건 불충족" if tone == "fail" else "정보 확인 필요"
        reasons.append({"tone": tone, "text": f"{check['label']} {suffix}"})
    if not checks:
        reasons.append({"tone": "pending", "text": "등록된 판정 기준 확인 필요"})
    if period == "upcoming":
        reasons.append({"tone": "pending", "text": "신청 기간 시작 전"})
    if period == "closed":
        reasons.append({"tone": "fail", "text": "현재 공고의 신청 기간 종료"})
    for text in benefit.get("manualChecks", []):
        reasons.append({"tone": "pending", "text": text})
    return {**benefit, "status": status, "periodState": period, "reasons": reasons}
