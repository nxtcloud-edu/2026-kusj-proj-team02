import {AnswerReview} from './AnswerReview';
import {MajorReplies} from './MajorReplies';
import {AnswerDetails, TopicNav} from './TopicNav';
import {ChatComposer, ThinkingIndicator} from './ChatComposer';
import {ChatHeader} from './ChatHeader';
import {ChatResponse} from './ChatResponse';
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import type { ChatRequest, ChatState, ChatTurn, Profile, TopicId } from '../../domain/types';
import { ApiError, requestChat } from '../../shared/api/client';
import { Panel } from '../../shared/ui/Panel';
import { ConversationResults, type Options } from './ConversationResults';
import { SchoolBrief } from './SchoolBrief';
import { OfficialCards, ProgramSources } from './OfficialSearch';
import { ProfileEditor } from './ProfileEditor';
import { useCampus } from './useCampus';
import { CampusHome } from './Campus';
import { Onboarding } from './Onboarding';
import { displayValue, emptyChat, fieldLabels, hasBasic, offlineChat } from './chatModel';
import '../../styles/conversation.css';

type Turn = { id: number; answer: string; request: ChatRequest; response: ChatTurn; offline: boolean };
const EXAMPLE = '재학생 · 만 23세 · 대한민국 국적';
const apiAvailable = () => Boolean(window.CAMPUS_FIT_CONFIG?.apiBaseUrl) || import.meta.env.DEV;
export function AppPage({quickStart = false}: {quickStart?: boolean}) {
  const [advanced, setAdvanced] = useState(false);
  const campus = useCampus(quickStart, () => reset(), name=>submit(name+" 장학금 알려줘"));
  const [turns, setTurns] = useState<Turn[]>([]);
  const [state, setState] = useState<ChatState>(emptyChat);
  const [draftState, setDraftState] = useState<ChatState>();
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [pending, setPending] = useState<{ request: ChatRequest; answer: string } | null>(null);
  const [resultsPanelOpen, setResultsPanelOpen] = useState(false);
  const [offlineMode, setOfflineMode] = useState(false);

  const [editing, setEditing] = useState(false);
  const [checked, setChecked] = useState<string[]>([]);
  const [view, setView] = useState<Options>();
  const [undo, setUndo] = useState<ChatState>();
  const history = useRef<HTMLElement>(null);
  const end = useRef<HTMLDivElement>(null);
  const followLatest = useRef(true);
  const composerInput = useRef<HTMLTextAreaElement>(null);
  const controller = useRef<AbortController | null>(null);
  const [showLatest, setShowLatest] = useState(false);
  useEffect(()=>()=>{ sequence.current++; controller.current?.abort(); }, []);
  const [stage,setStage] = useState("");
  const sequence = useRef(0);
  const latest = turns.at(-1)?.response;
  const displayed = turns.length ? state : pending?.request.state ?? state;
  const education = displayed.education;
  const initialLabels = [education?.majorName, education?.extraSemester ? '초과학기' :
    typeof education?.yearLevel === 'number' ? education.yearLevel+'학년' : undefined].filter(Boolean);
  const program = state.programName && [...turns].reverse().find(t=>
    t.response.state.programName===state.programName && t.response.kind==='results')?.response;
  const scoped = [...turns].reverse().filter(t=>t.response.state.activeTopicId===state.activeTopicId
    && t.response.state.programName===state.programName
    && t.response.state.explore===state.explore && t.response.state.regionScope===state.regionScope
    && t.response.state.availability===state.availability
    && JSON.stringify(t.response.state.excludedTerms)===JSON.stringify(state.excludedTerms)
    && JSON.stringify(t.response.state.requiredTerms)===JSON.stringify(state.requiredTerms));
  const recommendationTurn = scoped.find(turn => turn.response.recommendation && (turn.response.state.explore || hasBasic(turn.response.state.profile)));
  const hasConversation = turns.length > 0 || !!pending || !!draftState;
  const question = latest?.question;
  const academic = question && ['majorId','yearLevel','majorTrack','additionalMajor'].includes(question.field);
  const choosingMajor = question?.field==='majorId' || question?.field==='additionalMajor';
  const examples = question?.suggestedReplies?.filter(item => !question.canSkip || !/모름|모르|건너/.test(item.label)) ?? [];
  const announcement = !latest ? '' : latest.generated ? latest.message : latest.kind === 'question' ? [latest.blocks?.length ? latest.message : '', latest.question?.prompt].join(' ')
    : latest.recommendation ? `${latest.message} 결과 ${latest.recommendation.results.length}개` : latest.message;
  useEffect(() => {
    const element = history.current;
    if (!element) return;
    const updateFollowMode = () => {
      followLatest.current = element.scrollHeight - element.scrollTop - element.clientHeight <= 80;
      setShowLatest(!followLatest.current);
    };
    element.addEventListener('scroll', updateFollowMode, { passive: true });
    if (!hasConversation) updateFollowMode();
    return () => element.removeEventListener('scroll', updateFollowMode);
  }, [hasConversation]);
  useLayoutEffect(() => {
    if (busy) { if (followLatest.current) end.current?.scrollIntoView({block:'end'}); return; }
    if (turns.length === 1 && turns[0].request.action === 'onboard' && history.current && history.current.scrollHeight <= history.current.clientHeight) return;
    if (turns.at(-1)?.response.scholarships && followLatest.current) {
      const latestTurn = history.current?.querySelectorAll('.conversation-turn');
      latestTurn?.[latestTurn.length-1]?.scrollIntoView({block:'start'});
      return;
    }
    if (turns.length && followLatest.current) end.current?.scrollIntoView({ block: 'end' });
  }, [turns,busy]);

  async function run(request: ChatRequest, answer: string, offline = offlineMode) {
    controller.current?.abort();
    const active = controller.current = new AbortController();
    if (!turns.length) followLatest.current = true;
    setInput('');
    const version = ++sequence.current;
    setStage(''); setBusy(true); setError(''); setPending({ request, answer });
    try {
      const recentTurns = turns.filter(t=>t.response.state.activeTopicId===request.state.activeTopicId && t.response.state.programName===request.state.programName).slice(-6).flatMap(({ response }) => {
        const prior = response.state;
        const ids = prior.comparisonIds ?? (prior.focusedBenefitId ? [prior.focusedBenefitId] : []);
        return prior.lastIntent && ids.length ? [{ intent: prior.lastIntent, ids }] : [];
      });
      const history = turns.filter(t=>!t.offline && t.response.generated).slice(-6)
        .map(t=>({user:t.answer,assistant:t.response.message}));
      const remote = offline ? null : await requestChat({...request,...(history.length ? {history}:{}),
        state: recentTurns.length && request.action==='message' ? {...request.state,recentTurns} : request.state},active.signal, value=>{if(version===sequence.current) setStage(value);});
      if (version !== sequence.current) return;
      if (remote?.failure==='rate_limit') {
        const until=new Date(Date.now()+(remote.retryAfter ?? 60)*1000);
        setError('AI 요청 한도에 도달했어요. '+until.toLocaleString('ko-KR',{month:'long',day:'numeric',hour:'numeric',minute:'numeric',second:'numeric'})+' 이후 다시 시도해 주세요.');
        setInput(request.message ?? '');
        return;
      }
      if (!offline && (!remote?.generated || !remote.paragraphs?.length || remote.kind==='fallback')) throw new Error(remote?.failure ?? 'generation');
      const response = remote ?? offlineChat(request);
      if (response.watchIds?.length && response.scholarships) {
        const requested = response.scholarships.filter(c=>response.watchIds?.includes(c.id));
        if (requested.length) campus.register(requested);
      }
      setTurns(current => [...current, { id: version, answer, request, response, offline: !remote }]);
      if (state.query !== response.state.query || state.regionScope !== response.state.regionScope
          || state.sort !== response.state.sort || JSON.stringify(state.filters) !== JSON.stringify(response.state.filters)) setView(undefined);
      if (request.action === 'confirm' && hasBasic(state.profile)) setUndo(answer === '변경 취소' ? undefined : state);
      else setUndo(undefined);
      setDraftState(undefined); setState(response.state); setOfflineMode(!remote);
      setInput('');
      setPending(null);
    } catch (failure) {
      if (version !== sequence.current) return;
      setInput(request.message ?? '');
      setError(failure instanceof ApiError && failure.status === 422 ? '입력한 조건을 확인하고 다시 보내주세요.'
          : failure instanceof ApiError && failure.status === 503
            ? '혜택 데이터를 불러오지 못했어요. 입력한 답은 유지됩니다. 잠시 후 다시 시도해 주세요.'
            : failure instanceof TypeError ? '추천 서버에 연결할 수 없어요. 잠시 후 다시 시도해 주세요.'
            : failure instanceof DOMException && failure.name === 'TimeoutError'
              ? '답변이 늦어져 요청을 멈췄어요. 입력한 질문은 그대로 남아 있어요.'
              : failure instanceof Error && failure.message === 'unavailable' ? 'AI 서비스가 일시적으로 혼잡해요. 이전 대화는 유지돼요.'
              : failure instanceof Error && failure.message === 'invalid_response'
                ? '공식 자료와 답변이 일치하는지 확인하지 못했어요. 같은 질문으로 다시 시도해 주세요.'
                : 'AI 응답을 받지 못했어요. 잠시 후 같은 질문으로 다시 시도해 주세요.');
    } finally { if (version === sequence.current) setBusy(false); }
  }
  function stop() {
    sequence.current++;
    controller.current?.abort();
    setBusy(false);
    setInput(pending?.request.message ?? '');
    setError('답변 작성을 중지했어요.');
    composerInput.current?.focus();
  }
  function submit(answer = input) {
    if (busy || !answer.trim()) return;
    const base = turns.length ? state : pending?.request.state ?? state;
    const current = view ? {
      ...base, sort: view.sort as ChatState['sort'],
      filters: Object.fromEntries(Object.entries(view).filter(([key, value]) => key !== 'sort' && value)),
    } : base;
    void run({ action: 'message', message: answer, state: current }, answer);
  }
  function resumeTopic(id:TopicId) {
    if (busy || state.activeTopicId===id || !state.topics?.some(t=>t.id===id)) return;
    setResultsPanelOpen(false);
    const message = id+' 상담 이어보기';
    void run({action:'message',message,state,resumeTopicId:id},message);
  }
  function selectSuggestedReply(text: string) {
    setInput(text);
    composerInput.current?.focus();
  }
  function editTurn(index: number) {
    if (index === 0 && turns[index].request.state.explore) {
      setDraftState(turns[index].request.state);
    }
    sequence.current++;
    setView(undefined); setUndo(undefined);
    setInput(turns[index].request.message ?? ''); setState(turns[index].request.state);
    composerInput.current?.focus();
    setTurns(turns.slice(0, index)); setPending(null); setError(''); setBusy(false);
  }
  function reset() {
    controller.current?.abort(); setShowLatest(false); sequence.current++; followLatest.current = true; setTurns([]); setState(emptyChat()); setInput(''); setError(''); setPending(null); setResultsPanelOpen(false);
    setDraftState(undefined); setAdvanced(false); setChecked([]); setUndo(undefined); setView(undefined); setEditing(false);
    setBusy(false); setOfflineMode(false);
  }
  function startConversation(nextState: ChatState, offline: boolean) {
    const request: ChatRequest = { action: 'onboard', state: nextState };
    void run(request, nextState.query || '기본 정보로 혜택을 찾아주세요.', offline);
  }
  if (!hasConversation && quickStart && !advanced) return <CampusHome campus={campus} busy={busy} error={error}
    advanced={() => setAdvanced(true)} start={(initial, text) => {
      if (!apiAvailable()) { setError('연결을 확인하거나 아래 오프라인 예시를 이용해 주세요.'); return; }
      void run({action:'message',state:initial,message:text},text,false);
    }} />;
  if (!hasConversation) return <Onboarding
    busy={busy}
    onComplete={startConversation}
  />;
  const schoolCards = state.explore === 'school' ? scoped.find(t => t.response.scholarships)?.response.scholarships : undefined;
  const campusActive = Boolean(campus.panel);
  const recommendation = recommendationTurn?.response.recommendation;
  const recommendationState = recommendationTurn?.response.state;
  const recommendationNeedsRefresh = Boolean(recommendationState && latest && (
    JSON.stringify(latest.state.profile) !== JSON.stringify(recommendationState.profile)
    || JSON.stringify(latest.state.education) !== JSON.stringify(recommendationState.education)
    || latest.state.query !== recommendationState.query
  ));
  const shown = recommendation?.results.filter(item => !view || (!view.status || view.status === item.status)
    && (!view.category || view.category === item.category) && (!view.provider || view.provider === item.provider)
    && (!view.periodState || view.periodState === item.periodState)) ?? [];
  const resultCount = shown.length;
  const pendingTarget = question && shown.find(item => item.rules.some(rule => rule.field === question.field));
  const active = recommendation?.results.find(item => item.id === state.focusedBenefitId);
  const selection = recommendation?.results.filter(item => state.comparisonIds?.includes(item.id)) ?? [];
  const results = recommendation && recommendationState && (recommendationState.explore || hasBasic(recommendationState.profile))
    ? <ConversationResults key={JSON.stringify([recommendationState.query, recommendationState.filters, recommendationState.sort])}
        official={recommendationTurn?.response.official} response={recommendation} profile={recommendationState.profile} query={recommendationState.query}
        regionScope={recommendationState.regionScope ?? 'national'} preliminary={Boolean(question)}
        focusedId={state.focusedBenefitId} onFocus={id => setState(current => ({ ...current, focusedBenefitId: id, comparisonIds: undefined }))}
        checked={checked} onCheck={key => setChecked(current => current.includes(key) ? current.filter(k => k !== key) : [...current, key])}
        view={view} onView={setView}
        selection={selection} onSelect={id => setState(current => ({ ...current, focusedBenefitId: undefined,
          comparisonIds: selection.some(item => item.id === id) ? selection.filter(item => item.id !== id).map(item => item.id)
            : [...selection.map(item => item.id), id] }))}
        onExplore={text => { setResultsPanelOpen(false); submit(text); }} />
    : null;
  const nextActions = latest?.state.availability && latest.actions?.includes("전체 다시 보기") ? latest.actions : latest?.state.subject && latest.suggestedActions?.length ? latest.suggestedActions.filter(a=>!a.includes("관심") || schoolCards?.some(c=>c.series && !campus.savedIds.includes(c.id))) : latest?.topicRelation==='clarify' ? latest.actions ?? [] : state.explore==='school' ? (latest?.suggestedActions ?? latest?.actions ?? []).filter(a=>!a.includes('관심') ||
      schoolCards?.some(c=>!campus.savedIds.includes(c.id))) : state.officialFocus && recommendationTurn?.response.official?.length
    ? (state.officialFocus === 'list' ? ['첫 번째 신청 방법', '첫 번째 자격 확인', '첫 번째 준비 서류'] : ['지원 금액', '신청 방법', '준비 서류'])
    : latest?.kind === 'fallback' || (recommendation && !resultCount)
    ? ['교통비', '장학금', '전자기기 할인', '전체 혜택']
    : selection.length === 2 ? ['둘 비교해 줘', '둘 다 신청 가능해?', '둘 다 준비물은?'] : active ? ['어떤 제도인지 설명해줘', '내 자격 확인', '신청 방법', '준비물'] : [];
  return <div className="conversation-app">
    <a className="skip-link" href="#conversation">본문으로 바로가기</a>
    <ChatHeader tools={quickStart && campus.nav} busy={busy} onEdit={()=>setEditing(true)} onReset={reset}/>
    {quickStart && campus.panel}{!resultsPanelOpen && campus.feedback}
    {editing && <ProfileEditor education={state.education} optional={!!state.explore} results={schoolCards ? [] : recommendation?.results ?? []} profile={state.profile} onClose={() => setEditing(false)} onApply={(profile,education) => {
      setEditing(false);
      void run({ action: 'confirm', state: { ...state, profile, education, askedCount: 0 } }, '내 조건을 수정했어요.');
    }} />}
    <TopicNav state={state} busy={busy} resume={resumeTopic}/>
    <div className="conversation-layout">
    <main id="conversation" className="conversation-history" ref={history}><div className="message-column">
      <h1>{displayed.subject ?? (displayed.explore==='school' ? '우리 학교 장학금' : '나에게 맞는 혜택 찾기')}</h1>
      {displayed.explore && <div className="ku-chips">
        <button disabled={busy} aria-pressed={displayed.explore==='school'} onClick={()=>submit('우리 학교 장학금')}>우리 학교 장학금</button>
        <button disabled={busy} aria-pressed={displayed.explore==='public'} onClick={()=>submit('정부·지역 혜택')}>정부·지역 혜택</button>
        {education?.majorName && <button disabled={busy} onClick={()=>void run({action:'confirm',state:{...state, education:{...education, majorId:undefined,majorName:undefined}}},'학과 제외')}>{education.majorName} ×</button>}
        {education?.majorTrack && <span className="academic-chip">{education.majorTrack}</span>}
        {education?.additionalMajor && <span className="academic-chip">{education.additionalMajor}</span>}
        {education?.extraSemester && <button disabled={busy} onClick={()=>void run({action:'confirm',state:{...state,education:{...education,extraSemester:undefined}}},'초과학기 제외')}>초과학기 ×</button>}
        {typeof education?.yearLevel==="number" && <button disabled={busy} onClick={()=>void run({action:'confirm',state:{...state,education:{...education,yearLevel:undefined}}},'학년 제외')}>{education.yearLevel}학년 ×</button>}
      </div>}<p className="chat-muted">필요한 조건을 함께 확인하고, 추천 이유와 공식 신청 경로를 안내해 드려요. 게스트 대화는 저장하지 않아요.</p>
      {offlineMode && <p className="offline-note">오프라인 시연 · 숫자, 예·아니오 또는 모름으로 답해주세요. 자연어 AI는 연결되지 않았어요.</p>}

      {!displayed.explore && initialLabels.length>0 && <div className="education-summary">
        {initialLabels.map(label=><span key={label}>{label}</span>)}</div>}
      {turns.map((turn, index) => <div className="conversation-turn" key={turn.id}>
        <div className="user-message"><p>{turn.answer}</p>{turn.request.action !== 'onboard' && turn.request.action !== 'research_more' && <button className="chat-text-button" disabled={busy} onClick={() => editTurn(index)} aria-label={`${turn.answer} 답변 수정`}>수정</button>}</div>
        <section className="question-message">
          {turn.offline && turn.response.assistantMessage && <p className="assistant-message">{turn.response.assistantMessage}</p>}
          <ChatResponse turn={turn.response} />
          <AnswerDetails turn={turn.response} state={state} busy={busy} resume={resumeTopic}/>
          {index===turns.length-1 && turn.response.research?.canResearchMore && !turn.offline &&
            <button type="button" className="research-more" disabled={busy}
              onClick={()=>void run({action:'research_more',state:turn.response.state},'원문 더 확인하기',false)}>
              <strong>원문 더 확인하기</strong>
              <span>{turn.response.research.missing.join(' · ')} →</span>
            </button>}
          <AnswerReview turn={turn.response} question={turn.answer ?? ""}/>
          {turn.response.scholarships && !turn.response.watchIds &&
            (!index || turn.response.state.schoolFocus !== turns[index-1].response.state.schoolFocus ||
              JSON.stringify(turn.response.scholarships) !== JSON.stringify(turns[index-1].response.scholarships)) && <SchoolBrief turn={turn.response} buttons={campus.buttons} open={c=>{
                if (schoolCards?.some(item=>item.id===c.id)) setState({...state,schoolFocus:c.id});
                campus.open(c);
              }}/>}
          {turn.response.kind !== 'question' && (turn.response.state.officialFocus && turn.response.state.officialFocus !== 'list'
            && turn.response.blocks?.[0]?.type !== 'notice' && turn.response.blocks?.[0]?.type !== 'compare'
            ? turn.response.official?.filter(item => item.id === turn.response.state.officialFocus).map(item =>
              <a key={item.url} className="source-link" href={item.url} target="_blank" rel="noopener noreferrer">{item.name} 공식 안내 ↗ · {item.checked} 수집</a>)
            : turn.response.components?.some(c=>c.items?.length) && turn.response.official?.length
              ? <details className="answer-detail"><summary>공식 공고 상세 보기</summary><OfficialCards cards={turn.response.official}/></details>
              : <OfficialCards cards={turn.response.official} />)}
          {!turn.response.generated && turn.response.kind === 'question' && <h2>{turn.response.question?.prompt}</h2>}
          {turn.response.references?.map(item => <div className="chat-links" key={item.id}>
            <a className="source-link" href={item.officialUrl} target="_blank" rel="noopener noreferrer">{item.name} 공식 안내 ↗ · {item.verifiedAt} 확인</a>
            {item.periodState === 'open' && (turn.response.state.lastIntent === 'application' || turn.response.blocks?.some(b => b.type === 'application')) && item.applyUrl !== item.officialUrl &&
              <a className="source-link" href={item.applyUrl} target="_blank" rel="noopener noreferrer">신청 사이트로 이동 ↗</a>}
          </div>)}
          {!turn.response.generated && turn.response.kind !== 'question' && turn.response.question && index === turns.length - 1 && <h2>{turn.response.question.prompt}</h2>}
          {!turn.response.generated && turn.response.question && (turn.response.kind === 'question' || index === turns.length - 1) && turn.response.question.benefitCount > 0 && <p className="chat-muted">{turn.response.question.field === 'query'
            ? `${turn.response.question.benefitCount}개 등록 혜택을 살펴볼 수 있어요.`
            : `${turn.response.question.benefitCount}개 혜택에서 필요한 정보예요. 모르면 건너뛸 수 있어요.`}</p>}
          {turn.response.proposal && <div className="chat-info"><dl className="profile-review">{Object.entries(turn.response.proposal.profile).map(([field, value]) => <div key={field}><dt>{fieldLabels[field as keyof Profile]}</dt><dd>{displayValue(field as keyof Profile, value)}</dd></div>)}</dl>
            {Object.keys(turn.response.proposal.profile).length === 0 && <p>입력한 조건을 모두 초기화합니다.</p>}
            {index === turns.length - 1 && <><button className="chat-primary" disabled={busy} onClick={() => Object.keys(turn.response.proposal!.profile).length ? void run({ action: 'confirm', state: turn.response.proposal! }, '확인한 조건 적용') : reset()}>확인하고 적용</button><button className="chat-text-button" disabled={busy} onClick={() => editTurn(index)}>수정하기</button></>}
          </div>}
        </section>
        {turn.offline && <p className="offline-note">오프라인 시연 데이터 · 현재 신청 조건은 기관에서 확인하세요.</p>}
      </div>)}
      {undo && <button className="chat-text-button" disabled={busy} onClick={() => void run({ action: 'confirm', state: undo }, '변경 취소')}>조건 변경 되돌리기</button>}
      {pending && <div className="conversation-turn pending-turn">
        <div className="user-message"><p>{pending.answer}</p></div>
        {busy && <ThinkingIndicator stage={stage}/>}
      </div>}
      <div ref={end} />
    </div></main>
    <aside className="recommendation-rail" aria-label="추천 혜택">
      {program ? <ProgramSources turn={program}/> : academic ? <><h2>학과별 혜택</h2><p className="chat-muted">채팅에서 필요한 조건을 확인한 뒤 학과 공지와 교내 공통 혜택을 나눠 보여드려요.</p></> : schoolCards ? <><h2>{state.subject ?? "학교 공고"} {schoolCards.length}개</h2>{schoolCards.length===0 && <p className="chat-muted">조건을 줄이거나 정부·지역으로 넓혀 보세요.</p>}{campus.list(schoolCards, id=>setState(current=>({...current,schoolFocus:id})))}</> : recommendation && recommendationState && (recommendationState.explore || hasBasic(recommendationState.profile))
        ? <>{recommendationNeedsRefresh && <p className="chat-muted rail-refresh-note">새 답변을 반영하고 있어요. 아래는 직전 추천 결과예요.</p>}{results}</>
        : <section className="recommendation-placeholder"><h2>{question?.field === 'query' ? '관심 혜택 확인 중' : '조건 확인 중'}</h2>
          <p className="chat-muted">{question?.field === 'query'
            ? '관심 분야를 알려주면 현재 등록된 혜택에서 관련 항목을 찾을게요.'
            : question ? `${question.benefitCount}개 혜택에 필요한 조건을 하나씩 확인하고 있어요.` : '기본 정보로 혜택 조건을 살펴볼게요.'}</p>
          {question?.field !== 'query' && question?.benefitCount !== undefined && <p className="candidate-count">현재 질문에 관련된 혜택 {question.benefitCount}개</p>}
        </section>}
    </aside>
    </div>
    {program ? <button className="mobile-results-trigger" type="button" onClick={()=>setResultsPanelOpen(true)}>{state.programName} 공식 자료 보기 ↑</button> : schoolCards ? schoolCards.length > 0 && <button className="mobile-results-trigger" onClick={()=>setResultsPanelOpen(true)}>학교 공고 {schoolCards.length}개 보기 ↑</button> : recommendation && recommendationState && (recommendationState.explore || hasBasic(recommendationState.profile)) && <button className="mobile-results-trigger" type="button" onClick={() => setResultsPanelOpen(true)}>
      {resultCount === 0 && recommendationTurn?.response.official?.length
        ? '관련 공식 공고 ' + recommendationTurn.response.official.length + '개 보기'
        : '맞춤 혜택 ' + resultCount + '개 보기'}{resultCount > 0 && <span aria-hidden="true">{pendingTarget?.name ?? shown.find(item => item.id === active?.id)?.name ?? shown[0].name} ↑</span>}
    </button>}
    {resultsPanelOpen && !campusActive && (program || schoolCards || recommendation) && <Panel title="맞춤 혜택" sheet onClose={() => setResultsPanelOpen(false)}>
      <div className="panel-scroll">{campus.feedback}{program ? <ProgramSources turn={program}/> : schoolCards ? campus.list(schoolCards, id=>setState(current=>({...current,schoolFocus:id}))) : results}</div>
    </Panel>}
    <p className="sr-only" role="status">{announcement}</p>
    <footer className="conversation-composer"><div className="composer-column">
      {showLatest && <button className="jump-latest" onClick={()=>end.current?.scrollIntoView({block:'end'})}>최신 답변 ↓</button>}
      {!busy && !error && !offlineMode && nextActions.length > 0 && <div className="suggested-replies" aria-label="관련 질문">
        {nextActions.map(text => <button className="suggested-reply" key={text} disabled={busy} onClick={() => submit(text)}>{text}</button>)}
      </div>}
      {!busy && !error && hasConversation && !question && !offlineMode && !nextActions.length && <p className="composer-hint">추천 이유나 다른 조건을 편하게 물어보세요.</p>}
      {error && <div id="chat-error" className="chat-error" role="alert">{error}
        {pending && <div>
          <button className="chat-text-button" onClick={()=>void run(pending.request,pending.answer)}>다시 시도</button>
          {pending.request.action==='onboard' && <button className="chat-text-button" onClick={()=>void run(pending.request,pending.answer,true)}>오프라인 예시로 계속</button>}
        </div>}
      </div>}
      {!busy && !error && choosingMajor && <MajorReplies value={input} choose={submit}/>}
      {!busy && !error && !(choosingMajor && input.trim()) && examples.length > 0 && <div className="suggested-reply-block">
        <p className="chat-muted">예시 답변</p>
        <div className="suggested-replies" role="group" aria-label="현재 질문 예시 답변">
          {examples.map(reply => <button key={`${reply.label}-${reply.text}`} type="button" className="suggested-reply" disabled={busy} onClick={() => academic ? submit(reply.text) : selectSuggestedReply(reply.text)}>{reply.label}</button>)}
        </div>
      </div>}
      {!busy && !error && question?.canSkip && <button data-emphasis={state.retryCount === 2} className="chat-text-button conversation-skip" type="button" disabled={busy} onClick={() => void run({ action: 'continue', state }, question.field === 'query' ? '전체 혜택 둘러보기' : '모름', offlineMode)}>
        {question.field === 'query' ? '전체 혜택 둘러보기' : '모름 · 건너뛰기'}
      </button>}
      <ChatComposer field={composerInput} value={input} busy={busy} error={!!error}
        change={setInput} send={()=>submit()} stop={stop}
        placeholder={choosingMajor ? '학과명을 입력하세요' : question?.field === 'incomeBracket' ? '가~마 또는 기존 1~10구간' : question?.field === 'gradeScore' ? '백분위 점수 0~100' : offlineMode ? EXAMPLE : question?.field === 'query' ? '예: 통학비를 아끼고 싶어요' : question ? '답하거나 질문해 보세요' : '궁금한 내용을 입력하세요'} />
    </div></footer>
  </div>;
}
