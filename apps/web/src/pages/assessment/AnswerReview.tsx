import {useState} from 'react';
import type {ChatTurn} from '../../domain/types';

const status = {
  not_requested: '이번에는 웹 검색 안 함', disabled: '공식 웹 검색 꺼짐',
  unavailable: '공식 웹 검색 실패', ok: '공식 웹 자료 확인', empty: '공식 웹 일치 결과 없음',
};

function redact(text:string) {
  return text.replace(/https?:\/\/\S+|[\w.+-]+@[\w.-]+|(?:제 이름은|이름|성명|학번|연락처)\s*[:은는]?\s*\S+|[가-힣]{2,}학과|[가-힣]{2,4}(?=님)|\d[\d\s./-]*(?:학년|구간|월|일|세|점|년)?/gu,'[삭제]');
}

export function AnswerReview({turn,question}:{turn:ChatTurn;question:string}) {
  const [reason,setReason] = useState('');
  const [draft,setDraft] = useState('');
  const [notice,setNotice] = useState('');
  const research = turn.research;
  const reset = () => { setReason(''); setDraft(''); setNotice(''); };
  async function copy() {
    try {
      await navigator.clipboard.writeText(redact(draft));
      setNotice('복사했어요. 공유할 곳에 직접 붙여넣어 주세요.');
    } catch { setNotice('복사 권한이 없어요. 아래 내용을 직접 선택해 복사해 주세요.'); }
  }
  if (!turn.generated) return null;
  return <div className="answer-review">
    {research?.blockedTerm && <p><strong>{research.blockedTerm} · {turn.state.programName ?? "재학 요건"}</strong> · 입력한 졸업·등록 일정과 해당 학기 재학 요건이 맞지 않아요.</p>}
    {research?.closedNotice && <section className="closed-notice" aria-label="지난 모집 근거">
      <strong>신청 마감 · {research.closedNotice.name}</strong>
      <p>{research.closedNotice.quote}</p>
    </section>}
    {research?.outsideRegion && <p>지역별 혜택은 서울·세종만 확인해요. 그 외 지역은 전국 공통 기준으로 안내해요.</p>}
    {research && <details>
      <summary>{status[research.web]} · 검토 자료 {research.sources}건</summary>
      {!!research.requested.length && <p>질문 항목 · {research.requested.join(' · ')}</p>}
      {!!research.missing.length && <p>근거 추가 확인 필요 · {research.missing.join(' · ')}</p>}
      {research.documents && Object.keys(research.documents).length>0 &&
        <p>문서 분석 · 완료 {research.documents.read ?? 0}건 · 일부 확인 {research.documents.partial ?? 0}건 · 읽기 실패 {research.documents.failed ?? 0}건 · 제외 {research.documents.excluded ?? 0}건</p>}
      <p>검토 자료에는 미리 수집한 공식 공지도 포함될 수 있어요.</p>
    </details>}
    <details onToggle={e=>{if(!e.currentTarget.open) reset();}}>
      <summary>답변이 아쉬워요</summary>
      <p>이 화면에서만 작성해요. 자동 전송되지 않아요.</p>
      <div className="review-reasons">
        {['같은 답변 반복','세부 설명 부족','질문과 무관','사실과 다름'].map(label=>
          <button type="button" key={label} aria-pressed={label===reason} onClick={()=>{
            setReason(label); setNotice('');
            setDraft(redact([label,question,turn.message].join('\n\n')));
          }}>{label}</button>)}
      </div>
      {reason && <>
        <label>공유 전 이름 등 남은 개인정보를 지워 주세요.
          <textarea rows={5} value={draft} onChange={e=>{setDraft(e.target.value);setNotice('');}}/>
        </label>
        <button type="button" disabled={!draft.trim()} onClick={copy}>내용 복사</button>
        <button type="button" onClick={reset}>지우기</button>
        <p role="status">{notice}</p>
      </>}
    </details>
  </div>;
}
