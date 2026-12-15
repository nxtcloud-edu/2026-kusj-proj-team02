import { useState, type MouseEvent } from 'react';
import type { OfficialCard, ConversationProfile, EvaluatedBenefit, RecommendResponse, RegionScope } from '../../domain/types';
import { TransitEstimate } from './TransitEstimate';
import { OfficialCards } from './OfficialSearch';
import { Panel } from '../../shared/ui/Panel';
import { compareBenefits } from '../../domain/benefits/sort';

const labels = { eligible: '지원 가능', needs_review: '확인 필요', ineligible: '지원 어려움' };
const scoreLabels: Record<string, string> = { rules: '조건 충족', deadline: '마감', freshness: '정보 최신성', completeness: '정보 완전성', semantic: '검색 관련성' };
const periods = { open: '진행', upcoming: '예정', closed: '마감' };
export type Options = { category: string; status: string; periodState: string; provider: string; sort: string };
const defaults: Options = { category: '', status: '', periodState: '', provider: '', sort: 'recommended' };
const responseOptions = (response: RecommendResponse): Options => ({
  category: response.filters?.category ?? '',
  status: response.filters?.status ?? '',
  periodState: response.filters?.periodState ?? '',
  provider: response.filters?.provider ?? '',
  sort: response.sort ?? 'recommended'
});
const hasActiveOptions = (options: Options) => (Object.keys(defaults) as (keyof Options)[]).some(key => options[key] !== defaults[key]);
// 카드 요약에는 판정을 가장 잘 설명하는 이유를 쓴다: 탈락 사유 → 확인 필요 항목 → 혜택 설명.
const summaryText = (item: EvaluatedBenefit) =>
  (item.reasons.find(reason => reason.tone === 'fail') ?? item.reasons.find(reason => reason.tone === 'pending'))?.text ?? item.benefit;
// 클릭해도 버튼에 포커스를 주지 않는 브라우저에서도 패널을 닫을 때 같은 버튼으로 돌아오게 한다.
const focusThen = (open: () => void) => (event: MouseEvent<HTMLButtonElement>) => { event.currentTarget.focus(); open(); };
interface ResultProps {
  official?: OfficialCard[];
  response: RecommendResponse;
  profile: Partial<ConversationProfile>;
  query: string;
  regionScope?: RegionScope;
  preliminary?: boolean;
  focusedId?: string;
  onFocus?: (id: string) => void;
  checked?: string[];
  onCheck?: (key: string) => void;
  selection?: EvaluatedBenefit[];
  onSelect?: (id: string) => void;
  view?: Options;
  onView?: (options: Options) => void;
  onExplore?: (text: string) => void;
}

