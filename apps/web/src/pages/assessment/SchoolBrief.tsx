import type {ReactNode} from 'react';
import type {ChatTurn, Scholarship} from '../../domain/types';
import {group} from './scholarshipGroup';

export function SchoolBrief({turn,open,buttons}:{
  turn:ChatTurn; open:(item:Scholarship)=>void; buttons:(item:Scholarship)=>ReactNode;
}) {
  const cards=turn.scholarships ?? [];
  if (!cards.length) return null;
  const focused=cards.find(c=>c.id===turn.state.schoolFocus);
  const rows=focused ? [focused] : cards;
  const categories=[...new Set(rows.map(group))];
  return <div className="ku-brief">{categories.map(label=>{
    const items=rows.filter(c=>group(c)===label);
    const preview=items.map(c=><div className="ku-line" key={c.id}>
      <button className="ku-open" onClick={()=>open(c)}>
        <span className="goal-label">{c.category}</span>
        <strong>{c.name}</strong>
        <small>{c.estimate ? c.estimate.label+' 공지 예상 · 지난 '+c.estimate.count+'회 기준' : c.deadline ? c.deadline.replace('T',' ')+' 마감' : c.matchNote || c.reasons[0] || c.check}</small>
      </button>{buttons(c)}
    </div>);
    return ['접수 중 · 자격 확인','추가 확인','관련 대안','지난 모집','조건 불충족'].includes(label)
      ? <details key={label} className="result-fold"><summary>{label} · {items.length}개</summary>{preview}</details>
      : <section key={label}><p className="scope-summary">{label} · {items.length}개</p>{preview}</section>;
  })}</div>;
}
