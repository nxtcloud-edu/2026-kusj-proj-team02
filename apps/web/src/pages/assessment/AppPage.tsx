import { useEffect, useRef, useState } from 'react';
import type { ChatRequest, ChatState, ChatTurn, Profile } from '../../domain/types';
import { ApiError, requestChat } from '../../shared/api/client';
import { ConversationResults } from './ConversationResults';
import { displayValue, emptyChat, fieldLabels, hasBasic, offlineChat } from './chatModel';
import '../../styles/conversation.css';

type Turn = { id: number; answer: string; request: ChatRequest; response: ChatTurn; offline: boolean };
const EXAMPLE = '재학생 · 만 23세 · 대한민국 국적';
export function AppPage() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [state, setState] = useState<ChatState>(emptyChat);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [pending, setPending] = useState<{ request: ChatRequest; answer: string } | null>(null);
  const [offlineMode, setOfflineMode] = useState(!window.CAMPUS_FIT_CONFIG?.apiBaseUrl);

  const history = useRef<HTMLElement>(null);
  const end = useRef<HTMLDivElement>(null);
  const followLatest = useRef(true);
  const composerInput = useRef<HTMLInputElement>(null);
  const sequence = useRef(0);
  const latest = turns.at(-1)?.response;
  const question = latest?.question;
  const announcement = !latest ? '' : latest.kind === 'question' ? latest.question?.prompt ?? latest.message
    : latest.recommendation ? `${latest.message} 결과 ${latest.recommendation.results.length}개` : latest.message;
  useEffect(() => {
    const element = history.current;
    if (!element) return;
    const updateFollowMode = () => {
      followLatest.current = element.scrollHeight - element.scrollTop - element.clientHeight <= 80;
    };
    element.addEventListener('scroll', updateFollowMode, { passive: true });
    updateFollowMode();
    return () => element.removeEventListener('scroll', updateFollowMode);
  }, []);
  useEffect(() => {
    if (turns.length && followLatest.current) end.current?.scrollIntoView({ block: 'end' });
  }, [turns.length]);

  async function run(request: ChatRequest, answer: string, offline = offlineMode) {
    const version = ++sequence.current;
    setBusy(true); setError(''); setPending({ request, answer });
    try {
      const remote = offline ? null : await requestChat(request);
      if (version !== sequence.current) return;
      const response = remote ?? offlineChat(request);
      setTurns(current => [...current, { id: version, answer, request, response, offline: !remote }]);
      setState(response.state); setOfflineMode(!remote);
      setInput(response.kind === 'fallback' && request.action === 'message' ? answer : '');
      setPending(null);
    } catch (failure) {
      if (version !== sequence.current) return;
      setError(failure instanceof ApiError && failure.status === 422 ? '입력한 조건을 확인하고 다시 보내주세요.'
          : failure instanceof ApiError && failure.status === 503
            ? '혜택 데이터를 불러오지 못했어요. 입력한 답은 유지됩니다. 잠시 후 다시 시도해 주세요.'
            : '추천 서버에 연결할 수 없어요. 입력한 답은 유지됩니다. 다시 시도하거나 오프라인 예시로 이어가세요.');
    } finally { if (version === sequence.current) setBusy(false); }
  }
  function submit(answer = input) {
    if (!busy && answer.trim()) void run({ action: 'message', message: answer, state }, answer);
  }
  function selectSuggestedReply(text: string) {
    setInput(text);
    composerInput.current?.focus();
  }
  function editTurn(index: number) {
    sequence.current++;
    setInput(turns[index].request.message ?? ''); setState(turns[index].request.state);
    setTurns(turns.slice(0, index)); setPending(null); setError(''); setBusy(false);
  }
  function reset() {
    sequence.current++; followLatest.current = true; setTurns([]); setState(emptyChat()); setInput(''); setError(''); setPending(null);
    setBusy(false); setOfflineMode(!window.CAMPUS_FIT_CONFIG?.apiBaseUrl);
  }
  return <div className="conversation-app">
    <a className="skip-link" href="#conversation">본문으로 바로가기</a>
    <header className="conversation-header"><a href="/" className="conversation-brand">돈드림</a><nav aria-label="대화 도구"><button className="chat-text-button" onClick={reset}>새 대화</button></nav></header>
    <main id="conversation" className="conversation-history" ref={history}><div className="message-column">
      <h1>찾고 싶은 혜택을<br />편하게 알려주세요</h1><p className="chat-muted">필요한 조건을 함께 확인하고, 추천 이유와 공식 신청 경로를 안내해 드려요. 게스트 대화는 저장하지 않아요.</p>
      {offlineMode && <p className="offline-note">오프라인 시연 · 숫자, 예·아니오 또는 모름으로 답해주세요. 자연어 AI는 연결되지 않았어요.</p>}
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
    <p className="sr-only" role="status">{announcement}</p>
    <footer className="conversation-composer"><div className="composer-column">
      {error && <div id="chat-error" className="chat-error" role="alert">{error}{pending && <div><button className="chat-text-button" disabled={busy} onClick={() => void run(pending.request, pending.answer)}>다시 시도</button><button className="chat-text-button" disabled={busy} onClick={() => void run(pending.request, pending.answer, true)}>오프라인 예시</button></div>}</div>}
      {latest?.kind === 'fallback' && <div><button className="chat-text-button" disabled={busy} onClick={() => { const last = turns.at(-1)!; void run(last.request, last.answer); }}>자연어 이해 다시 시도</button><button className="chat-text-button" disabled={busy} onClick={() => { reset(); void run({ action: 'message', message: EXAMPLE, state: emptyChat() }, EXAMPLE, true); }}>오프라인 예시로 새로 시작</button></div>}
      {!!question?.suggestedReplies?.length && <div className="suggested-reply-block">
        <p className="chat-muted">예시 답변</p>
        <div className="suggested-replies" role="group" aria-label="현재 질문 예시 답변">
          {question.suggestedReplies.map(reply => <button key={`${reply.label}-${reply.text}`} type="button" className="suggested-reply" disabled={busy} onClick={() => selectSuggestedReply(reply.text)}>{reply.label}</button>)}
        </div>
      </div>}
      <form onSubmit={event => { event.preventDefault(); submit(); }}><input ref={composerInput} aria-label="대화 답변" aria-invalid={!!error} aria-describedby={error ? "chat-error" : undefined} placeholder={offlineMode ? EXAMPLE : '예: 만 23세 재학생인데 교통비 지원이 궁금해요'} value={input} maxLength={1000} readOnly={busy} onChange={event => setInput(event.target.value)} /><button className="chat-primary" disabled={busy || !input.trim()} type="submit">보내기</button></form>
    </div></footer>
  </div>;
}
