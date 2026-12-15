"""Retrieval regression, loopback DB and deterministic model double only."""
import re
import runpy
from pathlib import Path

ask = runpy.run_path(str(Path(__file__).with_name("check-v8-local.py")))["ask"]
cases = [
    ("교환학생|해외교환|해외 파견|미래에셋|교환 장학생|교환학생 비용", "교환학생", "미래에셋"),
    ("어학연수|해외 연수", "해외연수", "EMPTY"),
    ("국가근로|이공계|미래로|청년창업농|성적우수|특별장학금|프로그램장학금|인문100년|국가장학금|면학", "장학금", "@"),
    ("노트북|맥북|아이패드|전자기기","전자기기","Apple"),
    ("소프트웨어","교육","Office"),
    ("월세|서울 월세|세종 월세|주거|자취","주거","월세|주거"),
    ("교통비|K-패스|통학비|서울 교통비","교통비","교통|패스"),
    ("생활비|근로|생활비 장학금|근로 장학금|국가근로 장학금","장학금","근로|청년창업농"),
    ("자격증|자격증 응시료","취업","응시료|자격"),
    ("토익|어학시험","어학시험",None),
    ("현장실습|학점인턴","현장실습","실습|인턴"),
    ("취업","취업","취업"),
    ("해외 인턴|글로벌 인턴","해외 인턴",None),
    ("창업 지원|스타트업","창업 지원","EMPTY"),
    ("공모전","공모전","공모전|경진"),
    ("학부연구생","연구 지원",None),
    ("건강검진","건강","검진"),
    ("문화|문화 혜택","문화","문화"),
    ("항공권|해외 항공권|국내 항공권|여행경비|유럽 항공권|여행 경비|미국 항공권","기타","EMPTY"),
]
errors=[]
total=hits=ranked=0
for variants,topic,expected in cases:
    for word in variants.split("|"):
        for suffix in [" 지원", " 알려줘", " 궁금해", " 혜택 있어?", " 찾아줘"]:
            q=word+suffix
            t=ask(q,{"explore":"school"},[])
            total+=1
            rows=(t.get("scholarships") or [])+(t.get("official") or [])+(t.get("recommendation") or {}).get("results",[])
            names=[c["name"] for c in rows[:5]]
            valid=bool(t.get("generated")) and t["state"].get("activeTopicId")==topic
            if topic!="전자기기" and any("Apple" in n for n in names):
                valid=False
            if expected=="EMPTY":
                valid=valid and not names
            elif expected:
                ranked+=1
                target=("미래로" if word=="면학" else word) if expected=="@" else expected
                hit=any(re.search(target,n) for n in names)
                hits+=int(hit)
                valid=valid and hit
            if not valid:
                errors.append((q,t.get("subject"),names[:1]))
print("discovery",total,"top5",hits,ranked,"errors",len(errors),errors[:30],flush=True)

for word in ["해외교환","교환학생","미래에셋","해외 파견","교환 장학생"]:
    for change in ["노트북 할인","K-패스","서울 월세","소프트웨어 할인"]:
        state={"explore":"school"}
        history=[]
        for q in (word+" 지원", "일본으로 가고 싶어",change,"아까 교환학생 다시 보여줘","다음 모집 관심에 추가"):
            t=ask(q,state,history)
            assert t.get("generated"), q
            state=t["state"]
            history.append(dict(user=q,assistant=t["message"]))
            if q==change:
                assert state["activeTopicId"]!="교환학생" and not state.get("destination"),q
            if q.startswith("아까"):
                assert state.get("destination")=="일본" and t.get("programs") and t.get("topicRelation")=="resume",q
        assert t.get("watchIds")==["mirae-exchange"], q
print("20 exchange journeys passed")
for refusal in ("정부에서 찾아보지 마", "정부는 제외", "정부 지원은 원하지 않아", "지역도 찾지 말아줘"):
    t=ask(refusal,state,[])
    assert t["state"]["explore"]=="school" and not t.get("watchIds")
assert ask("정부에서도 지원해?",state,[])["state"]["explore"]=="public"
assert total==300 and not errors
