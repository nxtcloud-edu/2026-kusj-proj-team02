"""December 2026 KU data regression. Run against tooling/local-api.py in stub mode."""
import json
import os
import runpy
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "services/api/src"))
os.environ["LOCAL_AI_MODE"] = "stub"
bridge = runpy.run_path(str(root / "tooling/local-api.py"))
from dondream_api.domain.conversation import ChatRequest
from urllib.request import Request, urlopen


def ask(message, state=None):
    payload = {"message": message, "state": state or {"explore": "school"}}
    request = Request("http://127.0.0.1:8011/api/chat", json.dumps(payload).encode(),
                      {"content-type": "application/json"})
    with urlopen(request, timeout=15) as response:
        result = json.load(response)
    assert result["generated"] and result["paragraphs"] and "blocks" not in result, message
    return result


def resolver_notes(message, state):
    # Exact wording checks cover the rule engine's internal notes only.
    return bridge["conversation"].chat(ChatRequest(message=message, state=state))["message"]


merit = ask("소득 분위 제약 없이 성적만 높은 학생이 받을 수 있는 장학금 있어?")
assert merit["state"]["preferences"] == ["소득 무관", "성적"]
stem = ask("이공계 우수 장학금도 있다던데", merit["state"])
assert stem["state"]["schoolIds"] == ["stem-two", "stem-one"]
assert stem["state"]["offer"] == "watch"
closed = ask("지금 신청은 불가능하지?", stem["state"])
assert closed["state"]["offer"] == "public" and {c["deadline"][:10] for c in closed["scholarships"]} == {"2026-05-27", "2026-11-25"}
assert not any(t.get("official") or t.get("recommendation") for t in (merit, stem, closed))
assert not any(c.get("apply") for c in closed["scholarships"])
assert len(stem["scholarships"][0]["history"]) == 4 and not stem["scholarships"][1].get("estimate")
count = 3
for question, wanted in [
    ("우리 학교 장학금", "mirae"), ("현재 학교 장학금", "merit"),
    ("등록금 전액", "farm"), ("생활비", "work"), ("성적", "merit"),
    ("교내 장학금", "mirae"), ("학과·사업단", "semi"), ("국가근로", "work"),
    ("학교 장학금 중 근로", "work"), ("미래로", "mirae"), ("국가우수장학금", "stem-two"),
    ("청년창업농", "farm"), ("특별장학금", "special"), ("반도체", "winter"),
    ("마이크로디그리", "micro"), ("인문100년", "humanities"), ("성적우수", "merit"),
]:
    result = ask(question)
    cards = result["scholarships"]
    assert wanted in result["state"]["schoolIds"], question
    if question in ("우리 학교 장학금", "현재 학교 장학금"):
        assert all(card["category"]=="교내" for card in cards), question
    if any(c["status"] == "접수 중" for c in cards):
        assert cards[0]["status"] == "접수 중", question
    count += 1
for question, phrase in [
    ("첫 번째 준비 서류", "학업계획서"), ("두 번째 준비 서류", "이메일"),
    ("둘의 차이는?", "직전 학기"), ("둘 비교", "총평균"), ("그거 지금도 가능해?", "끝났어요"),
    ("지난 공지일", "2025-04-15"), ("작년에는 언제 모집했어?", "2025-04-15"),
    ("다음은 언제야?", "미확정"), ("일시지원형은?", "한 학기 지원"), ("2년형은?", "2년 지원"),
    ("첫 번째 자격", "40%"), ("둘 다 신청 가능?", "끝났어요"), ("문의 전화", "044-860"),
    ("다음 모집", "2027-04-15"), ("이거 무슨 장학금이야?", "87점"),
    ("3학년인데?", "3학년"), ("초과학기야", "정규 수업연한"), ("평점 3.8/4.5", "충족해요"),
    ("학점 3.5/4.3", "3.3점"), ("백분위 85", "87점"), ("세번째는?", "순번"),
]:
    result = ask(question, stem["state"])
    assert phrase in resolver_notes(question, stem["state"]) and not result.get("official"), (question,result["message"][:120])
    count += 1
for question in ["5학년", "8학년", "0학년", "-1학년", "1.5학년", "백분위 101", "백분위 -1", "백분위 2.2",
                 "평점 3.8", "평점 4.6/4.5", "학점 4.4/4.3", "백분위 몰라"]:
    response = ask(question, stem["state"])
    assert response["kind"] == "message" and response["state"]["schoolIds"] == stem["state"]["schoolIds"], question
    count += 1
for question in ["관심에 추가", "관심 등록해줘", "응", "좋아", "첫 번째 관심 등록"]:
    response = ask(question, stem["state"])
    assert response.get("watchIds") and response["state"]["explore"] == "school", question
    count += 1
for question in ["아니요","학교 장학금만 볼게요","정부는 제외","찾지마","관심에 추가하지마"]:
    response = ask(question,closed["state"])
    assert not response.get("watchIds") and response["state"]["explore"] == "school", question
    count += 1
for question in ["응 찾아줘","네","정부·지역도 찾아줘","보여줘","응"]:
    response = ask(question,closed["state"])
    assert response["state"]["explore"] == "public" and not response.get("watchIds"),question
    assert response["state"]["preferences"] == [*merit["state"]["preferences"], "이공계"]
    assert response["official"] and "이공계" in response["official"][0]["name"]+response["official"][0].get("summary","")
    count += 1
print(count, "local counseling cases passed")
