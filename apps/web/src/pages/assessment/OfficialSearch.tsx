import type { OfficialCard, ChatTurn } from '../../domain/types';

const providers = { bokjiro: '복지로', local: '복지로 지자체', gov24: '정부24', youth: '온통청년', lh: 'LH' };
const fields = [['target', '지원 대상'], ['criteria', '선정 기준'], ['benefit', '지원 내용'], ['method', '신청 방법'],
  ['documents', '준비 서류'], ['forms', '관련 서식'], ['notice', '공고 상태']] as const;

export function OfficialCards({ cards }: { cards?: OfficialCard[] }) {
  if (!cards?.length) return null;
  return <>{['upcoming','review','unverified'].map(group=>
    <OfficialSection key={group} cards={cards.filter(c=>(c.resultGroup ?? 'unverified')===group)}
      label={group==='upcoming'?'접수 예정':group==='review'?'접수 중 · 자격 확인':'추가 확인'} />)}</>;
}
function OfficialSection({cards,label}:{cards:OfficialCard[];label:string}) {
  if (!cards?.length) return null;
  return <details className="official-cards result-fold">
    <summary>{label} · 공식 공고 {cards.length}개</summary>
    {cards.map(item => <details key={item.url}>
      <summary>
        <strong>{item.name}</strong>
        <span>{item.area && item.area + ' · '}{providers[item.source ?? 'gov24']} · {item.provider}</span>
        {item.check && <span className="official-check">{item.check} · 나머지 조건 확인 필요</span>}
        <span>{item.period || '접수 기간 확인 필요'}</span>
      </summary>
      {item.summary && <p>{item.summary}</p>}
      {fields.some(([key])=>item[key]) && <details className="official-fields">
      <summary>자격 · 지원 내용 · 준비 서류</summary>
      <dl>{fields.map(([key, label]) => item[key] && <div key={key}><dt>{label}</dt><dd>{item[key]}</dd></div>)}</dl></details>}
      <a className="source-link" href={item.url} target="_blank" rel="noopener noreferrer">공식 안내 및 신청 경로 ↗</a>
      {item.relatedSources?.map(source=><a className="source-link" key={source.url} href={source.url} rel="noopener noreferrer" target="_blank">{source.name} · 관련 원문 ↗</a>)}
      <small>{item.checked} 수집 · 최신 접수 여부는 원문을 확인하세요.</small>
    </details>)}
  </details>;
}

export function ProgramSources({turn}:{turn:ChatTurn}) {
  return <section className="program-sources">
    <h2>{turn.state.programName} · 공식 자료</h2>
    {turn.evidence?.map(item=><a className="source-link" key={item.url}
      href={item.url} target="_blank" rel="noopener noreferrer">
      <strong>{item.name} ↗</strong><small>{item.checked} 기준</small>
    </a>)}
    <OfficialCards cards={turn.official}/>
    {!turn.evidence?.length && !turn.official?.length && <p>확인한 공식 자료가 없어요.</p>}
  </section>;
}
