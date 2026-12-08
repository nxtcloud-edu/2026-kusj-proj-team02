import { useEffect, useRef, useState } from 'react';
import type { ChatRequest, ChatState, ChatTurn, Profile } from '../../domain/types';
import { ApiError, requestChat } from '../../shared/api/client';
import { useAuth } from '../../shared/auth/useAuth';
import { AccountView } from '../../shared/auth/AccountView';
import { Panel } from '../../shared/ui/Panel';
import { ConversationResults } from './ConversationResults';
import { choices, displayValue, emptyChat, fieldLabels, hasBasic, offlineChat } from './chatModel';
import '../../styles/conversation.css';

type Turn = { id: number; answer: string; request: ChatRequest; response: ChatTurn; offline: boolean };
const EXAMPLE = '재학생 · 만 23세 · 대한민국 국적';
export function AppPage() {
  const auth = useAuth();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [state, setState] = useState<ChatState>(emptyChat);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [pending, setPending] = useState<{ request: ChatRequest; answer: string } | null>(null);
  const [offlineMode, setOfflineMode] = useState(!window.CAMPUS_FIT_CONFIG?.apiBaseUrl);
  const [manual, setManual] = useState(false);
  const [manualValue, setManualValue] = useState('');
  const [account, setAccount] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  const sequence = useRef(0);
  const latest = turns.at(-1)?.response;
  const question = latest?.question;
  useEffect(() => { if (turns.length) end.current?.scrollIntoView({ block: 'end' }); }, [turns.length]);

  async function run(request: ChatRequest, answer: string, offline = offlineMode) {
    const version = ++sequence.current;
    setBusy(true); setError(''); setPending({ request, answer });
    try {
      const remote = offline ? null : await requestChat(request);
      if (version !== sequence.current) return;
      const response = remote ?? offlineChat(request);
      setTurns(current => [...current, { id: version, answer, request, response, offline: !remote }]);
      setState(response.state); setOfflineMode(!remote);
      setInput(''); setManualValue(''); setPending(null); setManual(response.kind === 'fallback' || request.action === 'continue');
    } catch (failure) {
      if (version !== sequence.current) return;
      setError(failure instanceof ApiError && failure.status === 401 ? '로그인이 만료되었어요. 내 계정에서 다시 로그인하거나 게스트로 전환하세요.'
        : failure instanceof ApiError && failure.status === 422 ? '입력한 조건을 확인하고 다시 보내주세요.'
          : '추천 서버에 연결할 수 없어요. 입력한 답은 유지됩니다. 다시 시도하거나 오프라인 예시로 이어가세요.');
    } finally { if (version === sequence.current) setBusy(false); }
  }
  function submit(answer = input) {
    if (!busy && answer.trim()) void run({ action: 'message', message: answer, state }, answer);
  }
  function answerField(value: Profile[keyof Profile]) {
    if (!question || busy) return;
    const next = { ...state, profile: { ...state.profile, [question.field]: value } };
    void run({ action: 'continue', state: next }, `${fieldLabels[question.field]}: ${displayValue(question.field, value)}`);
  }
  function editTurn(index: number) {
    sequence.current++;
    setInput(turns[index].request.message ?? ''); setState(turns[index].request.state);
    setTurns(turns.slice(0, index)); setPending(null); setError(''); setBusy(false); setManual(false);
  }
  function reset() {
    sequence.current++; setTurns([]); setState(emptyChat()); setInput(''); setError(''); setPending(null);
    setBusy(false); setManual(false); setOfflineMode(!window.CAMPUS_FIT_CONFIG?.apiBaseUrl);
  }
  return <div className="conversation-app">
    <a className="skip-link" href="#conversation">본문으로 바로가기</a>
    <header className="conversation-header"><a href="/" className="conversation-brand">돈드림</a><nav aria-label="대화 도구"><button className="chat-text-button" onClick={() => setAccount(true)}>내 계정</button><button className="chat-text-button" onClick={reset}>새 대화</button></nav></header>
    <main id="conversation" className="conversation-history"><div className="message-column">
      <h1>찾고 싶은 혜택을<br />편하게 알려주세요</h1><p className="chat-muted">필요한 조건을 함께 확인하고, 추천 이유와 공식 신청 경로를 안내해 드려요. 게스트 대화는 저장하지 않아요.</p>
      {offlineMode && <p className="offline-note">오프라인 시연 · 예시 형식과 선택형 입력을 사용해 주세요. 자연어 AI는 연결되지 않았어요.</p>}
      {!turns.length && <button className="chat-secondary example-answer" disabled={busy} onClick={() => submit(EXAMPLE)}>{EXAMPLE}</button>}
      {turns.map((turn, index) => <div className="conversation-turn" key={turn.id}>
        <div className="user-message"><p>{turn.answer}</p><button className="chat-text-button" disabled={busy} onClick={() => editTurn(index)} aria-label={`${turn.answer} 답변 수정`}>수정</button></div>
        <section className="question-message">
          {turn.response.kind === 'question' ? <h2>{turn.response.question?.prompt}</h2> : <p className="chat-response">{turn.response.message}</p>}
          {turn.response.question && turn.response.question.benefitCount > 0 && <p className="chat-muted">{turn.response.question.benefitCount}개 혜택에서 필요한 정보예요. 모르면 건너뛸 수 있어요.</p>}
          {turn.response.proposal && <div className="chat-info"><dl className="profile-review">{Object.entries(turn.response.proposal.profile).map(([field, value]) => <div key={field}><dt>{fieldLabels[field as keyof Profile]}</dt><dd>{displayValue(field as keyof Profile, value)}</dd></div>)}</dl>
            {Object.keys(turn.response.proposal.profile).length === 0 && <p>입력한 조건을 모두 초기화합니다.</p>}
            {index === turns.length - 1 && <><button className="chat-primary" disabled={busy} onClick={() => void run({ action: 'confirm', state: turn.response.proposal! }, '확인한 조건 적용')}>확인하고 적용</button><button className="chat-text-button" disabled={busy} onClick={() => editTurn(index)}>수정하기</button></>}
          </div>}
        </section>
        {turn.response.recommendation && hasBasic(turn.response.state.profile) && <ConversationResults response={turn.response.recommendation} profile={turn.response.state.profile} query={turn.response.state.query} />}
        {turn.offline && <p className="offline-note">오프라인 시연 데이터 · 현재 신청 조건은 기관에서 확인하세요.</p>}
      </div>)}
      {busy && <p role="status">요청과 필요한 조건을 확인하고 있어요…</p>}
      <div ref={end} />
    </div></main>
    <footer className="conversation-composer"><div className="composer-column">
      {error && <div id="chat-error" className="chat-error" role="alert">{error}<button className="chat-text-button" onClick={() => setAccount(true)}>계정·게스트 전환</button>{pending && <div><button className="chat-text-button" disabled={busy} onClick={() => void run(pending.request, pending.answer)}>다시 시도</button><button className="chat-text-button" disabled={busy} onClick={() => void run(pending.request, pending.answer, true)}>오프라인 예시</button></div>}</div>}
      {latest?.kind === 'fallback' && <button className="chat-text-button" disabled={busy} onClick={() => { const last = turns.at(-1)!; void run(last.request, last.answer); }}>자연어 이해 다시 시도</button>}
      {question && <div className="answer-options">
        {choices[question.field]?.map(([value, label]) => <button key={String(value)} className="chat-chip" disabled={busy} onClick={() => answerField(value)}>{label}</button>)}
        {question.canSkip && <button className="chat-text-button" disabled={busy} onClick={() => answerField('unknown')}>모름 · 건너뛰기</button>}
      </div>}
      {manual && question && !choices[question.field] && <form onSubmit={event => { event.preventDefault(); if (manualValue.trim()) answerField(Number(manualValue)); }}>
        <label className="manual-label">{fieldLabels[question.field]}<input type="number" min={question.field === 'age' ? 14 : question.field === 'incomeBracket' ? 1 : 0} max={question.field === 'incomeBracket' ? 10 : 100} step="1" required value={manualValue} onChange={event => setManualValue(event.target.value)} /></label><button className="chat-primary" disabled={busy}>선택형 답변 적용</button>
      </form>}
      {latest?.kind !== 'confirm' && <button className="chat-text-button" disabled={busy} onClick={() => { setManual(true); void run({ action: 'continue', state }, '선택형으로 계속'); }}>선택형으로 계속</button>}
      <form onSubmit={event => { event.preventDefault(); submit(); }}><input aria-label="대화 답변" aria-invalid={!!error} aria-describedby={error ? "chat-error" : undefined} placeholder={offlineMode ? EXAMPLE : '예: 만 23세 재학생인데 교통비 지원이 궁금해요'} value={input} maxLength={1000} disabled={busy} onChange={event => setInput(event.target.value)} /><button className="chat-primary" disabled={busy || !input.trim()} type="submit">보내기</button></form>
    </div></footer>
    {account && <Panel title="내 계정" full onClose={() => setAccount(false)}><AccountView auth={{ ...auth, continueAsGuest: () => { auth.continueAsGuest(); reset(); }, handleAuth: async () => { if (auth.loggedIn) reset(); await auth.handleAuth(); } }} onClose={() => setAccount(false)} /></Panel>}
  </div>;
}
