import { useEffect, useState } from 'react';
import type { ChatState, EducationOption } from '../../domain/types';
import { requestMajors } from '../../shared/api/client';
import { emptyChat } from './chatModel';
import { toggle, type useCampus } from './useCampus';

export function CampusHome({campus,busy,error,start,advanced}: {
  campus: ReturnType<typeof useCampus>; busy: boolean; error: string;
  start: (state: ChatState,text: string) => void; advanced: () => void;
}) {
  const [school, setSchool] = useState(true);
  const [query, setQuery] = useState('');
  const [tags, setTags] = useState<string[]>([]);
  const [year, setYear] = useState('');
  const [term, setTerm] = useState('');
  const [major, setMajor] = useState<EducationOption>();
  const [options, setOptions] = useState<EducationOption[]>([]);
  const [feedback, setFeedback] = useState('');
  useEffect(() => {
    let active = true;
    if (term.trim().length < 2 || major) return;
    const timer = setTimeout(async () => {
      try {
        const data = await requestMajors(term.trim());
        if (active) { setOptions(data ?? []); if (!data?.length) setFeedback('검색 결과가 없어요. 학과 없이도 시작할 수 있어요.'); }
      } catch { if (active) setFeedback('학과 검색을 잠시 사용할 수 없어요. 학과 없이 시작해 주세요.'); }
    }, 300);
    return () => { active = false; clearTimeout(timer); };
  }, [term, major]);
  function search() {
    const text = [...tags, query.trim()].filter(Boolean).join(' ') || (school ? '우리 학교 장학금' : '청년 지원 혜택');
    start({...emptyChat(), explore: school ? 'school' : 'public', education: {
      universityId: '0000070', universityName: '고려대학교 세종캠퍼스', majorId:major?.id,
      majorName:major?.name, yearLevel:year && year !== 'extra' ? +year : undefined, extraSemester:year==='extra'
    }}, text);
  }
  return <div className="ku-home">
    <header><a href="/" className="conversation-brand">돈드림</a>{campus.nav}</header>
    <main>
      <p className="ku-school">고려대학교 세종캠퍼스</p>
      <h1>지금 받을 혜택부터<br/>다음 학기 기회까지</h1>
      <div className="ku-switch">{['우리 학교 장학금','정부·지역 혜택'].map((label,i) =>
        <button key={label} aria-pressed={school === !i} onClick={() => {setSchool(!i);setTags([]);}}>{label}</button>)}</div>
      <form onSubmit={e=>{e.preventDefault();search();}}>
        <div className="ku-box"><input aria-label="찾는 혜택" placeholder={school ? '내년에 받을 교내 장학금이 궁금해' : '서울에서 자격증 응시료를 지원받고 싶어'}
          value={query} maxLength={260} onChange={e=>setQuery(e.target.value)}/>
          <button disabled={busy}>{busy ? '조회 중…' : '찾아보기'}</button></div>
        <div className="ku-chips">{(school ? ['등록금 전액','소득 무관','성적 우수','학과·사업단','근로','생활비'] : ['교통비','취업','주거','응시료','서울','세종']).map(t =>
          <button type="button" key={t} aria-pressed={tags.includes(t)} onClick={()=>setTags(toggle(tags,t))}>{t}</button>)}</div>
        <details className="ku-education"><summary>학과·학년 더하기 (선택) {major?.name} {year==='extra' ? '초과학기' : year && year+'학년'}</summary>
          <div className="ku-line"><input aria-label="학과 검색" placeholder="학과 이름 두 글자 이상" value={term} onChange={e=>{setOptions([]);setFeedback('');setTerm(e.target.value);setMajor(undefined);}}/>
            <select aria-label="학년" value={year} onChange={e=>setYear(e.target.value)}><option value="">학년</option>{[1,2,3,4].map(n=><option key={n} value={n}>{n}학년</option>)}<option value="extra">초과학기</option></select></div>
          {options.map(m=><button type="button" key={m.id} onClick={()=>{setOptions([]);setMajor(m);setTerm(m.name);}}>{m.name}</button>)}
          <span role="status">{feedback}</span>
        </details>
      </form>
      {error && <p role="alert">{error}</p>}
      {school && campus.cards.some(c=>['national','mirae'].includes(c.id) && (c.status==='접수 중' || !!c.estimate)) && <section className="ku-today"><h2>눈여겨볼 장학금</h2>
        {campus.list(campus.cards.filter(c=>['national','mirae'].includes(c.id) && (c.status==='접수 중' || !!c.estimate)))}</section>}
      {campus.failure && <p>학교 공지를 불러오지 못했어요. 연결을 확인해 주세요.</p>}
      <button className="ku-advanced" onClick={advanced} disabled={busy}>기본 정보 입력으로 시작 · 오프라인 예시 가능</button>
    </main>{campus.panel}{campus.feedback}
  </div>;
}
