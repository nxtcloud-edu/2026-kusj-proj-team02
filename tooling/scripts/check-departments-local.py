"""Audit the reviewed campus directory against loopback MySQL and the full local chat contract."""
import os
from pathlib import Path
import runpy
import sys
from datetime import datetime, timedelta

from fastapi.testclient import TestClient

root = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/"services/api/src"))
os.environ.update(LOCAL_AI_MODE="stub",WEB_SEARCH_ENABLED="false",AWS_EC2_METADATA_DISABLED="true")
client = TestClient(runpy.run_path(str(root/"tooling/local-api.py"))["app"])
from dondream_api.services import search, scholarships
from dondream_api.repositories.mysql import connection
from dondream_api.domain.conversation import ChatState

goal = "우리 학교에서 내 학과와 심화전공 및 내 학년에 맞는 지원금, 혜택들을 모두 알고싶어"
def send(q, state):
    response = client.post("/api/chat", json={"message":q,"state":state})
    response.raise_for_status()
    turn = response.json()
    assert turn.get("generated"),(q,turn.get("failure"))
    return turn

with connection() as db, db.cursor() as cur:
    cur.execute("SELECT board, status, succeeded FROM department_sync")
    checked = {r["board"] for r in cur.fetchall() if r["status"]=="ok" and r["succeeded"] and
               r["succeeded"]>=datetime.now(scholarships.KST).replace(tzinfo=None)-timedelta(days=2)}
    cur.execute("""SELECT board,count(*) n,count(f.notice_id) extracted FROM scholarship_notices n
               LEFT JOIN notice_facts f ON f.notice_id=n.id AND f.source_hash=COALESCE(n.version_hash,n.digest)
               WHERE posted BETWEEN CURRENT_DATE - INTERVAL 365 DAY AND CURRENT_DATE GROUP BY board""")
    totals = [r for r in cur.fetchall() if r["board"] in search.DEPARTMENT_BOARDS]
    print("boards",len(checked),"notices",sum(r["n"] for r in totals),"facts",sum(r["extracted"] for r in totals))
    missing = set(search.DEPARTMENT_BOARDS)-checked
    print("unavailable",sorted(missing))

count = 0
data = scholarships.catalog()
for major in search.DIRECTORY["majors"]:
    name = major["name"]
    boards = search.boards_for({"majorName":name})
    assert boards,name
    for year in range(1,5):
        edu = dict(majorName=name,yearLevel=year,majorTrack="심화전공")
        results = scholarships.recommend(goal,ChatState(education=edu),data=data)
        assert len({r["id"] for r in results})==len(results)
        assert all(r["category"] not in ("국가","교외") for r in results),name
        count += 1
    turn = send(goal,{"explore":"school","education":dict(majorName=name,yearLevel=3,majorTrack="심화전공")})
    assert turn["state"]["education"]["majorId"]==major["id"],name
    assert turn["searchSummary"]["departmentBoard"]==(boards <= checked),(name,boards,turn["searchSummary"])
    assert set(turn["state"]["schoolIds"])=={key for ids in turn["resultGroups"].values() for key in ids}
    if name=="인공지능사이버보안학과":
        assert {"secu173-267486","secu173-268620"}.issubset(turn["resultGroups"]["past"])
        limited = send("지금 신청 가능한 것만",turn["state"])
        assert not any(c["status"]!="접수 중" for c in limited.get("scholarships",[]))
        assert "secu173-267486" not in [c["id"] for c in send(goal,{"explore":"school","education":
             dict(majorName=name,yearLevel=3,majorTrack="이중전공",additionalMajor="약학과")})["scholarships"]]
print(count,"major/year cases",len(search.DIRECTORY["majors"]),"chat cases")
assert not missing and all(r["n"]==r["extracted"] for r in totals)
