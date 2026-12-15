"""V10 release cases. Isolated model double, real loopback DB, no cloud clients."""
import os
from collections import Counter
from pathlib import Path
import runpy
import sys
from unittest.mock import patch
from fastapi.testclient import TestClient

os.environ.update(LOCAL_AI_MODE="stub", WEB_SEARCH_ENABLED="false",AWS_EC2_METADATA_DISABLED="true")
root = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/"services/api/src"))
client = TestClient(runpy.run_path(str(root/"tooling/local-api.py"))["app"])
from dondream_api.services import counseling, ai_explanation, official_search, scholarships
from dondream_api.domain.conversation import ChatState

counts, errors = Counter(), []
def check(label, case, ok):
    counts[label]+=1
    if not ok:
        errors.append((label,case))

def ask(q, state=None, **edu):
    t=client.post("/api/chat",json={"message":q,"state":state or {"explore":"school","education":edu}}).json()
    assert t.get("generated"),(q,t.get("failure"))
    return t

def names(t):
    return " ".join(c["name"] for c in (t.get("scholarships") or [])+(t.get("official") or [])+
                   (t.get("recommendation") or {}).get("results",[])+(t.get("references") or []))

for word,expected in [("교환학생","미래에셋"),("해외교환","미래에셋"),("맥북","Apple"),("K-패스","K-패스"),("이공계 장학금","이공계")]:
    for suffix in [" 궁금해"," 알려줘"," 보여줘"," 추천해줘"," 찾아줘"]:
        t=ask(word+suffix)
        check("subject",word+suffix,expected in names(t) and "파기" not in names(t))

for major in ["환경시스템공학과","컴퓨터융합소프트웨어학과","전자정보공학과","글로벌경영전공",""]:
    for year in range(1,5):
        t=ask("우리 학교에서 내 학과와 심화전공 및 내 학년에 맞는 지원금, 혜택들을 모두 알고싶어",majorName=major,yearLevel=year,majorTrack="심화전공")
        check("personal",(major,year),not any(s in names(t) for s in ("학교 밖 교육","CPTA","포항시장학회"))
              and ("환경시스템공학과" in names(t))==(major=="환경시스템공학과")
              and t["state"]["education"]["yearLevel"]==year)

for prefix in ["소득 무관","소득 분위 상관없이","소득 제한 없이","소득 분위 제약 없이"]:
    for suffix in ["성적 장학금","전액 장학금","근로 장학금","생활비 장학금","학과 장학금"]:
        t=ask(prefix+" "+suffix)
        check("criteria",prefix+suffix,not t.get("resultGroups",{}).get("open") and
              all(c.get("matchNote") for c in t.get("scholarships") or []))

for topic in ["이공계 장학금","해외연수","교환학생","학교 장학금","국가근로"]:
    for suffix in [" 지금 신청 가능한 것만"," 신청 가능한 것만 찾아줘"," 지금 지원 가능한 것만"," 지금 접수 중인 것만"]:
        t=ask(topic+suffix)
        permitted={"open","review"} if "접수" in suffix else {"open"}
        check("period",topic+suffix,t["state"].get("availability") in ("eligible","open") and
              set(t.get("resultGroups",{}))<=permitted)

for word,other,bad in [("K-패스","교통비","K-패스"),("애플","삼성","Apple"),("맥북","삼성","Apple"),("Apple","삼성","Apple")]:
    for op in [" 말고 "," 제외하고 "," 대신 "," 빼고 "," 말고 다른 "]:
        x=ask(word+op+other+" 알려줘")
        t=ask("서류는?",x["state"])
        check("exclude",word+op+other,bad not in names(t)+names(x) and bool(t["state"].get("excludedTerms")))

s=ask("이공계 장학금")["state"]
for pronoun in ["그거","그러면","그 장학금","그 공고"]:
    for suffix in [" 지금 가능해?"," 언제 마감이야?"," 준비 서류는?"," 신청 방법은?"," 조건은?"]:
        t=ask(pronoun+suffix,s)
        check("follow",pronoun+suffix,t["state"]["schoolIds"]==s["schoolIds"] and not t.get("watchIds"))

for word in ["해외연수","교환학생","현장실습"]:
    for q in ["아까 학교로 돌아가자","학교만 다시","학교에서만","교내로 다시","우리 학교만"]:
        s=ask("정부·지역도 찾아줘",ask(word)["state"])["state"]
        t=ask(q,s)
        check("resume",word+q,s["explore"]=="public" and t["state"]["explore"]=="school" and t["subject"]==word)

for first,second in [("교환학생","해외연수"),("교환학생","멘토링"),("교환학생","현장실습")]:
    for join in [" 같이"," 각각"," 둘 다"," 함께"," 비교"]:
        t=ask(first+"과 "+second+join+" 찾아줘")
        check("compound",second+join,t.get("secondaryTopic")==second and t.get("subject")==first)

for y in [-1,0,5,6,7,10,20,30,99,100,999,1000,2000,2026,9999]:
    res=client.post("/api/chat",json={"state":{"education":{"yearLevel":y}},"message":"장학금"})
    check("input",y,res.status_code==422)

for topic in ["해외연수","면접비","응시료","노트북","월세"]:
    for status in ["disabled","unavailable","empty"]:
        with patch("dondream_api.services.discovery.lookup",return_value=(status,[])):
            t=ask("우리 학교에서 "+topic+" 지원해?")
        check("empty",topic+status,t["searchStatus"]==status and "학교 밖 교육" not in names(t)
              and t["state"]["explore"]=="school")

for n in range(1,6):
    a,b=f"A{n}장학금",f"B{n}장학금"
    records={"s1":dict(name=a,status="마감",benefit="10만 원"),"s2":dict(name=b,status="접수 중",benefit="50만 원")}
    for claim in ["은 접수 중이에요.","은 50만 원을 지원해요.","은 2026년 12월 20일에 마감해요."]:
        try:
            counseling.validate(dict(paragraphs=[dict(text=a+claim,sourceIds=["s1","s2"])]),records,None)
            rejected=False
        except ValueError:
            rejected=True
        check("citation",a+claim,rejected)
print(sum(counts.values()),dict(counts),"failed",len(errors),errors[:30])
assert sum(counts.values())==200 and not errors
