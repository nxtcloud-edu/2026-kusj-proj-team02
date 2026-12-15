import { requestMajors } from '../../shared/api/client';
import type { EducationOption } from '../../domain/types';
import { useState, useEffect } from 'react';
import { evaluateBenefit } from '../../domain/eligibility/evaluate';
import { completeProfile } from './conversationModel';
import { hasBasic } from './chatModel';
import type { EducationContext, Profile, EvaluatedBenefit } from '../../domain/types';
import { Panel } from '../../shared/ui/Panel';
import { choices, fieldLabels } from './chatModel';

type Props = {
  optional?: boolean;
  results: EvaluatedBenefit[];
  profile: Partial<Profile>;
  onClose: () => void;
  education?: EducationContext;
  onApply: (profile: Partial<Profile>, education?: EducationContext) => void;
};

export function ProfileEditor({ optional, results, profile, education, onClose, onApply }: Props) {
  const [year,setYear] = useState(education?.extraSemester?'extra':String(education?.yearLevel ?? ''));
  const [major,setMajor]=useState<EducationOption|undefined>(education?.majorName ? {name:education.majorName,id:education.majorId ?? ''} : undefined);
  const [term,setTerm]=useState(major?.name ?? '');
  const [choicesMajor,setChoicesMajor]=useState<EducationOption[]>([]);
  const [message,setMessage]=useState('');
  useEffect(()=>{
    if (major || term.trim().length<2) return;
    let active=true;
    const timeout=setTimeout(async()=>{
      try {
        const rows=await requestMajors(term.trim());
        if (active) {
          setChoicesMajor(rows ?? []);
          setMessage(rows?.length ? '검색 결과에서 학과를 선택해 주세요.' : '검색된 학과가 없어요.');
        }
      } catch { if(active) setMessage('학과 검색에 실패했어요. 잠시 후 다시 검색해 주세요.'); }
    },300);
    return ()=>{active=false;clearTimeout(timeout);};
  },[major,term]);
  const [track,setTrack] = useState<EducationContext["majorTrack"]>(education?.majorTrack);
  const [additional,setAdditional] = useState(education?.additionalMajor ?? "");
  const [draft, setDraft] = useState(profile);
  const labels = { eligible: '조건 충족', ineligible: '신청 어려움', needs_review: '확인 필요' };
  const changes = hasBasic(draft) ? results.map(item => ({
    item, after: evaluateBenefit(item, completeProfile(draft)).status,
  })).filter(change => change.after !== change.item.status) : [];
  return <Panel title="내 조건 수정" onClose={onClose}>
    <form className="panel-scroll profile-fields" onSubmit={event => {
      event.preventDefault();
      onApply(draft, optional ? {...education,majorName:major?.name,majorId:major?.id || undefined,majorTrack:track,
        additionalMajor:track==="이중전공" || track==="융합전공" ? additional.trim() || undefined : undefined,yearLevel:year && year!=='extra' && year!=='unknown'?Number(year):undefined,extraSemester:year==='extra'} : education);
    }}>
      <p className="chat-muted">바꾼 조건으로 현재 혜택을 다시 확인해요. 모르는 항목은 비워 두세요.</p>
      {optional && <div><label>학과<input maxLength={80} value={term} placeholder="두 글자 이상 입력" onChange={event=>{
        setTerm(event.target.value);setMajor(undefined);setChoicesMajor([]);setMessage('');
      }}/></label>
      {choicesMajor.map(m=><button className="chat-chip" key={m.id} type="button" onClick={()=>{
        setTerm(m.name);setMajor(m);setChoicesMajor([]);setMessage('');
      }}>{m.name}</button>)}
      <small role="status">{message || (!major && term ? "목록에서 선택하거나 입력을 지워 주세요." : "")}</small></div>}
      {optional && <label>학년<select value={year} onChange={event=>setYear(event.target.value)}>
        <option value="">미입력</option>{[1,2,3,4].map(n=><option key={n} value={n}>{n}학년</option>)}
        <option value="extra">초과학기</option>
      </select></label>}
      {optional && <label>전공 이수 유형<select value={track ?? ""} onChange={e=>{setTrack(e.target.value as EducationContext["majorTrack"] || undefined);setAdditional("");}}>
        <option value="">미입력</option>{["심화전공","이중전공","융합전공","미정"].map(t=><option key={t}>{t}</option>)}
      </select></label>}
      {optional && (track==="이중전공" || track==="융합전공") && <label>추가 전공명<input maxLength={60} value={additional} onChange={e=>setAdditional(e.target.value)}/></label>}
      {(Object.keys(fieldLabels) as (keyof Profile)[]).map(field => {
        const options = choices[field];
        const value = draft[field];
        const update = (raw: string) => {
          const next = { ...draft };
          if (!raw) delete next[field];
          else Object.assign(next, { [field]: raw === 'unknown' ? raw : options
            ? options.find(([key]) => String(key) === raw)?.[0] : Number(raw) });
          setDraft(next);
        };
        return <label key={field}>{fieldLabels[field]}
          {options ? <select value={String(value ?? '')} onChange={event => update(event.target.value)}>
            <option value="">미입력</option>
            <option value="unknown">모름</option>
            {options.map(([key, label]) => <option key={String(key)} value={String(key)}>{label}</option>)}
          </select> : <input type="number" required={!optional && field === 'age'} min={field === 'age' ? 14 : field === 'incomeBracket' ? 1 : 0}
            max={field === 'incomeBracket' ? 10 : 100} placeholder={value === 'unknown' ? '모름' : '미입력'}
            value={value === 'unknown' ? '' : String(value ?? '')} onChange={event => update(event.target.value)} />}
        </label>;
      })}
      <section aria-live="polite">{changes.length > 0 && <h3>적용 전 예상 변화</h3>}
        {changes.map(({item, after}) => <p key={item.id}>{item.name} · {labels[item.status]} → {labels[after]}</p>)}
      </section>
      <button className="chat-primary" disabled={optional && !!term.trim() && !major || !optional && (!draft.studentStatus || !draft.citizenship || !draft.age)}>조건 적용하기</button>
    </form>
  </Panel>;
}
