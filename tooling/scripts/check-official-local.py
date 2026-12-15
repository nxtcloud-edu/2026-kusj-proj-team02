"""Thirty public-catalog turns against the local stub API and populated loopback DB."""
import httpx

profile = {"age": 23, "studentStatus": "enrolled", "citizenship": "KR"}
queries = ["서울 청년 자격증 응시료 지원", "세종 응시료", "서울 행복주택", "청년 일경험", "서울 건강검진",
           "인문100년장학금", "예술체육비전장학금", "서울 행정체험단", "서울 중개보수", "서울 취업교육"]
with httpx.Client(base_url="http://127.0.0.1:8011", trust_env=False) as client:
    for query in queries:
        state = {"profile": profile}
        for i, text in enumerate([query, "첫 번째 신청 방법", "준비 서류"]):
            turn = client.post("/api/chat", json={"message": text, "state": state}).raise_for_status().json()
            state = turn["state"]
            assert state["profile"] == profile and not turn["recommendation"]["saved"]
            assert turn.get("official"), query
            if i == 0:
                first = turn["official"][0]
                assert first["url"].startswith("https://")
                assert not ("세종" in query and any(c.get("area") == "서울" for c in turn["official"]))
            else:
                assert state["officialFocus"] == first["id"] and first["name"] in turn["message"]
                assert turn["blocks"][0]["type"] == ("application" if i == 1 else "documents")
        print(query, first["name"])
