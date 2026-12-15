import { NotificationPanel } from './NotificationPanel';
import { useEffect, useState } from 'react';
import type { Scholarship } from '../../domain/types';
import { watchScholarships } from '../../shared/api/client';
import { Panel } from '../../shared/ui/Panel';
import { ScholarshipList, ScholarshipDetail } from './ScholarshipCards';

import '../../styles/campus.css';

const legacy:Record<string,string> = {'ku-274491':'stem-one', 'ku-269645':'stem-two', 'ku-258178':'stem-two','ku-222601':'stem-two','ku-222471':'stem-two'};
const STORE = 'dondream.ku.v1';
type Watch = { ids: string[]; tags: string[]; seen: string[] };
const blank: Watch = { ids: [], tags: [], seen: [] };
function loadWatch(): Watch {
  try {
    const value = JSON.parse(localStorage.getItem(STORE) || 'null');
    if (value && Object.keys(blank).every(k => Array.isArray(value[k]) && value[k].every((v: unknown) => typeof v === 'string')))
      return {ids:[...new Set<string>(value.ids.map((id:string)=>legacy[id] ?? id))],tags:value.tags,seen:value.seen};
  } catch { /* No persistent storage in some browsers. */ }
  return blank;
}
export const toggle = (values: string[], key: string) => values.includes(key) ? values.filter(x => x !== key) : [...values, key];

function getNotices(cards:Scholarship[],watch:Watch,now:number) {
  const matches = cards.filter(c => watch.tags.some(t => c.category === t || c.tags.includes(t)));
  const noticeRows = cards.flatMap(c=>{
    const rows: {key:string; label:string; target:Scholarship}[] = [];
    if (watch.ids.includes(c.id)) {
      if (c.related && cards.some(x=>x.id==='national' && x.status==='접수 중')) {
        const national=cards.find(x=>x.id==='national')!;
        rows.push({key:'linked/'+c.id+':'+c.changed,label:'미래로장학금 준비 · 지난 선발에 필요했던 국가장학금 접수 중',target:national});
      }
      if(c.estimate && Date.parse(c.estimate.start+"T00:00:00+09:00")-now <= 30*86400000
          && Date.parse(c.estimate.end+"T23:59:59+09:00")>=now) {
        rows.push({key:'forecast/'+c.id+':'+c.estimate.start,label:c.name+' · '+c.estimate.label+' 공지 예상 · 일정 미확정',target:c});
      }
      for(const e of c.events.filter(e=>!e.estimated && !c.related)){
        const remaining = Date.parse(e.at+':00+09:00') - now;
        if (remaining>0 && remaining<=7*86400000) rows.push({key:'due/'+c.id+':'+e.at,label:'마감 임박 · '+e.title+' '+e.at.replace('T',' '),target:c});
      }
    }
    if (watch.ids.includes(c.id) || matches.includes(c)) rows.push({key:c.id+':'+c.changed,label:(watch.ids.includes(c.id)?(c.series?'새 회차 또는 공고 변경':'관심 공고 업데이트'):'관심 조건에 맞는 공고')+' · '+c.name,target:c});
    return rows;
  });
  return noticeRows.filter(row=>!watch.seen.includes(row.key));
}

