"""Source-bound detail cards. No provider or programme names in presentation decisions."""
from hashlib import sha256
import re
from urllib.parse import urlsplit

from ..repositories.mysql import read_documents
from .followup import LABELS

COLUMNS={
    "eligibility": ("target","criteria","conditions","year","major","track","exceptions","manualChecks","check"),
    "selection": ("selection","criteria","conditions"),
    "quota": ("quota",), "amount": ("benefit",), "period": ("period","deadline","estimate"),
    "method": ("method","guide"), "documents": ("documents","forms"), "contact": ("contact",),
    "coverage": ("summary",), "examples": ("summary",), "overview": ("summary",),
    "factcheck": ("notice",), "compare": ("benefit","summary"),
}
PATTERNS={
    "eligibility":r"신청\s*대상|지원\s*(?:대상|자격)|선발\s*대상|[1-4]\s*학년\s*재학|이중전공생\s*불가|재학생|지원\s*구간|평균\s*평점|이수\s*학점|제외\s*대상",
    "selection":r"선발\s*(?:기준|순위|방법)|배점|면접|심사\s*(?:기준|항목)|평가\s*방법|우선\s*선발",
    "quota":r"(?:배정|선발|모집|정원|인원).{0,35}\d+\s*명|\d+\s*명\s*선발",
    "amount":r"(?:지원|장학|지급)\s*금액|\d[\d,]*\s*만?\s*원|등록금\s*전액",
    "period":r"(?:접수|신청|제출|모집)\s*(?:기간|기한|마감|일시)",
    "method":r"(?:접수|신청|제출)\s*(?:방법|절차|경로)|온라인\s*신청",
    "documents":r"(?:필수|제출|구비|신청)\s*서류|증명서|계획서|추천서|신청서",
    "contact":r"문의처|문의\s*[:：]|담당\s*부서|(?:0[2-6]\d?)-\d{3,4}-\d{4}",
    "coverage":r"대상\s*지역|이용\s*지역|적용\s*범위|전국에서",
    "examples":r"세부\s*유형|종목|예시",
    "factcheck":r"정정\s*공고|변경\s*사항|시행일",
}
TITLES={**LABELS,"overview":"제도 요약","compare":"주요 차이","examples":"유형 및 사례","eligibility":"신청 조건"}
TYPES={"eligibility":"requirements","amount":"amount","method":"steps","period":"timeline",
       "quota":"quota","examples":"variants","compare":"compare"}
GOALS={"benefit":"amount","application":"method","overview":"overview","documents":"documents",
       "eligibility":"eligibility","compare":"compare"}


def fields(state):
    keys=[k for k in state.get("detailNeeds",[]) if k in COLUMNS]
    goal=GOALS.get(state.get("lastIntent"))
    if goal=="compare":
        keys=["compare"]
    if not keys and goal and (state.get("programName") or state.get("focusedBenefitId") or
                              state.get("officialFocus") or state.get("schoolFocus") or goal=="compare"):
        keys=[goal]
    return list(dict.fromkeys(keys))[:4]


def clean(text):
    text=re.sub(r"[\w.+-]+@[\w.-]+|01[016789][- ]?\d{3,4}[- ]?\d{4}|\d{6}-[1-4]\d{6}|https?://\S+","",text)
    return " ".join(re.sub(r"[\x00-\x1f]"," ",text).split()).strip(" ·:-")


def excerpt(text,key,skip=()):
    pattern=PATTERNS.get(key)
    if not pattern:
        return ""
    for hit in re.finditer(pattern,text):
        start=max(text.rfind("\n",0,hit.start())+1,(text.rfind(". ",0,hit.start())+2 if ". " in text[:hit.start()] else 0),hit.start()-38)
        if "|" in text[max(0,hit.start()-85):hit.end()]:
            start=max(text.rfind("\n",0,hit.start())+1,hit.start()-115)
        elif key in ("selection","method","period","documents","contact") and hit.group(0) not in ("면접","배점"):
            start=hit.start()
        if hit.start()==0:
            start=0
        piece=clean(text[start:hit.end()+185])
        if "|" in piece and "\n" in text[hit.end():hit.end()+185]:
            piece=clean(text[start:text.find("\n",hit.end())])
        if key=="quota" and (re.search("지원0|저장|클릭|버튼|화면",piece) or not re.search(r"\d+\s*명",piece)):
            continue
        if len(piece)>7 and fingerprint(piece) not in skip:
            return piece
    return ""


def fingerprint(value):
    return sha256(value.encode()).hexdigest()[:20]


