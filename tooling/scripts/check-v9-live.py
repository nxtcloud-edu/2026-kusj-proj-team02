"""Explicit real-provider smoke test. Synthetic questions only, loopback transport."""
import json
import math
import statistics
import time
from urllib.request import Request, urlopen
import sys

questions = [
    "교환학생 파견 프로그램과 관련 장학금이 있어?", "해외교환 장학생 선발 시기는?", "교환학생 비용이 걱정돼",
    "해외 인턴을 하고 싶어", "어학연수 지원금이 궁금해", "연구비 지원을 찾아줘", "교내 공모전이 있어?",
    "창업 지원 프로그램은?", "학부연구생 지원", "멘토링 프로그램을 찾고 있어",
    "이공계 우수 장학금", "국가근로 신청 절차", "미래로 장학금", "청년창업농장학금", "우리 학교 장학금",
    "국가장학금이 뭐야?", "교외 장학금", "등록금 전액 장학금", "성적 장학금", "학과 장학금",
    "노트북 할인 있어?", "아이패드 구입이 부담돼", "전자기기 구매 지원금", "K-패스가 뭐야?",
    "서울 교통비", "세종 통학비", "서울 월세 지원", "자격증 응시료", "생활비 장학금", "인문100년 장학금",
]
if __name__ == "__main__":
    if "--live" not in sys.argv:
        raise SystemExit("Requires --live and local Gemini server")
    durations, web, first, final, consecutive = [], [], 0, 0, 0
    for i, question in enumerate(questions,1):
        if i>1:
            time.sleep(4)
        payload = dict(message=question,state={"explore":"school"})
        req = Request("http://127.0.0.1:8010/api/chat",json.dumps(payload).encode(),
                      {"Content-Type":"application/json","Accept":"application/x-ndjson"})
        start=time.monotonic()
        with urlopen(req,timeout=24) as res:
            events=[json.loads(line) for line in res]
        elapsed=time.monotonic()-start
        durations.append(elapsed)
        turn=events[-1].get("turn",{})
        rewritten=any(e.get("stage")=="rewrite" for e in events)
        ok=bool(turn.get("generated")) and {r["id"] for r in turn.get("sources",[])}=={k for p in turn["paragraphs"] for k in p["sourceIds"]}
        if i<=3:
            ok=ok and "mirae-exchange" in turn.get("state",{}).get("schoolIds",[]) and bool(turn.get("programs"))
        if turn.get("searchStatus") in ("ok","empty","unavailable"):
            web.append(elapsed)
        final+=int(ok)
        first+=int(ok and not rewritten)
        print(i,turn.get("subject"),turn.get("failure") or events[-1].get("error") or ("ok" if ok else "failed"),round(elapsed,2),rewritten,flush=True)
        if turn.get("failure")=="rate_limit":
            raise SystemExit("provider rate limit, stopped")
        consecutive = 0 if ok or turn.get("failure")=="invalid_response" else consecutive+1
        if consecutive>=3:
            raise SystemExit("stopped after three consecutive service failures")
    print("first draft",first,"validated",final,"total",len(durations),"median",round(statistics.median(durations),2),
          "web p95",round(sorted(web)[math.ceil(len(web)*.95)-1],2) if web else None)
    sys.exit(int(final/len(durations)<.95))
