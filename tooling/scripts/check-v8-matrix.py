"""200 synthetic scenario checks. Run with loopback MySQL and stub mode on 8011."""
from collections import Counter
import importlib.util
from pathlib import Path
import sys

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("multi", Path(__file__).with_name("check-v8-local.py"))
multi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(multi)
counts = Counter()
errors = []


def turn(q, state=None, **options):
    return multi.ask(q, state or {"explore":"school"}, [], **options)


def check(group, q, result, passed):
    counts[group] += 1
    if not passed:
        errors.append((group,q,result.get("kind"),result.get("state",{}).get("activeTopicId")))


start = turn("이공계 우수 장학금")
stem = start["state"]
closed = turn("지금 신청은 불가능하지?",stem)["state"]
ids = ["stem-two","stem-one"]
for q, key in [("국가근로","work"),("청년창업농","farm"),("미래로","mirae"),
               ("이공계","stem-two"),("성적우수","merit")]:
    for suffix in [" 장학금"," 알려줘"," 지원 조건"," 공고"," 장학금은?"]:
        t = turn(q+suffix)
        check("discovery",q+suffix,t,key in t["state"].get("schoolIds",[]))

for q in ["노트북 할인","전자기기 할인","아이패드 할인","맥북 할인","통학비 지원","K-패스","서울 월세"]:
    other = turn(q,stem)
    for back in ["아까 장학금은 언제 다시 열려?", "이전 장학금 다시 보여줘", "아까 이공계는?", "장학금 상담 이어보기", "아까 장학금 준비물"]:
        t=turn(back,other["state"],**({"resumeTopicId":"장학금"} if "이어보기" in back else {}))
        check("return",q+" → "+back,t,other["state"].get("activeTopicId")!="장학금" and not other["state"].get("offer")
              and t.get("topicRelation")=="resume" and t["state"].get("schoolIds")==ids and not t.get("watchIds"))

for ref in ["그거","이거","그럼","둘 다"]:
    for suffix in [" 지금 가능해?"," 언제 마감이야?"," 신청 방법은?"," 준비 서류는?"," 어떤 조건이야?"]:
        t=turn(ref+suffix,stem)
        check("reference",ref+suffix,t,t["state"].get("schoolIds")==ids and t.get("generated") and not t.get("watchIds"))

merit=turn("소득 무관 성적 장학금")["state"]
for q in ["소득 조건 있어도 되니까 전액 위주로", "소득 조건은 빼고 전액 장학금", "소득 제한 괜찮아 전액 장학금", "소득 조건 제외하고 전액 위주"]:
    for suffix in [""," 알아봐"," 알려줘"]:
        t=turn(q+suffix,merit)
        prefs=t["state"].get("preferences",[])
        check("refine",q+suffix,t,"전액" in prefs and "소득 무관" not in prefs)
for q in ["생활비랑 교통비","교통비랑 생활비","생활비와 교통비 둘 다","생활비도 부족하고 교통비도 많이 들어"]:
    for suffix in [" 알려줘"," 궁금해"]:
        t=turn(q+suffix)
        check("compound",q+suffix,t,t.get("topicRelation")=="compound" and {v["id"] for v in t["state"]["topics"]}=={"교통비","생활비"})

for q in ["0학년","5학년","8학년","-1학년","1.5학년","백분위 101","백분위 -3","평점 6.0/4.5","백분위 2.2","학점 5.0/4.3"]:
    for suffix in ["","이야"]:
        t=turn(q+suffix,stem)
        check("invalid",q+suffix,t,t.get("kind")=="message" and t["state"]["profile"]==stem["profile"] and t["state"]["education"]==stem["education"])

for q in ["지금 신청 가능해?", "지난 공고", "두 유형 차이", "다음 모집", "지난번 마감일"]:
    for prefix in ["","그럼 ","그거 ","둘 다 "]:
        t=turn(prefix+q,stem)
        groups=t.get("resultGroups",{})
        check("deadline",prefix+q,t,groups.get("forecast")==["stem-two"] and groups.get("past")==["stem-one"]
              and not any(c.get("apply") for c in t.get("scholarships",[])))

for q in ["응 찾아줘","네","정부·지역도 찾아줘","보여줘","응"]:
    t=turn(q,closed)
    check("consent",q,t,t["state"]["explore"]=="public" and len(t.get("official",[]))==1 and t["official"][0].get("relatedSources"))
for q in ["아니요","학교 장학금만 볼게요","정부는 제외","찾지마","관심에 추가하지마"]:
    t=turn(q,closed)
    check("consent",q,t,t["state"]["explore"]=="school" and not t.get("watchIds"))
for q in ["관심에 추가","관심 등록해줘","응","좋아","첫 번째 관심 등록"]:
    t=turn(q,stem)
    check("consent",q,t,t.get("watchIds") and t["state"]["explore"]=="school")

for q in ["맥북 할인","전자기기 할인","K-패스","통학비 지원","노트북 할인"]:
    s=turn(q)["state"]
    for follow in ["준비 서류", "신청 방법", "어떤 제도야?", "그거 설명해줘"]:
        t=turn(follow,s)
        check("evidence",q+" "+follow,t,t.get("generated") and t.get("sources") and not t.get("evidence") and
              all(source["url"].startswith("https://") for source in t["sources"]))

for q in ["맥북 할인","전자기기 할인","K-패스","교통비 지원","노트북 할인"]:
    s=turn(q)["state"]
    for failure in ["모델 장애","갑자기 장애","장애 발생"]:
        t=turn(failure,s)
        check("recovery",q+" "+failure,t,t["kind"]=="fallback" and t["state"]==s and not t.get("watchIds"))

for q in ["항공권","해외 항공권","여행경비","국내 항공권","유럽 항공권"]:
    for suffix in [" 할인"," 혜택"]:
        t=turn(q+suffix,stem)
        check("unavailable",q+suffix,t,not t.get("scholarships") and not t.get("official")
              and not (t.get("recommendation") or {}).get("results") and not t.get("watchIds") and t.get("generated"))

print(sum(counts.values()),dict(counts),"failed",len(errors))
for error in errors[:25]:
    print(error)
assert sum(counts.values())==200 and not errors
