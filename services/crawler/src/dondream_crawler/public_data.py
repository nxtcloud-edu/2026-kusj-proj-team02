"""Only fixed official endpoints. No user profile or chat is sent to providers."""
from datetime import date, timedelta
import re
import xml.etree.ElementTree as ET

import httpx

GOV = "https://api.odcloud.kr/api/gov24/v3/"
LH = "https://apis.data.go.kr/B552555/lhLeaseNoticeInfo1/lhLeaseNoticeInfo1"
WELFARE = {
    "central": "https://apis.data.go.kr/B554287/NationalWelfareInformationsV001/NationalWelfare{}V001",
    "local": "https://apis.data.go.kr/B554287/LocalGovernmentWelfareInformations/LcgvWelfare{}",
}


def government(key, pages):
    def get(operation):
        response = httpx.get(GOV + operation, headers={"Authorization": "Infuser " + key},
                             params={"page": page, "perPage": 500, "returnType": "JSON"}, timeout=25)
        response.raise_for_status()
        return response.json()

    for page in range(1, pages + 1):
        data = get("serviceList")
        details = {row["서비스ID"]: row for row in get("serviceDetail")["data"]}
        for row in data["data"]:
            yield {**row, **details.get(row["서비스ID"], {})}
        if page * 500 >= int(data["totalCount"]):
            break


def welfare_xml(source, operation, params):
    response = httpx.get(WELFARE[source].format(operation), params=params, timeout=15)
    response.raise_for_status()
    root = ET.fromstring(response.content)
    for node in root.iter():
        node.tag = node.tag.split("}")[-1]
    if root.findtext(".//resultCode") not in ("0", "00", "0000", "200"):
        raise ValueError("welfare response error")
    return root


def fields(node):
    return {child.tag: (child.text or "").strip() for child in node if not len(child)}


def welfare(source, key, pages):
    cities = ("서울특별시", "세종특별자치시") if source == "local" else (None,)
    details_available = True
    for city in cities:
        size = 50 if city else 500
        for page in range(1, pages + 1):
            params = {"serviceKey": key, "pageNo": page, "numOfRows": size}
            params.update({"ctpvNm": city} if city else {"callTp": "L", "srchKeyCode": "001"})
            root = welfare_xml(source, "list", params)
            for node in root.iter("servList"):
                row = fields(node)
                if city and row.get("ctpvNm") != city:
                    continue
                if not details_available or not re.search("대학생|대학원|청년|학자금|장학|취업|취직|월세|교통비|자립|대중교통|창업|교육비",
                                 row.get("servNm", "") + row.get("servDgst", "")):
                    yield row
                    continue
                detail = {"serviceKey": key, "servId": row["servId"]}
                if not city:
                    detail["callTp"] = "D"
                try:
                    info = welfare_xml(source, "detailed", detail)
                except httpx.HTTPStatusError as exc:
                    if exc.response.status_code != 429:
                        raise
                    details_available = False
                    print(f"{source} 상세 조회 한도 도달. 목록만 갱신합니다.")
                    yield row
                    continue
                if info.findtext(".//servId") != row["servId"]:
                    raise ValueError("wrong welfare detail")
                body = info.find(".//wantedDtl")
                row.update(fields(body if body is not None else info))
                row["forms"] = " · ".join(n.findtext("servSeDetailNm") or n.findtext("wlfareInfoReldNm") or ""
                                         for n in info.iter("basfrmList"))
                yield row
            if page * size >= int(root.findtext(".//totalCount")):
                break


def housing(key, pages):
    today = date.today()
    for area in ("11", "36"):
        for page in range(1, pages + 1):
            response = httpx.get(LH, params={"ServiceKey": key, "PG_SZ": 100, "PAGE": page,
                                            "CNP_CD": area,
                                            "PAN_NT_ST_DT": (today - timedelta(days=60)).strftime("%Y.%m.%d"),
                                            "CLSG_DT": today.strftime("%Y.%m.%d")}, timeout=20)
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, list) or not any("dsList" in part for part in data):
                raise ValueError("LH response error")
            rows = next(part["dsList"] for part in data if "dsList" in part)
            yield from rows
            if not rows or page * 100 >= int(rows[0]["ALL_CNT"]):
                break
