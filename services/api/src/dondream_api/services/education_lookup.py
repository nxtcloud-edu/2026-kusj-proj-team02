"""Official university and major lookup through the Data.go.kr gateway."""
from functools import lru_cache
import re
import json
from pathlib import Path

import xml.etree.ElementTree as ET

import httpx

from ..core.config import get_settings

DIRECTORY = json.loads((Path(__file__).resolve().parents[5] / "database/seeds/departments.json").read_text())
MAJOR_URL = "https://apis.data.go.kr/B340014/SchoolMajorInfoService/getSchoolMajorInfo"
KOREA_UNIVERSITY_SEJONG_ID = "0000070"
KOREA_UNIVERSITY_SEJONG_API_NAME = "고려대학교(세종)"
ACTIVE_MAJOR_STATUSES = {"기존", "신설"}


class EducationLookupUnavailable(RuntimeError):
    pass


def _key(value: str) -> str:
    return re.sub(r"[^a-z0-9가-힣]", "", value.casefold())


def _fields(item: ET.Element) -> dict[str, str]:
    return {
        _key(child.tag.rsplit("}", 1)[-1]): (child.text or "").strip()
        for child in item
        if child.text and child.text.strip()
    }


def _first(fields: dict[str, str], aliases: tuple[str, ...]) -> str:
    for alias in aliases:
        value = fields.get(_key(alias))
        if value:
            return value
    return ""


def _fetch_items(url: str, params: dict[str, str]) -> list[ET.Element]:
    settings = get_settings()
    if not settings.data_go_kr_service_key:
        raise EducationLookupUnavailable("education service key is not configured")
    try:
        response = httpx.get(
            url,
            params={**params, "serviceKey": settings.data_go_kr_service_key},
            timeout=5.0,
            headers={"Accept": "application/xml"},
        )
        response.raise_for_status()
        root = ET.fromstring(response.content)
    except (httpx.HTTPError, ET.ParseError, ValueError) as exc:
        raise EducationLookupUnavailable("education service request failed") from exc

    code = next((node.text for node in root.iter() if _key(node.tag.rsplit("}", 1)[-1]) == "resultcode"), None)
    if code and code.strip() not in {"00", "0000", "INFO-00"}:
        raise EducationLookupUnavailable("education service returned an error")

    items = [node for node in root.iter() if _key(node.tag.rsplit("}", 1)[-1]) in {"item", "row"}]
    if items:
        return items
    count = next((node.text for node in root.iter() if _key(node.tag.rsplit("}", 1)[-1]) == "totalcount"), None)
    if count and count.strip() == "0":
        return []
    raise EducationLookupUnavailable("education service response format changed")


@lru_cache(maxsize=64)
def _major_catalog(survey_year: str) -> tuple[tuple[str, str], ...]:
    items = _fetch_items(MAJOR_URL, {
        "svyYr": survey_year,
        "schlId": KOREA_UNIVERSITY_SEJONG_ID,
        "schlKrnNm": KOREA_UNIVERSITY_SEJONG_API_NAME,
        "pageNo": "1",
        "numOfRows": "999",
    })
    id_aliases = (
        "kediMjrId", "schlMajorId", "majorId", "departmentId", "deptId",
        "majorCd", "deptCd", "majorCode", "deptCode",
    )
    name_aliases = (
        "korMjrNm",
        "majorName", "deptName", "departmentName", "majorNm", "deptNm", "departmentNm",
        "schlMajorName", "schlMajorNm", "majorKrnNm", "deptKrnNm", "sbjtNm", "sjDeptNm",
    )
    status_aliases = ("schlMjrStatNm", "majorStatus", "departmentStatus", "deptStatus")
    rows = []
    for item in items:
        fields = _fields(item)
        status = _first(fields, status_aliases)
        if status not in ACTIVE_MAJOR_STATUSES:
            continue
        name = _first(fields, name_aliases)
        if not name:
            name = next((value for key, value in fields.items()
                         if any(token in key for token in ("major", "dept", "hakgwa", "hakbu"))
                         and any("가" <= char <= "힣" for char in value)), "")
        if name:
            major_id = _first(fields, id_aliases) or name
            rows.append((major_id, name))
    if items and not rows:
        raise EducationLookupUnavailable("major fields were not present in the response")
    return tuple(dict.fromkeys(rows))


def search_majors(query: str) -> list[dict[str, str]]:
    settings = get_settings()
    needle = query.strip().casefold()
    try:
        catalog = _major_catalog(settings.data_go_kr_survey_year)
    except EducationLookupUnavailable:
        catalog = tuple((m["id"],m["name"]) for m in DIRECTORY["majors"])
    verified = {m["name"] for m in DIRECTORY["majors"]}
    if not any(needle in name.casefold() for _,name in catalog):
        catalog = tuple((m["id"],m["name"]) for m in DIRECTORY["majors"] if m["id"]==m["name"])
    return [
        {"id": major_id, "name": name}
        for major_id, name in catalog if name in verified
        if needle in name.casefold()
    ][:20]