export function useCampus(enabled: boolean, reset: () => void, resume?: (name:string)=>void) {
  const [watch, setWatch] = useState(loadWatch);
  const [stored, setStored] = useState(true);
  const [cards, setCards] = useState<Scholarship[]>([]);
  const [failure, setFailure] = useState(false);
  const [detail, setDetail] = useState<Scholarship>();
  const [tab, setTab] = useState<'관심' | '알림'>();
  const [filter,setFilter] = useState('전체');
  const [toast,setToast] = useState<{text:string;prior?:Watch}>();
  useEffect(()=>{
    if (!toast) return;
    const timer = setTimeout(()=>setToast(undefined),6000);
    return ()=>clearTimeout(timer);
  },[toast]);
  useEffect(()=>{
    if (enabled && (watch.ids.length || watch.tags.length)) {
      try { localStorage.setItem(STORE, JSON.stringify(watch)); } catch { /* session only */ }
    }
  },[enabled,watch]);
  const [now,setNow] = useState(Date.now);
  const [refresh, setRefresh] = useState(0);
  function save(next: Watch) {
    setWatch(next);
    try {
      if (!next.ids.length && !next.tags.length) localStorage.removeItem(STORE);
      else localStorage.setItem(STORE, JSON.stringify(next));
      setStored(true);
    } catch { setStored(false); }
  }
  useEffect(() => {
    if (!enabled) return;
    let active = true;
    const update = () => {
      if (document.hidden) return;
      watchScholarships([...new Set(['national','mirae', ...watch.ids])], watch.tags)
        .then(r => {
          if (active && r) { setNow(Date.now()); setCards(r.items); setFailure(false); }
          else if (active) setFailure(true);
        }).catch(() => { if (active) setFailure(true); });
    };
    update();
    const interval = setInterval(update, 15 * 60 * 1000);
    document.addEventListener('visibilitychange', update);
    return () => { active = false; clearInterval(interval); document.removeEventListener('visibilitychange', update); };
  }, [enabled, watch.ids, watch.tags, refresh]);

  const saved = cards.filter(c => watch.ids.includes(c.id));
  function register(items: Scholarship[], remove=false) {
    const fresh = items.filter(c=>!watch.ids.includes(c.id));
    if (!remove && !fresh.length) { setToast({text:'이미 관심에 등록된 장학금이에요.'}); return; }
    if (!remove && fresh.length + watch.ids.length > 50) {setToast({text:'이 기기에는 최대 50개까지 저장할 수 있어요.'});return;}
    const ids = remove ? watch.ids.filter(id=>id!==items[0].id) : [...watch.ids,...fresh.map(c=>c.id)];
    const seen = watch.seen.filter(v=>!items.some(c=>v.startsWith(c.id+':')));
    save({...watch,ids,seen:remove ? seen : [...seen,...items.map(c=>c.id+':'+c.changed)]});
    setCards(prev=>[...items,...prev.filter(x=>!items.some(c=>c.id===x.id))]);
    setToast({text:remove ? '관심에서 해제했어요.' : fresh[0].name+' 관심 등록 완료 · 알림에서 소식을 확인하세요.',prior:watch});
  }
  const notices = getNotices(cards,watch,now);
  const buttons = (c: Scholarship) => {
    const liked = watch.ids.includes(c.id);
    return <button type="button" className="ku-save" aria-label={c.name+(liked?' 관심 등록됨 · 해제':' 관심 등록')} aria-pressed={liked}
      onClick={()=>register([c],liked)}><span aria-hidden="true">{liked?'♥':'♡'}</span>{liked?'관심 등록됨':'관심 등록'}</button>;
  };
  const list = (items:Scholarship[], onFocus?:(id:string)=>void) => <ScholarshipList items={items} buttons={buttons}
    grouped={!!onFocus} open={c=>{onFocus?.(c.id);setDetail(c);}}/>;
  const nav = <div className="ku-nav">
    <button onClick={()=>{setToast(undefined);setTab('관심');setFilter('전체');}}>관심 <b>{watch.ids.length}</b></button>
    <button onClick={()=>{setToast(undefined);setTab('알림');}}>알림 {notices.length>0 && <b>{notices.length}</b>}</button>
  </div>;
  const feedback = toast && <div className="ku-toast" role="status">
    <span>{stored ? toast.text : '기기 저장을 사용할 수 없어 이번 탭에서만 유지돼요.'}</span>
    {toast.prior && <button onClick={()=>{save(toast.prior!);setToast(undefined);}}>실행 취소</button>}
  </div>;
  const shown = saved.filter(c=>filter==='전체'||(filter==='접수 중')===(c.status==='접수 중'));
  const preview = saved.find(c=>c.estimate) ?? saved[0];
  const panel = detail ? <Panel title="장학 공고" onClose={()=>setDetail(undefined)}>
    <ScholarshipDetail detail={detail} buttons={buttons}/>{feedback}
    {resume && watch.ids.includes(detail.id) && <button type="button" className="chat-secondary" onClick={()=>{
      setTab(undefined);setDetail(undefined);resume(detail.name);
    }}>이 장학금 다시 상담하기</button>}
  </Panel> : tab && <Panel key={tab} title={tab} onClose={()=>setTab(undefined)}>
    <div className="panel-scroll ku-panel">{nav}
      {failure && <button className="chat-secondary" onClick={()=>setRefresh(n=>n+1)}>공고 새로고침 다시 시도</button>}
      {tab==='관심' ? <>
        <h3>관심 장학금</h3>
        <div className="ku-chips">{['전체','접수 중','모집 대기'].map(t=><button key={t} aria-pressed={filter===t} onClick={()=>setFilter(t)}>{t}</button>)}</div>
        {!shown.length && <p>{saved.length?'이 분류의 장학금이 없어요.':'마음에 드는 장학금의 ♡를 누르면 다음 모집 소식도 확인할 수 있어요.'}</p>}
        {list(shown)}
        <h4>관심 분야</h4><p>선택한 분야의 공고를 알림에서 확인하세요.</p>
        <div className="ku-chips">{['전액','성적','근로','생활비','학과','사업단'].map(t=>
          <button key={t} aria-pressed={watch.tags.includes(t)} onClick={()=>{setToast(undefined);save({...watch,tags:toggle(watch.tags,t)});}}>{t}</button>)}</div>
        <p>이 브라우저에만 저장돼요. 공용 기기에서는 사용 후 기록을 지워 주세요.</p>
        <button className="chat-text-button" onClick={()=>{save(blank);setTab(undefined);setToast(undefined);reset();}}>이 기기 관심·알림·대화 모두 삭제</button>
      </> : <>
        <NotificationPanel notices={notices} preview={preview} onOpen={n=>{
          save({...watch,seen:[...watch.seen,n.key].slice(-500)});setToast(undefined);setDetail(n.target);
        }}/>
      </>}
    </div>{feedback}
  </Panel>;
  return {cards, savedIds:watch.ids, list, buttons, open:setDetail, register, nav, panel, failure, feedback:panel ? null : feedback};
}
