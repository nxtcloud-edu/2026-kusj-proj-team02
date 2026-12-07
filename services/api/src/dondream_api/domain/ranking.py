from datetime import date
from unicodedata import normalize

from ..core.config import Settings

STATUS_ORDER = {"eligible": 0, "needs_review": 1, "ineligible": 2}
QUALITY_FIELDS = ("rules", "officialUrl", "applyUrl", "documents", "verifiedAt", "summary")


def score_result(item: dict, similarity: float | None, today: date, config: Settings) -> dict:
    rules = len(item["rules"])
    # evaluate() puts the structured checks before period and manual-check reasons.
    tones = [reason["tone"] for reason in item["reasons"][:rules]]
    match = (tones.count("pass") + sum(t != "pending" for t in tones)) / (2 * rules) if rules else 0
    urgency = 0.0
    if item["periodState"] == "open" and item["period"].get("end"):
        remaining = (date.fromisoformat(item["period"]["end"]) - today).days
        urgency = max(0, 1 - remaining / config.urgency_days)
    age = (today - date.fromisoformat(item["verifiedAt"])).days
    freshness = max(0, 1 - age / config.freshness_days) if age >= 0 else 0
    quality = sum(bool(item.get(field)) for field in QUALITY_FIELDS) / len(QUALITY_FIELDS)
    factors = {
        "rules": (match, config.weight_rules),
        "deadline": (urgency, config.weight_deadline),
        "freshness": (freshness, config.weight_freshness),
        "completeness": (quality, config.weight_completeness),
    }
    if similarity is not None:
        factors["semantic"] = (similarity, config.weight_semantic)
    total_weight = sum(weight for _, weight in factors.values())
    breakdown = {key: round(value * weight * 100 / total_weight, 2) for key, (value, weight) in factors.items()}
    total = round(min(100, sum(breakdown.values())), 2)
    return {**item, "recommendationScore": total, "scoreBreakdown": breakdown}


def sort_key(item: dict, mode: str):
    deadline = item["period"].get("end", "9999-12-31") if item["periodState"] != "closed" else "9999-12-31"
    verified = -date.fromisoformat(item["verifiedAt"]).toordinal()
    primary = {"recommended": -item["recommendationScore"], "verified": verified, "deadline": deadline}[mode]
    return STATUS_ORDER[item["status"]], primary, deadline, verified, normalize("NFC", item["name"]), item["id"]
