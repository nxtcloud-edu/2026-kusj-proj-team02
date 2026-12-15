"""December 2026 public KU excerpts. Only query a local DB, never AWS or Gemini."""
from pathlib import Path
import os
import runpy
import sys

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/"services/api/src"))
os.environ["LOCAL_AI_MODE"]="stub"
runpy.run_path(str(root/"tooling/local-api.py"))

from dondream_api.repositories.mysql import read_documents
from dondream_api.repositories.scholarships import load
from dondream_api.services.details import excerpt

checks=[
    ("ku-273831","quota","35명"),
    ("ku-273831","method","한국장학재단"),
    ("ku-271607","period","8월 12일"),
    ("ku-273624","selection","50점"),
    ("ku-275105","method","KUPID"),
    ("ku-275105","period","12월 7일"),
    ("ku-274491","eligibility","3 학년"),
    ("pubs151-273024","eligibility","이중전공생 불가"),
    ("ku-273296","method","포탈"),
    ("gchina-273268","period","10월 15"),
    ("ku-275105","quota","자유전공학부행정실"),
    ("ku-275105","quota","1명"),
]
_,notices=load()
fail=[]
for slug,key,want in checks:
    owner=notices[slug]["url"]
    docs=read_documents([owner])
    found=any(want in excerpt(page["text"],key) for d in docs for page in d["passages"]
              if page["method"]!="ocr" and (d["url"]==owner or key=="quota"))
    if not found:
        fail.append((slug,key,want))
print(f"Local evidence: {len(checks)-len(fail)}/{len(checks)}")
if fail:
    raise SystemExit(str(fail))
