import type {ReactNode} from 'react';
import type {Scholarship} from '../../domain/types';

import {group} from './scholarshipGroup';

export function Status({card}: {card: Scholarship}) {
  return <span className="ku-status" data-state={group(card)}>{card.status === '마감' && card.estimate ? '지난 회차 마감' : group(card)}</span>;
}

type Props = {buttons:(c: Scholarship)=>ReactNode};
export function ScholarshipList({items,buttons,open,grouped}:Props & {items:Scholarship[];open:(c:Scholarship)=>void;grouped:boolean}) {
  const sections = grouped ? ['신청 가능','접수 중','접수 예정','접수 중 · 자격 확인','추가 확인','프로그램','다음 모집','관련 대안','확인 필요','지난 모집','조건 불충족'] : [''];
  return <>{sections.map(section=>{
    const rows = section ? items.filter(c=>group(c)===section) : items;
    if (!rows.length) return null;
    const cards = <>
      <div className="ku-list">{rows.map(c=><article key={c.id}>
        <div className="ku-line"><div><Status card={c}/> <small>{c.category}{c.resultGroup==="review" && " · 접수 중"}</small></div>{buttons(c)}</div>
        <button className="ku-open" onClick={()=>open(c)}>
          <strong>{c.name}</strong>
          {c.status==='접수 중' && c.deadline && <b>{c.deadline.replace('T',' ')} 마감</b>}
          {c.estimate ? <span>{c.estimate.label} 공지 예상 · 최근 3년 중 {c.estimate.count}회</span> : <span>{c.summary.slice(0,100)}{c.summary.length>100 && "…"}</span>}
          {c.related && <small>지난 선발에 필요했던 국가장학금 신청도 확인하세요.</small>}
          {!!c.additional?.length && <small>추가 모집 이력 있음 · 올해 일정 미정</small>}
          {c.matchNote && <small className="match-note">{c.matchNote} · {c.status}</small>}
          {c.reasons.map(r=><small key={r}>{r}</small>)}
          <b>{c.eligibility} · 상세 보기 →</b>
        </button>
      </article>)}</div>
    </>;
    return ['접수 중 · 자격 확인','추가 확인','관련 대안','지난 모집','조건 불충족'].includes(section)
      ? <details key={section} className="ku-group result-fold"><summary>{section} · {rows.length}개</summary>{cards}</details>
      : <section key={section} className="ku-group">{section && <h3>{section} <span>{rows.length}</span></h3>}{cards}</section>;
  })}</>;
}

export function ScholarshipDetail({detail,buttons}:Props & {detail:Scholarship}) {
  return (
    <div className="panel-scroll ku-panel"><Status card={detail}/><h3>{detail.name}</h3>
            {detail.deadline && <p>{detail.deadline.replace('T',' ')} 신청 마감</p>}
      <p>{detail.eligibility} · {detail.summary}</p>{detail.reasons.map(r => <p key={r}>{r}</p>)}
      <div className="ku-hint">{detail.check}</div>
      {detail.criteriaEvidence && <details className="result-fold">
        <summary>공고에서 확인한 문구</summary>
        {[...new Set(Object.values(detail.criteriaEvidence).map(v=>v.quote))].map(quote=><p key={quote}>{quote}</p>)}
      </details>}
      {detail.estimate && <><h4>{detail.estimate.label} 공지 예상</h4><p>반복 근거 {detail.estimate.confidence} · 최근 3년 중 {detail.estimate.count}회 · 예상 범위 {detail.estimate.start} ~ {detail.estimate.end.slice(5)}<br/>과거 공지일 기준이며 실제 신청 기간은 미정이에요.</p></>}
      {detail.events.filter(e=>e.at!==detail.deadline).map(e => <p key={e.url+e.at}>{e.title} · {e.at.replace('T', ' ')}</p>)}
      <h4>{detail.series ? "회차별 첫 공지" : "학교 공지 이력"}</h4>
      {detail.series && <ol className="rounds">{detail.history.slice(0,6).map(h=>
        <li key={h.url}><time>{h.date.slice(0,7).replace("-","년 ")}월</time><span>{h.title.match(/제\s*\d+기/)?.[0] ?? "모집"}</span></li>)}</ol>}
      {detail.additional?.map(h=><a key={h.url} href={h.url} target="_blank" rel="noreferrer">추가 모집 이력 · {h.date} ↗</a>)}
      {detail.history.map(h => <a key={h.url} href={h.url} target="_blank" rel="noreferrer">{h.date} · {h.title} ↗</a>)}
      {detail.files.length > 0 && <><h4>{detail.status === '접수 중' ? '첨부 자료' : '지난 공고·참고 자료'}</h4>
        {detail.files.map(f => <a key={f.url} href={f.url} target="_blank" rel="noreferrer">↓ {f.name}</a>)}</>}
      {detail.category!=='프로그램' && <a href={detail.contact ? 'tel:15992000' : 'tel:0448601033'}>{detail.contact ?? '일반 장학 문의 · 학생생활지원팀 044-860-1033'}</a>}
      {detail.apply && <a href={detail.apply} target="_blank" rel="noreferrer">공식 신청 사이트 ↗</a>}
      {buttons(detail)}
    </div>
  );
}
