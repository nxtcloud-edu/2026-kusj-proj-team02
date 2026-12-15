import {DetailCards} from './DetailCards';
import type {ChatState,ChatTurn,TopicId} from '../../domain/types';

type Navigation = {state:ChatState; busy:boolean; resume:(id:TopicId)=>void};

export function TopicNav({state,busy,resume}:Navigation) {
  const topics = state.topics ?? [];
  if (topics.length<2) return null;
  return <nav className="topic-nav" aria-label="최근 상담">
    <span>최근 상담</span>
    {topics.map(({id})=><button key={id} type="button" disabled={busy} aria-pressed={id===state.activeTopicId}
      onClick={()=>resume(id)}>{id}</button>)}
  </nav>;
}

export function AnswerDetails({turn,state,busy,resume}:Navigation & {turn:ChatTurn}) {
  return <>
    {!turn.state.programName && !!turn.searchConstraints?.length && <p className="scope-summary">{turn.searchConstraints.join(' · ')}</p>}
    {turn.searchSummary?.departmentCoverage && <p className="scope-summary">{turn.searchSummary.departmentCoverage}</p>}
    {!turn.research && turn.searchStatus==='unavailable' && <p className="scope-summary">공식 웹 검색이 지연돼 저장된 자료만 확인했어요.</p>}
    {!turn.state.programName && !turn.scholarships?.length && !turn.searchSummary?.needsMajor && turn.resultGroups && turn.kind==='results' && !turn.watchIds?.length &&
      <p className="scope-summary">{[
        ...Object.entries({open:'신청 가능',upcoming:'접수 예정',review:'접수 중 · 자격 확인',unverified:'추가 확인',forecast:'다음 모집 예상',alternative:'관련 대안',past:'지난 모집',excluded:'조건 불충족'})
          .flatMap(([key,label])=>turn.resultGroups?.[key]?.length ? [label+' '+turn.resultGroups[key].length+'건'] : []),
        ...(turn.searchSummary?.web ? ['공식 웹 '+turn.searchSummary.web+'건'] : [])
      ].join(' · ') || '확인한 범위에서 일치하는 결과가 없어요.'}</p>}
    {turn.official?.filter(item=>item.relatedSources?.length && item.notice).map(item=>
      <p key={item.id} className="chat-muted">{item.notice}</p>)}
    <DetailCards turn={turn}/>
    {turn.components?.filter(c=>!c.items?.length).map(({type,label,lines})=>{
      const topic = state.topics?.find(t=>t.id===label)?.id;
      const List = type==='steps' ? 'ol':'ul';
      return <section key={type} className="answer-detail" aria-label={label}>
        <strong>{label}</strong>
        {type==='compare' ? <div className="comparison-cards">{lines.map((line,i)=>{
          const [name,...facts] = line.split(' · ');
          return <article key={i}><strong>{name}</strong>{facts.map((fact,j)=><p key={j}>{fact}</p>)}</article>;
        })}</div> : <List>{lines.map((line,i)=><li key={i}>{line}</li>)}</List>}
        {type==='topic' && topic && topic!==state.activeTopicId &&
          <button className="chat-text-button" disabled={busy} onClick={()=>resume(topic)}>{label} 상담 이어보기 →</button>}
      </section>;
    })}
    {!!turn.evidence?.length && <details className="answer-detail">
      <summary>함께 확인한 공식 원문 {turn.evidence.length}건</summary>
      {turn.evidence.map(item=><a className="source-link" key={item.url} href={item.url} target="_blank" rel="noopener noreferrer">
        {item.name} ↗ · {item.checked} 기준</a>)}
    </details>}
  </>;
}
