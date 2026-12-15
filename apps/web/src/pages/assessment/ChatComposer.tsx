import {useEffect, useLayoutEffect, useState, type RefObject} from 'react';

const stages = ['질문의 맥락을 살펴보고 있어요', '답변에 필요한 내용을 짚어 보고 있어요', '중요한 내용부터 정리하고 있어요'];

const stageLabels:Record<string,string> = {
  intent:'질문과 이전 대화를 살펴보고 있어요',
  sources:'관련 공고와 공식 자료를 대조하고 있어요',
  documents:'저장된 원문과 첨부 자료에서 근거를 찾고 있어요',
  evidence:'신청 조건과 모집 이력을 정리하고 있어요',
  compose:'확인한 자료로 답변을 작성하고 있어요',
  rewrite:'공식 자료에 맞게 설명을 다듬고 있어요',
  verify:'답변과 출처를 확인하고 있어요'
};

export function ThinkingIndicator({stage=""}:{stage?:string}) {
  const [step, setStep] = useState(0);
  useEffect(() => {
    if (step >= stages.length) return;
    const timer = setTimeout(() => setStep(step + 1), 2700);
    return () => clearTimeout(timer);
  }, [step]);
  return <div className="thinking" role="status">
    <span className="sr-only">{step < stages.length ? '답변 작성 중' : '평소보다 조금 더 걸리고 있어요'}</span>
    <span aria-hidden="true" key={stage+step}>{stageLabels[stage] ?? stages[step] ?? '조금 더 시간이 필요해요. 잠시만 기다려 주세요'}</span>
  </div>;
}

type Props = {
  field: RefObject<HTMLTextAreaElement | null>;
  busy: boolean;
  value: string;
  placeholder: string;
  error: boolean;
  change: (value:string)=>void;
  stop: ()=>void;
  send: ()=>void;
};
export function ChatComposer({field,busy,value,placeholder,error,change,stop,send}: Props) {
  useLayoutEffect(() => {
    const el = field.current;
    if (el) {
      el.style.setProperty('height','auto');
      el.style.setProperty('height',Math.min(120, el.scrollHeight || 24)+'px');
    }
  }, [value, field]);
  return <form onSubmit={event=>{event.preventDefault(); if(!busy) send();}}>
    <textarea rows={1} ref={field} aria-label="대화 답변" aria-invalid={error}
      aria-describedby={error ? 'chat-error' : undefined} placeholder={placeholder}
      value={value} maxLength={1000} readOnly={busy} onChange={event=>change(event.target.value)}
      onKeyDown={event=>{
        if (event.key==='Enter' && !event.shiftKey && !event.nativeEvent.isComposing && event.keyCode!==229) {
          event.preventDefault();
          if (!busy) event.currentTarget.form?.requestSubmit();
        }
      }}/>
    {busy ? <button key="stop" type="button" className="chat-secondary" onClick={stop}>생성 중지</button>
      : <button key="send" type="submit" disabled={!value.trim()} className="chat-primary">보내기</button>}
  </form>;
}
