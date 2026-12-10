import { useState, type MouseEvent } from 'react';
import type { ConversationProfile, EvaluatedBenefit, RecommendResponse } from '../../domain/types';
import { Panel } from '../../shared/ui/Panel';
import { ApiError, requestAiExplanation } from '../../shared/api/client';
import { compareBenefits } from '../../domain/benefits/sort';
import { completeProfile } from './conversationModel';

const labels = { eligible: '지원 가능', needs_review: '확인 필요', ineligible: '지원 어려움' };
const scoreLabels: Record<string, string> = { rules: '조건 충족', deadline: '마감', freshness: '정보 최신성', completeness: '정보 완전성', semantic: '검색 관련성' };
const periods = { open: '진행', upcoming: '예정', closed: '마감' };
type Options = { category: string; status: string; periodState: string; provider: string; sort: string };
const defaults: Options = { category: '', status: '', periodState: '', provider: '', sort: 'recommended' };
type ExplanationState =
  | { kind: 'idle' }
  | { kind: 'loading' }
  | { kind: 'success'; text: string }
  | { kind: 'offline' }
  | { kind: 'error'; title: string; detail: string };
const explanationFailure = (failure: unknown): ExplanationState => failure instanceof ApiError && failure.status === 503
  ? { kind: 'error', title: '추천 데이터를 다시 확인할 수 없어요', detail: '마지막 추천 결과와 공식 링크는 유지돼요. 잠시 후 설명을 다시 시도해 주세요.' }
  : { kind: 'error', title: '쉬운 설명을 불러오지 못했어요', detail: '기존 판정과 카드에 표시된 공식 링크는 유지돼요. 규칙 사유와 기관 안내를 계속 확인할 수 있어요.' };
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
export function ConversationResults({ response, profile, query }: { response: RecommendResponse; profile: ConversationProfile; query: string }) {
  const [options, setOptions] = useState<Options>(() => responseOptions(response));
  const [draft, setDraft] = useState<Options>(() => responseOptions(response));
  const [filtering, setFiltering] = useState(false);
  const [detail, setDetail] = useState<EvaluatedBenefit | null>(null);
  const [explanation, setExplanation] = useState<ExplanationState>({ kind: 'idle' });
  const results = response.results.filter(item => (Object.keys(defaults) as (keyof Options)[]).every(key => key === 'sort' || !options[key] || item[key] === options[key]));
  results.sort((a, b) => compareBenefits(a, b, options.sort));
  const statusCounts = results.reduce((counts, item) => ({ ...counts, [item.status]: counts[item.status] + 1 }),
    { eligible: 0, needs_review: 0, ineligible: 0 });
  const groups: { key: keyof Options; label: string; values: [string, string][] }[] = [
    { key: 'category', label: '분야', values: [...new Set(response.results.map(i => i.category))].map(v => [v, v]) },
    { key: 'status', label: '지원 가능 여부', values: Object.entries(labels) },
    { key: 'periodState', label: '접수 상태', values: Object.entries(periods) },
    { key: 'provider', label: '담당 기관', values: [...new Set(response.results.map(i => i.provider))].sort((a, b) => (a === '한국장학재단' ? -1 : b === '한국장학재단' ? 1 : a.localeCompare(b, 'ko'))).map(v => [v, v]) },
    { key: 'sort', label: '정렬', values: [['recommended', '추천순'], ['deadline', '마감 임박순'], ['verified', '최근 확인순']] }
  ];
  async function explain() {
    setExplanation({ kind: 'loading' });
    if (response.source === 'offline') {
      setExplanation({ kind: 'offline' });
      return;
    }
    try {
      const remote = await requestAiExplanation({ profile: completeProfile(profile), query, results: response.results.slice(0, 10).map(({ id }) => ({ id })) });
      if (remote === null) setExplanation({ kind: 'offline' });
      else if (remote.explanation?.trim()) setExplanation({ kind: 'success', text: remote.explanation.trim() });
      else setExplanation(explanationFailure(new Error('empty explanation')));
    } catch (failure) { setExplanation(explanationFailure(failure)); }
  }
  return <section className="conversation-results" aria-label="추천 결과">
    <h2>조건에 맞춰 혜택을 확인했어요</h2>
    <p className="chat-muted">최종 자격과 신청 기간은 기관의 공식 안내에서 확인하세요.</p>{response.searchStatus === 'unavailable' && <p className="chat-info" role="status">공식 원문 검색을 사용할 수 없어 규칙 결과를 표시해요.</p>}{response.searchStatus === 'empty' && <p className="chat-muted">검색어와 일치하는 공식 원문을 찾지 못했어요. 등록된 조건으로 비교한 결과예요.</p>}
    {response.filters && Object.values(response.filters).some(Boolean) && <p className="chat-muted">대화에서 요청한 조건으로 좁힌 목록이에요. 전체를 다시 보려면 “필터를 모두 해제해 줘”라고 입력하세요.</p>}
    <div className="result-tools"><span aria-live="polite">{results.length}개 / 전체 {response.totalCount ?? response.results.length}개</span><div className="result-actions">{hasActiveOptions(options) && <button className="chat-text-button" onClick={() => setOptions({ ...defaults })}>전체 초기화</button>}<button className="chat-secondary" onClick={focusThen(() => { setDraft(options); setFiltering(true); })}>필터·정렬</button></div></div>
    <p className="chat-muted result-status-counts" aria-live="polite">지원 가능 {statusCounts.eligible} · 확인 필요 {statusCounts.needs_review} · 지원 어려움 {statusCounts.ineligible}</p>
    <div className="active-filters">{groups.map(group => options[group.key] && options[group.key] !== 'recommended' && <button key={group.key} className="chat-chip" onClick={() => setOptions({ ...options, [group.key]: defaults[group.key] })}>{group.values.find(([value]) => value === options[group.key])?.[1]} ×</button>)}</div>
    {results.length === 0 && <div className="chat-info"><h3>조건에 맞는 결과가 없어요</h3><button className="chat-text-button" onClick={() => setOptions({ ...defaults })}>필터 전체 초기화</button></div>}
    {results.map(item => <article className="conversation-result-card" key={item.id}>
      <button className="conversation-card" onClick={focusThen(() => setDetail(item))}>
        <span className="card-meta"><span className={`status-label status-${item.status}`}>{labels[item.status]}</span><span>{item.periodState === 'closed' ? '접수 마감' : item.period.label}</span></span>
        <strong>{item.name}</strong><span className="chat-muted">{item.provider} · {item.category}</span><span>{summaryText(item)}</span>
        <span className="chat-muted">기관 확인일 {item.verifiedAt}</span>
      </button>
      <div className="conversation-card-action"><a className="chat-text-button" href={item.periodState === 'closed' ? item.officialUrl : item.applyUrl} target="_blank" rel="noopener noreferrer">
        {item.periodState === 'closed' ? '기관 원문 보기' : '공식 신청 안내'}
      </a></div>
    </article>)}
    {response.results.length > 0 && <button className="chat-text-button" disabled={explanation.kind === 'loading'} onClick={() => void explain()}>{explanation.kind === 'loading' ? '설명 준비 중…' : explanation.kind === 'error' ? '설명 다시 시도' : '추천 이유 쉽게 보기'}</button>}
    {explanation.kind === 'loading' && <p className="chat-muted" role="status">AI 설명을 준비하고 있어요. 판정과 공식 링크는 그대로 유지돼요.</p>}
    {explanation.kind === 'success' && <section className="chat-info" role="status"><h3>추천 이유 쉽게 보기</h3><p>{explanation.text}</p></section>}
    {explanation.kind === 'offline' && <section className="chat-info" role="status"><h3>오프라인 시연의 규칙 비교예요</h3><p>자연어 AI 설명은 연결되지 않았어요. 카드의 판정 이유와 기관 공식 링크를 확인해 주세요.</p></section>}
    {explanation.kind === 'error' && <section className="chat-info" role="alert"><h3>{explanation.title}</h3><p>{explanation.detail}</p></section>}
    {filtering && <Panel title="이 답변의 필터·정렬" filter onClose={() => setFiltering(false)}>
      <div className="panel-scroll">{groups.map(group => <fieldset key={group.key}><legend>{group.label}<span>{group.values.find(([value]) => value === draft[group.key])?.[1] ?? '전체'}</span></legend><div className="chip-options">{(group.key === 'sort' ? group.values : [['', '전체'], ...group.values]).map(([value, label]) => <button key={value} className="chat-chip" aria-pressed={draft[group.key] === value} onClick={() => setDraft({ ...draft, [group.key]: value })}>{label}</button>)}</div></fieldset>)}</div>
      <footer><button className="chat-text-button" onClick={() => setDraft(defaults)}>초기화</button><button className="chat-primary" onClick={() => { setOptions(draft); setFiltering(false); }}>이 응답에 적용</button></footer>
    </Panel>}
    {detail && <Panel title="혜택 상세" onClose={() => setDetail(null)}><div className="panel-scroll detail-content">
      <h3>{detail.name}</h3><div className="card-meta"><span className="chat-muted">{detail.provider} · {detail.category}</span><span className={`status-label status-${detail.status}`}>{labels[detail.status]}</span></div>
      <div><h4>내 조건과 비교</h4>{detail.reasons.map((reason, index) => <p key={index}>{reason.text}</p>)}</div>
      <div><h4>신청 기간</h4><p>{detail.period.label}</p></div><div><h4>신청 준비물</h4><p>{detail.documents.join(' · ')}</p></div>
      {detail.recommendationScore !== undefined && <div><h4>추천 점수 {detail.recommendationScore}점</h4><p>{Object.entries(detail.scoreBreakdown ?? {}).map(([key, value]) => `${scoreLabels[key] ?? key}: ${value}`).join(' · ')}</p></div>}
      <hr /><div><h4>기관의 안내 기준</h4><p>{detail.sourceNote}</p></div><p className="chat-muted">기관 정보 확인일 {detail.verifiedAt}</p>
      {(response.evidence ?? []).filter(hit => hit.benefitSlug === detail.id).filter((hit, index, all) => all.findIndex(other => other.chunkId === hit.chunkId) === index).map(hit => <section key={hit.chunkId}><h4>{hit.title}</h4><blockquote>{hit.excerpt}</blockquote><p className="chat-muted">수집일 {hit.fetchedAt}</p><a className="chat-text-button" href={hit.sourceUrl} target="_blank" rel="noopener noreferrer">공식 근거 원문</a></section>)}
      <div className="detail-actions"><a className="chat-secondary" href={detail.officialUrl} target="_blank" rel="noopener noreferrer">기관 원문 보기</a>{detail.periodState !== 'closed' && <a className="chat-primary" href={detail.applyUrl} target="_blank" rel="noopener noreferrer">공식 신청 안내</a>}</div>
    </div></Panel>}
  </section>;
}
