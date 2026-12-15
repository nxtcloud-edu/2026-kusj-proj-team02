"""Run synthetic multi-turn sessions on loopback. --live explicitly uses Gemini."""
import json
import os
import sys
import time
from urllib.request import Request, urlopen

CASES = [
 ("장학금", "이공계 우수 장학금도 있다던데", "지금 신청은 불가능하지?"),
 ("장학금", "이공계 우수 장학금", "노트북 할인 있어?", "아까 장학금은 언제 다시 열려?"),
 ("교통비", "우리 학교 장학금", "통학비가 너무 많이 나와"),
 ("전자기기", "국가근로", "노트북을 좀 저렴하게 사고 싶어"),
 ("장학금", "소득 무관 성적 장학금", "그냥 소득 조건 있어도 되니까 전액 장학금 위주로 찾아줘"),
 ("장학금", "성적우수장학금", "추천이 꼭 필요해?"),
 ("장학금", "이공계 우수 장학금", "정부·지역으로도 찾아줘"),
 ("장학금", "이공계 우수 장학금", "정부는 제외"),
 ("장학금", "국가근로", "언제까지야?"),
 ("장학금", "미래로 장학금", "지난 공지는 언제였어?"),
 ("전자기기", "대학생 신분으로 전자기기를 구매하기가 부담되는데 구매 지원금이나 할인 혜택을 받을 수 있는게 있어?", "준비물"),
 ("전자기기", "맥북 할인 있어?", "신청 방법"),
 ("전자기기", "아이패드 할인", "그거 어떤 제도야?"),
 ("교통비", "K-패스가 뭐야?", "판정 근거 말고 그게 뭔지 설명해줘"),
 ("교통비", "서울 교통비", "서울 말고 세종으로 바꿔줘"),
 ("장학금", "이공계 장학금", "정부 말고 학교만"),
 ("장학금", "이공계 우수 장학금", "5학년"),
 ("장학금", "이공계 우수 장학금", "백분위 101"),
 ("장학금", "이공계 우수 장학금", "두 유형의 차이가 뭐야?"),
 ("장학금", "국가근로", "신청 준비물은?"),
 ("장학금", "장학금", "소득 분위가 뭐야?"),
 ("교통비", "전자기기 할인", "K-패스 신청 방법은?"),
 ("주거", "우리 학교 장학금", "서울 월세 지원도 궁금해"),
 ("장학금", "국가근로", "노트북 할인", "교통비 지원", "아까 장학금 다시 보여줘"),
 ("장학금", "이공계 장학금", "첫 번째 준비 서류"),
 ("장학금", "장학금", "소득 구간이 무슨 뜻이야?"),
 ("장학금", "성적 장학금", "이공계 우수 장학금도 있던데"),
 ("장학금", "청년창업농장학금", "지금도 신청 가능해?"),
 ("장학금", "이공계 우수장학금", "관심에 추가하지마"),
 ("장학금", "국가근로", "교통비랑 생활비 둘 다 궁금해", "아까 장학금 다시 보여줘"),
]


def ask(q, state, history, live=False, **opts):
    payload = dict(message=q,state=state,history=history[-6:],**opts)
    port = 8010 if live else 8011
    req = Request(f"http://127.0.0.1:{port}/api/chat",json.dumps(payload).encode(),
                  {"content-type":"application/json"})
    with urlopen(req,timeout=24) as res:
        return json.load(res)


if __name__ == "__main__":
    live = "--live" in sys.argv
    errors, times, web_times = [], [], []
    for i,(topic,*questions) in enumerate(CASES,1):
        if len(sys.argv)>1 and sys.argv[-1][0].isdigit() and i not in map(int,sys.argv[-1].split(",")):
            continue
        state, history = {"explore":"school"}, []
        try:
            for q in questions:
                if live and times:
                    time.sleep(float(os.environ.get("LIVE_PAUSE_SECONDS", "4")))
                start=time.monotonic()
                t=ask(q,state,history,live)
                times.append(time.monotonic()-start)
                if t.get("searchStatus") in ("ok","empty","unavailable"):
                    web_times.append(times[-1])
                assert t.get("generated"), t.get("failure")
                assert not t.get("watchIds")
                state=t["state"]
                assert len(state.get("topics",[]))<=6
                assert {s["id"] for s in t["sources"]}=={k for p in t["paragraphs"] for k in p["sourceIds"]}
                history.append(dict(user=q,assistant=t["message"]))
            assert state.get("activeTopicId")==topic, state.get("activeTopicId")
            if i in (1,2):
                assert set(state.get("schoolIds",[]))=={"stem-one","stem-two"}
            if i==7:
                assert state["explore"]=="public" and len(t["official"])==1
            print(i,"ok",t["message"][:72],flush=True)
        except Exception as exc:
            print(i,"failed",q,str(exc)[:90],flush=True)
            errors.append(i)
            if live and str(exc)=="provider" and errors[-3:]==[i-2,i-1,i]:
                print("stopped after repeated errors",flush=True)
                break
    print("failures",errors,"turns",len(times),"p50",round(sorted(times)[len(times)//2],2))
    if web_times:
        print("web turns",len(web_times),"p95", round(sorted(web_times)[int((len(web_times)-1)*.95)],2))
    sys.exit(bool(errors))