export function ConversationResults({ official, response, profile, query, preliminary,
  view, onView, focusedId, onFocus, checked = [], onCheck, selection = [], onSelect, onExplore }: ResultProps) {
  const [local, setLocal] = useState<Options>(() => responseOptions(response));
  const options = view ?? local;
  const setOptions = onView ?? setLocal;
  const [draft, setDraft] = useState<Options>(() => responseOptions(response));
  const [filtering, setFiltering] = useState(false);
  const [detail, setDetail] = useState<EvaluatedBenefit | null>(null);
  const results = response.results.filter(item => (Object.keys(defaults) as (keyof Options)[]).every(key => key === 'sort' || !options[key] || item[key] === options[key]));
  results.sort((a, b) => compareBenefits(a, b, options.sort));
  const today = new Date().toLocaleDateString('sv-SE', { timeZone: 'Asia/Seoul' });
  const ineligibleResults = results.filter(item => item.status === 'ineligible');
  const visibleResults = options.status === 'ineligible' ? ineligibleResults : results.filter(item => item.status !== 'ineligible');
  const statusCounts = results.reduce((counts, item) => ({ ...counts, [item.status]: counts[item.status] + 1 }),
    { eligible: 0, needs_review: 0, ineligible: 0 });
  const groups: { key: keyof Options; label: string; values: [string, string][] }[] = [
    { key: 'category', label: '분야', values: [...new Set(response.results.map(i => i.category))].map(v => [v, v]) },
    { key: 'status', label: '지원 가능 여부', values: Object.entries(labels) },
    { key: 'periodState', label: '접수 상태', values: Object.entries(periods) },
    { key: 'provider', label: '담당 기관', values: [...new Set(response.results.map(i => i.provider))].sort((a, b) => (a === '한국장학재단' ? -1 : b === '한국장학재단' ? 1 : a.localeCompare(b, 'ko'))).map(v => [v, v]) },
    { key: 'sort', label: '정렬', values: [['recommended', '추천순'], ['deadline', '마감 임박순'], ['verified', '최근 확인순']] }
  ];
  function resultCard(item: EvaluatedBenefit) {
    const remaining = item.period.type === 'range' ? (Date.parse(item.period.end) - Date.parse(today)) / 86400000 : null;
    const selected = selection.some(row => row.id === item.id);
    return <article className="conversation-result-card" key={item.id} data-focused={item.id === focusedId}>
      <button className="conversation-card" onClick={focusThen(() => { onFocus?.(item.id); setDetail(item); })}>
        <span className="card-meta"><span className={`status-label status-${item.status}`}>{labels[item.status]}</span><span>{item.periodState === 'closed' ? '접수 마감' : item.periodState === 'upcoming' ? '접수 예정' : item.period.label}</span></span>
        {remaining !== null && remaining >= 0 && remaining <= 7 && item.periodState === 'open' && <strong>{remaining ? '마감까지 ' + remaining + '일' : '오늘 마감'}</strong>}
        <strong>{item.name}</strong><span className="chat-muted">{item.provider} · {item.category}</span><span>{item.benefit}</span><span className="ku-reasons">추천 근거 · {query && query.includes(item.category) ? item.category + ' 관심 분야' : item.category}
          {item.reasons.filter(r => r.tone === 'pass').slice(0, 2).map(r => <span key={r.text}>✓ {r.text}</span>)}
          {(item.status !== 'eligible' || item.reasons.some(r => r.tone !== 'pass')) && <span>확인할 조건 · <span>{summaryText(item)}</span></span>}</span>
        <span className="chat-muted">기관 확인일 {item.verifiedAt}{Date.parse(today) - Date.parse(item.verifiedAt) > 90 * 86400000 && ' · 최신 공고 재확인 필요'}</span>
      </button>
      <div className="conversation-card-action">{onSelect && response.results.length > 1 && <button className="chat-text-button" aria-label={item.name + ' 비교'} aria-pressed={selected} disabled={!selected && selection.length === 2} onClick={() => onSelect(item.id)}>{selected ? '비교 해제' : '비교 선택'}</button>}<a className="chat-text-button" href={item.periodState !== 'open' ? item.officialUrl : item.applyUrl} target="_blank" rel="noopener noreferrer">
        {item.periodState !== 'open' ? '기관 원문 보기' : '공식 신청 안내'}
      </a></div>
    </article>;
  }
  if (!response.totalCount && official?.length) return <section className="conversation-results" aria-label="추천 결과">
    <h2>공식 공고 {official.length}건을 찾았어요</h2>
    <p className="chat-muted">공고를 펼치면 지원 대상과 신청 방법을 확인할 수 있어요.</p>
    <OfficialCards cards={official} />
  </section>;
  return <section className="conversation-results" aria-label="추천 결과">
    <h2>{!results.length ? '다른 혜택도 찾아볼까요?' : preliminary ? '확인 중인 혜택' : '조건에 맞춰 혜택을 확인했어요'}</h2>
    {selection.length === 2 && <section className="comparison" aria-label="선택한 혜택 비교">
      {selection.map(item => <div key={item.id}><strong>{item.name}</strong><p>{item.benefit}</p><p>{item.period.label}</p>
        <p>{summaryText(item)}</p><p>{item.documents.join(' · ')}</p>
        <button className="chat-text-button" onClick={() => onSelect?.(item.id)}>선택 해제</button></div>)}
    </section>}
    <p className="chat-muted">최종 자격과 신청 기간은 기관의 공식 안내에서 확인하세요.</p>{response.searchStatus === 'unavailable' && <p className="chat-info" role="status">공식 원문 검색을 사용할 수 없어 규칙 결과를 표시해요.</p>}
    {response.filters && Object.values(response.filters).some(Boolean) && <button className="chat-text-button" onClick={() => onExplore?.('필터 해제')}>대화 필터 해제</button>}
    <div className="result-tools"><span aria-live="polite">{results.length}개 / 전체 {response.totalCount ?? response.results.length}개</span><div className="result-actions">{hasActiveOptions(options) && <button className="chat-text-button" onClick={() => { setOptions({ ...defaults }); if (Object.values(response.filters ?? {}).some(Boolean)) onExplore?.('필터 해제'); }}>전체 초기화</button>}<button className="chat-secondary" onClick={focusThen(() => { setDraft(options); setFiltering(true); })}>필터·정렬</button></div></div>
    <p className="chat-muted result-status-counts" aria-live="polite">지원 가능 {statusCounts.eligible} · 확인 필요 {statusCounts.needs_review} · 지원 어려움 {statusCounts.ineligible}</p>
    <div className="active-filters">{groups.map(group => options[group.key] && options[group.key] !== 'recommended' && <button key={group.key} className="chat-chip" onClick={() => setOptions({ ...options, [group.key]: defaults[group.key] })}>{group.values.find(([value]) => value === options[group.key])?.[1]} ×</button>)}</div>
    {results.length === 0 && <div className="chat-info"><h3>조건에 맞는 결과가 없어요</h3>{response.results.length || !onExplore ? <button className="chat-text-button" onClick={() => setOptions({ ...defaults })}>필터 전체 초기화</button> : <button className="chat-text-button" onClick={() => onExplore(response.totalCount ? '필터 해제' : '전체 혜택')}>{response.totalCount ? '필터 해제' : '전체 혜택'}</button>}</div>}
    {visibleResults.filter(item=>item.periodState==='upcoming' || item.periodState==='open' && item.status!=='needs_review').map(resultCard)}
    {visibleResults.some(item=>item.periodState==='open' && item.status==='needs_review') &&
      <details className="result-fold"><summary>추가 확인 · 자격 조건</summary>
        {visibleResults.filter(item=>item.periodState==='open' && item.status==='needs_review').map(resultCard)}
      </details>}
    {visibleResults.some(item=>item.periodState==='closed') && <details className="past-benefits">
      <summary>지난 모집 확인</summary>{visibleResults.filter(item=>item.periodState==='closed').map(resultCard)}
    </details>}
    {options.status !== 'ineligible' && ineligibleResults.length > 0 && <details className="ineligible-results">
      <summary>지원 어려움 {ineligibleResults.length}개 보기</summary>
      {ineligibleResults.map(resultCard)}
    </details>}
    <OfficialCards cards={official} />
    {filtering && <Panel title="이 답변의 필터·정렬" filter onClose={() => setFiltering(false)}>
      <div className="panel-scroll">{groups.map(group => <fieldset key={group.key}><legend>{group.label}<span>{group.values.find(([value]) => value === draft[group.key])?.[1] ?? '전체'}</span></legend><div className="chip-options">{(group.key === 'sort' ? group.values : [['', '전체'], ...group.values]).map(([value, label]) => <button key={value} className="chat-chip" aria-pressed={draft[group.key] === value} onClick={() => setDraft({ ...draft, [group.key]: value })}>{label}</button>)}</div></fieldset>)}</div>
      <footer><button className="chat-text-button" onClick={() => setDraft(defaults)}>초기화</button><button className="chat-primary" onClick={() => { setOptions(draft); setFiltering(false); }}>이 응답에 적용</button></footer>
    </Panel>}
    {detail && <Panel title="혜택 상세" onClose={() => setDetail(null)}><div className="panel-scroll detail-content">
      <h3>{detail.name}</h3><div className="card-meta"><span className="chat-muted">{detail.provider} · {detail.category}</span><span className={`status-label status-${detail.status}`}>{labels[detail.status]}</span></div>
      <div><h4>어떤 혜택인가요?</h4><p>{detail.summary}</p><strong>{detail.benefit}</strong></div>
      <div><h4>내 조건과 비교</h4>{detail.reasons.map((reason, index) => <p key={index}>{reason.text}</p>)}</div>
      {detail.id === 'k-pass' && profile.age !== undefined && profile.age >= 19 && profile.age <= 34 && detail.status !== 'ineligible' && <TransitEstimate />}
      <div><h4>신청 기간</h4><p>{detail.period.label}</p></div><div><h4>신청 준비물</h4>{detail.documents.map(doc => {
        const key = detail.id + ':' + doc;
        return <label className="document-check" key={key}><input type="checkbox" checked={checked.includes(key)} onChange={() => onCheck?.(key)} />{doc}</label>;
      })}</div>
      {detail.guide?.steps && <div><h4>신청 방법</h4><p>{detail.guide.steps}</p></div>}
      {detail.recommendationScore !== undefined && <details><summary>추천 점수 {detail.recommendationScore}점</summary><p>{Object.entries(detail.scoreBreakdown ?? {}).map(([key, value]) => `${scoreLabels[key] ?? key}: ${value}`).join(' · ')}</p></details>}
      {!detail.manualChecks.includes(detail.sourceNote) && <div><h4>기관의 안내 기준</h4><p>{detail.sourceNote}</p></div>}<p className="chat-muted">기관 정보 확인일 {detail.verifiedAt}</p>
      {(response.evidence ?? []).filter(hit => hit.benefitSlug === detail.id).filter((hit, index, all) => all.findIndex(other => other.chunkId === hit.chunkId) === index).map(hit => <section key={hit.chunkId}><h4>{hit.title}</h4><blockquote>{hit.excerpt}</blockquote><p className="chat-muted">수집일 {hit.fetchedAt}</p><a className="chat-text-button" href={hit.sourceUrl} target="_blank" rel="noopener noreferrer">공식 근거 원문</a></section>)}
      <div className="detail-actions"><a className="chat-secondary" href={detail.officialUrl} target="_blank" rel="noopener noreferrer">기관 원문 보기</a>{detail.periodState === 'open' && <a className="chat-primary" href={detail.applyUrl} target="_blank" rel="noopener noreferrer">공식 신청 안내</a>}</div>
    </div></Panel>}
  </section>;
}