def attach(turn,records,sources,deep):
    state=turn["state"]
    keys=fields(state)
    if not keys or not records or turn.get("kind") not in ("message","results"):
        return
    urls={s["url"]:s["id"] for s in sources if s["id"] in records}
    state["researchOwners"]=[sha256(url.encode()).hexdigest() for url in urls]
    docs=read_documents(list(urls))
    stats={}
    skip=set(state.get("checkedPassages",[])) if deep else set()
    for doc in docs:
        if doc["owner_url"] not in urls:
            continue
        record=records[urls[doc["owner_url"]]]
        status=doc["status"]
        stats[status]=stats.get(status,0)+1
        if status=="excluded" or urlsplit(doc["url"]).scheme!="https":
            continue
        for key in keys:
            for page in doc["passages"]:
                text=page["text"]
                value=excerpt(text,key,skip)
                if page["location"] in COLUMNS[key] and page["method"]=="api" and not value:
                    value=clean(text[:235])
                if not value or fingerprint(value) in skip:
                    continue
                hit=dict(quote=value,location=page["location"],name=doc["name"],url=doc["url"],
                         method=page["method"],partial=status=="partial")
                found=record.setdefault("proof",{}).setdefault(key,[])
                if any(h["quote"]==value for h in found):
                    continue
                found.append(hit)
                found.sort(key=lambda h:(h["method"] in ("preview","ocr"),h["location"]=="본문"))
                del found[2 if deep else 1:]
                break
    turn["_documentStats"]=stats
    turn["_forms"]=[(urls[d["owner_url"]],d["name"],d["url"]) for d in docs
                 if d["owner_url"] in urls and d["status"] in ("read","partial") and d["url"]!=d["owner_url"]
                 and d["url"].startswith("https://") and re.search("신청서|추천서|계획서|양식|서식",d["name"])
                 and not re.search("개인정보|명단|합격|결과",d["name"])]


def values(record,key):
    for proof in record.get("proof",{}).get(key,[]):
        yield proof["quote"],proof
    if key=="period" and isinstance(record.get("period"),dict):
        period=record["period"]
        if period.get("start") and period.get("end"):
            yield period["start"]+" ~ "+period["end"],{}
        elif period.get("type")=="always":
            yield "상시",{}
    for col in COLUMNS[key]:
        data=record.get(col) or (record.get("extracts") or {}).get(col)
        if isinstance(data,dict):
            data=data.get("steps") or data.get("text")
        for entry in data if isinstance(data,list) else [data]:
            if isinstance(entry,str) and entry.strip() and entry.strip() not in ("해당없음","확인 필요","없음"):
                if key in ("selection","quota") and not re.search(PATTERNS[key],entry):
                    continue
                yield clean(entry[:260]),{}
    if key in PATTERNS and not record.get("proof",{}).get(key):
        value=excerpt(record.get("summary") or "",key)
        if value:
            yield value,{}


