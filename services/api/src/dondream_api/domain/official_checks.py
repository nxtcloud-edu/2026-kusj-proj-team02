"""Partial, non-conclusive checks of reviewed Gov24 targets, 2026-12-13."""
from .eligibility import compare

STUDENT = {"field": "studentStatus", "op": "eq", "value": "enrolled", "label": "재학"}
SCHOLAR = (STUDENT, {"field": "citizenship", "op": "eq", "value": "KR", "label": "대한민국 국적"})


def age(low, high):
    return ({"field": "age", "op": "between", "value": [low, high], "label": f"{low}~{high}세"},)


# Apply only to the exact service and reviewed requirement. Never infer residency or employment.
CHECKS = {
    "134200000011": ("대한민국 국적 소지자로서 사업 참여대학의 인문사회계열 학과(부) 재학생", SCHOLAR),
    "B55252900018": ("대한민국 국적 소지자로서 사업 참여대학의 예술 및 체육계열 학과(부) 재학생", SCHOLAR),
    "149200005006": ("15세 이상 34세 이하 미취업 청년", age(15, 34)),
    "149200005023": ("만 34세이하 청년", ({"field": "age", "op": "lte", "value": 34, "label": "만 34세 이하"},)),
    "301000000129": ("대학교 재학생", (STUDENT,)),
    "303000000325": ("성동구에 주민등록된 19~29세", age(19, 29)),
    "305000000288": ("만 19~39세 동대문구", age(19, 39)),
    "311000000131": ("만19세이상 만 39세 이하", age(19, 39)),
    "314000000267": ("양천구 거주 미취업 청년(19~39세)", age(19, 39)),
    "318000000413": ("연령: 19~39세 청년", age(19, 39)),
    "318000000431": ("이사한 만 19~39세", age(19, 39)),
    "320000000124": ("만 19~39세 관악구", age(19, 39)),
}


def precheck(code, target, profile):
    if code not in CHECKS or not profile:
        return None
    evidence, rules = CHECKS[code]
    if evidence not in target:
        return None
    labels = {None: "확인 필요", True: "일치", False: "불일치"}
    return " · ".join(f'{rule["label"]} {labels[compare(profile.get(rule["field"]), rule)]}' for rule in rules)
