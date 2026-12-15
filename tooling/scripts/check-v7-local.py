"""Synthetic prompts only. Use with the local Gemini bridge (8010) or stub (8011)."""
import json
import math
import sys
import time
from urllib.request import Request, urlopen

cases = [
    ["소득 분위 제약 없이 성적만 높은 학생이 받을 수 있는 장학금 있어?", "이공계 우수 장학금도 있다던데", "지금 신청은 불가능하지?"],
    ["국가근로", "언제까지야?"],
    ["전액 장학금 찾아줘", "첫 번째 준비 서류"],
    ["미래로 장학금", "그게 뭐야?"],
    ["우리 학교 장학금", "성적우수장학금도 알려줘"],
    ["K-패스가 뭐야?", "판정 근거 말고 그게 뭔지 설명해줘"],
    ["전자기기를 좀 싸게 사고 싶어", "통학비도 부담돼"],
]
times = []
errors = 0
port = "8011" if "--stub" in sys.argv else "8010"
for i, case in enumerate(cases):
    state = {"explore": "school" if i < 5 else "public"}
    history = []
    for message in case:
        if port == "8010" and times:
            time.sleep(4)
        start = time.monotonic()
        payload = dict(state=state, message=message, history=history)
        req = Request(f"http://127.0.0.1:{port}/api/chat", json.dumps(payload).encode(),
                      {"content-type": "application/json"})
        with urlopen(req, timeout=23) as res:
            turn = json.load(res)
        times.append(time.monotonic() - start)
        print(round(times[-1], 2), message, turn.get("failure") or turn["message"][:100], flush=True)
        if not turn.get("generated"):
            errors += 1
            continue
        assert turn["message"] == "\n\n".join(p["text"] for p in turn["paragraphs"])
        assert {k for p in turn["paragraphs"] for k in p["sourceIds"]} == {s["id"] for s in turn["sources"]}
        state = turn["state"]
        history.append(dict(user=message, assistant=turn["message"]))
times.sort()
print("errors", errors, "p50/p95", *(round(times[math.ceil(len(times)*q)-1], 2) for q in (.5, .95)))
sys.exit(bool(errors))