def build(turn,records,sources,deep,proof_links=None):
    stats=turn.pop("_documentStats",{})
    forms=turn.pop("_forms",[])
    state=turn["state"]
    keys=fields(state)
    if not keys or turn.get("kind") not in ("results","message") or turn.get("watchIds"):
        return
    by_id={src["id"]:src for src in sources}
    ordered=sorted(records.values(),key=lambda r:(
        not r.get("focused"),"정정" not in r.get("name",""),
        not any(h["method"] not in ("preview","ocr") for hits in r.get("proof",{}).values() for h in hits),
        not r.get("proof")))
    if any(r.get("focused") for r in ordered) and "compare" not in keys:
        ordered=[r for r in ordered if r["focused"]]
    cards=[]
    previous=set(state.get("checkedPassages",[])) if deep else set()
    seen=set()
    missing=[]
    for key in keys:
        items=[]
        label=TITLES[key]
        kind=TYPES.get(key,key)
        variants=next((r for r in ordered if r.get("variants")),None)
        if variants and key in ("amount","eligibility") and not deep:
            group=variants["variants"]
            label="지난 "+group["term"]+" "+("선발 조건" if key=="eligibility" else "지원 금액")+" 예시"
            kind="variants"
            for v in group["items"]:
                items.append(dict(label=v["name"],value=v["benefit" if key=="amount" else key],
                                  sourceIds=[variants["id"]],status="history"))
        def confidence(r):
            hits=r.get("proof",{}).get(key,[])
            if not hits:
                return 1
            if hits[0]["method"] in ("preview","ocr"):
                return 2
            if key=="selection" and re.search(r"면접|배점|평가항목|심사 항목",hits[0]["quote"]):
                return -1
            return 0
        ranked=sorted(ordered,key=confidence)
        for row in ranked:
            if items and confidence(row)==2:
                continue
            if kind=="variants" and variants and key in ("amount","eligibility") and not deep:
                break
            if key=="method" and (row.get("periodState")=="closed" or row.get("status") in ("마감","과거 이력")):
                continue
            if key=="period" and row.get("estimate") and row["estimate"].get("start"):
                items.append(dict(label=row["name"],value="모집 예상 · "+str(row["estimate"]["start"]),
                                  sourceIds=[row["id"]],status="review"))
            if key=="eligibility":
                for reason in row.get("reasons") or []:
                    if isinstance(reason,dict) and reason.get("text"):
                        items.append(dict(label=row["name"],value=reason["text"],sourceIds=[row["id"]],
                                          status={"pass":"met","fail":"unmet"}.get(reason.get("tone"),"review")))
            for value,proof in values(row,key):
                if re.search("확인해 주세요|원문 확인|추가 확인 필요|확인하세요",value) and len(value)<42:
                    continue
                token=fingerprint(value)
                if not value or token in previous or token in seen:
                    continue
                seen.add(token)
                status="history" if row.get("status") in ("마감","과거 이력") else "source"
                if row.get("periodState")=="closed" or row.get("status")=="모집 예상":
                    status="history"
                if proof.get("method") in ("ocr","preview"):
                    status="review"
                item=dict(label=row["name"],value=value,sourceIds=[row["id"]],status=status)
                if proof:
                    item.update(location=proof["location"],document=proof["name"],url=proof.get("url") or proof_links[id(proof)],method=proof["method"])
                items.append(item)
                if key in ("compare","overview","examples") or proof or len(items)>=4:
                    break
            if len(items)>=(1 if key=="overview" else 3):
                break
        if key in ("quota","selection") and key in state.get("unresolved",[]):
            label+=" · 참고 자료"
            for item in items:
                if item["status"]=="source":
                    item["status"]="review"
        if key=="documents":
            for sid,name,link in forms:
                if any(r["id"]==sid for r in ordered) and len(items)<6 and not any(i["value"]==name for i in items):
                    items.append(dict(label="공식 양식",value=name,status="source",sourceIds=[sid],url=link,document=name,location="양식"))
            items.sort(key=lambda item:item.get("location")!="양식")
            for source in ordered:
                for file in source.get("attachments",[]):
                    if len(items)>=5 or any(i["value"]==file for i in items) or not re.search(r"신청서|서식|양식|계획서|추천서",file):
                        continue
                    if re.search(r"개인정보|명단|합격|결과",file):
                        continue
                    items.append(dict(label="공식 공고 첨부 양식",value=file,status="source",sourceIds=[source["id"]]))
        if key=="method" and len(items)==1 and " → " in items[0]["value"]:
            items=[{**items[0],"value":step} for step in items[0]["value"].split(" → ") if step]
        if items:
            for item in items:
                item.setdefault("url",by_id[item["sourceIds"][0]]["url"])
            if key=="period" and all(i["value"].startswith("모집 예상") for i in items):
                kind="forecast"
            cards.append(dict(type=kind,label=label,items=items[:5],lines=[i["label"]+" · "+i["value"] for i in items[:5]]))
        elif key in PATTERNS:
            missing.append(key)
    research=turn.get("research")
    if research is not None:
        confirmed={k for row in ordered for k,hits in row.get("proof",{}).items()
                   if any(h["method"] not in ("ocr","preview") for h in hits) and row.get("status")!="마감"
                   and k not in ("quota","selection","factcheck")}
        unresolved=list(dict.fromkeys([k for k in state.get("unresolved",[]) if k not in confirmed]+missing))[:4]
        state["unresolved"]=unresolved
        state["checkedPassages"]=sorted(previous|seen)[:24]
        research.update(missing=[LABELS[k] for k in unresolved],documents=stats,
                        coverage="partial" if cards and unresolved else "complete" if cards else "missing",
                        canResearchMore=bool(unresolved and not deep and not state.get("outsideRegion") and
                                             state.get("queryConfirmed")))
    turn["components"]=cards+[c for c in turn.get("components",[]) if c["type"]=="topic"]

def writing_records(turn, records, deep):
    """Keep figures from different selection rounds out of each other's citations."""
    keys = fields(turn["state"])
    if not keys or not set(keys) <= {"quota", "selection"}:
        return list(records.values())
    selected = {}
    for block in turn.get("components", []):
        for item in block.get("items", []):
            if item.get("method") in ("preview", "ocr") or not item.get("location"):
                continue
            sid = item["sourceIds"][0]
            original = records[sid]
            matching = [(key, hit) for key in keys for hit in original.get("proof", {}).get(key, [])
                        if hit["quote"] == item["value"] and hit["method"] not in ("preview", "ocr")]
            if not matching:
                continue
            row = selected.setdefault(sid, {k: original[k] for k in ("id","name","status","periodState") if k in original})
            for key, hit in matching:
                row.setdefault("proof", {})[key] = [hit]
            break
    covered = {key for row in selected.values() for key in row["proof"]}
    if covered == set(keys) or (deep and covered):
        return list(selected.values())
    return list(records.values())
