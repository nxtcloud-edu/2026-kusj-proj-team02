import { useEffect, useRef, useState } from 'react';
import type { ChatState, EducationOption } from '../../domain/types';
import { requestMajors } from '../../shared/api/client';
import { emptyChat } from './chatModel';

const FIXED_UNIVERSITY: EducationOption = { id: '0000070', name: '고려대학교 세종캠퍼스' };

type BasicStatus = 'enrolled' | 'new' | 'leave' | 'graduated';
type Citizenship = 'KR' | 'other';
type BasicField = 'studentStatus' | 'citizenship' | 'birthDate';
type OnboardingProps = {
  busy: boolean;
  onComplete: (state: ChatState, offline: boolean) => void;
};

function ageFromDate(dateValue: string): number | null {
  const [year, month, day] = dateValue.split('-').map(Number);
  if (!year || !month || !day) return null;
  const date = new Date(year, month - 1, day);
  if (date.getFullYear() !== year || date.getMonth() !== month - 1 || date.getDate() !== day) return null;
  const today = new Date();
  let age = today.getFullYear() - year;
  if (today.getMonth() + 1 < month || (today.getMonth() + 1 === month && today.getDate() < day)) age--;
  return age >= 14 && age <= 100 ? age : null;
}

function todayLocalIso(): string {
  const date = new Date();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${date.getFullYear()}-${month}-${day}`;
}

function birthDateError(dateValue: string): string {
  if (!dateValue) return '생년월일을 입력해 주세요.';
  if (ageFromDate(dateValue) === null) return '만 14~100세에 해당하는 생년월일을 확인해 주세요.';
  return '';
}

const BASIC_FIELD_LABELS: Record<BasicField, string> = {
  studentStatus: '현재 학적',
  citizenship: '국적',
  birthDate: '생년월일',
};

export function Onboarding({ busy, onComplete }: OnboardingProps) {
  const [studentStatus, setStudentStatus] = useState<BasicStatus | ''>('');
  const [citizenship, setCitizenship] = useState<Citizenship | ''>('');
  const [birthDate, setBirthDate] = useState('');
  const [gradeLevel, setGradeLevel] = useState('');
  const [admissionYear, setAdmissionYear] = useState('');
  const [query, setQuery] = useState('');
  const [majorQuery, setMajorQuery] = useState('');
  const [major, setMajor] = useState<EducationOption | null>(null);
  const [majors, setMajors] = useState<EducationOption[]>([]);
  const [majorBusy, setMajorBusy] = useState(false);
  const [majorError, setMajorError] = useState(false);
  const [formError, setFormError] = useState('');
  const [basicErrors, setBasicErrors] = useState<Partial<Record<BasicField, string>>>({});
  const majorRequest = useRef(0);
  const hasApi = Boolean(window.CAMPUS_FIT_CONFIG?.apiBaseUrl) || import.meta.env.DEV;

  useEffect(() => {
    const requestId = ++majorRequest.current;
    const text = majorQuery.trim();
    if (!hasApi || text.length < 2 || major?.name === text) return;
    const timer = window.setTimeout(async () => {
      setMajorBusy(true);
      setMajorError(false);
      try {
        const results = await requestMajors(text);
        if (results === null) throw new Error('Major search API is not configured');
        if (requestId === majorRequest.current) setMajors(results);
      } catch {
        if (requestId === majorRequest.current) {
          setMajors([]);
          setMajorError(true);
        }
      } finally {
        if (requestId === majorRequest.current) setMajorBusy(false);
      }
    }, 280);
    return () => window.clearTimeout(timer);
  }, [hasApi, majorQuery, major]);

  function clearBasicError(field: BasicField) {
    const next = { ...basicErrors };
    delete next[field];
    setBasicErrors(next);
    const remaining = Object.keys(next) as BasicField[];
    setFormError(remaining.length
      ? `필수 항목을 확인해 주세요: ${remaining.map(item => BASIC_FIELD_LABELS[item]).join(', ')}.`
      : '');
  }

  function startConversation() {
    const errors: Partial<Record<BasicField, string>> = {};
    if (!studentStatus) errors.studentStatus = '현재 학적을 선택해 주세요.';
    if (!citizenship) errors.citizenship = '국적을 선택해 주세요.';
    const dateError = birthDateError(birthDate);
    if (dateError) errors.birthDate = dateError;
    if (Object.keys(errors).length) {
      setBasicErrors(errors);
      const invalid = Object.keys(errors) as BasicField[];
      setFormError(`필수 항목을 확인해 주세요: ${invalid.map(field => BASIC_FIELD_LABELS[field]).join(', ')}.`);
      window.requestAnimationFrame(() => {
        const selector = invalid[0] === 'birthDate' ? 'input[type="date"]' : `input[name="${invalid[0]}"]`;
        document.querySelector<HTMLInputElement>(selector)?.focus();
      });
      return;
    }
    setBasicErrors({});
    setFormError('');
    const education: ChatState['education'] = {
      universityId: FIXED_UNIVERSITY.id,
      universityName: FIXED_UNIVERSITY.name,
      ...(major ? { majorId: major.id, majorName: major.name } : {}),
      ...(gradeLevel === 'extra' ? {extraSemester:true} : gradeLevel ? { yearLevel: gradeLevel === 'unknown' ? 'unknown' as const : Number(gradeLevel) } : {}),
      ...(admissionYear ? { admissionYear: admissionYear === 'unknown' ? 'unknown' as const : Number(admissionYear) } : {}),
    };
    const interest = query.trim();
    onComplete({
      ...emptyChat(),
      profile: { studentStatus, age: ageFromDate(birthDate)!, citizenship },
      query: interest,
      queryConfirmed: Boolean(interest),
      education,
    }, false);
  }

  const currentYear = new Date().getFullYear();
  return <div className="onboarding-app">
    <a className="skip-link" href="#onboarding-main">본문으로 바로가기</a>
    <header className="conversation-header"><a href="/" className="conversation-brand">돈드림</a>
      <span className="onboarding-guest-note">게스트 · 입력은 저장하지 않아요</span>
    </header>
    <main id="onboarding-main" className="onboarding-main" tabIndex={-1}>
      <div className="onboarding-column">
        <div className="onboarding-step-label">기본 정보 · 1/1</div>
        <h1>먼저 꼭 필요한 정보만<br />알려주세요</h1>
        <p className="onboarding-intro">조건을 확인하는 데 필요한 기본 정보예요. 관심 혜택은 대화에서 언제든 알려줄 수 있어요.</p>
        {!hasApi && <p className="offline-note" role="status">오프라인 시연 · 학과 검색과 실시간 추천은 사용할 수 없어요.</p>}
        <div className="onboarding-required-fields">
          <fieldset className="onboarding-choice-field" aria-invalid={Boolean(basicErrors.studentStatus)} aria-describedby={basicErrors.studentStatus ? 'student-status-error' : undefined}>
            <legend>현재 학적 <b aria-hidden="true">*</b></legend>
            <div className="onboarding-choice-options">
              {([['enrolled', '재학 중'], ['new', '입학 예정·신입생'], ['leave', '휴학 중'], ['graduated', '졸업']] as const).map(([value, label]) => <label className="onboarding-choice" key={value}>
                <input type="radio" name="studentStatus" value={value} checked={studentStatus === value} onChange={() => { setStudentStatus(value); clearBasicError('studentStatus'); }} />
                <span>{label}</span>
              </label>)}
            </div>
            {basicErrors.studentStatus && <small id="student-status-error" className="field-error">{basicErrors.studentStatus}</small>}
          </fieldset>
          <fieldset className="onboarding-choice-field" aria-invalid={Boolean(basicErrors.citizenship)} aria-describedby={basicErrors.citizenship ? 'citizenship-error' : undefined}>
            <legend>국적 <b aria-hidden="true">*</b></legend>
            <div className="onboarding-choice-options onboarding-citizenship-options">
              {([['KR', '대한민국'], ['other', '외국 국적']] as const).map(([value, label]) => <label className="onboarding-choice" key={value}>
                <input type="radio" name="citizenship" value={value} checked={citizenship === value} onChange={() => { setCitizenship(value); clearBasicError('citizenship'); }} />
                <span>{label}</span>
              </label>)}
            </div>
            {basicErrors.citizenship && <small id="citizenship-error" className="field-error">{basicErrors.citizenship}</small>}
          </fieldset>
          <label className="onboarding-field"><span>생년월일 <b aria-hidden="true">*</b></span>
            <input type="date" value={birthDate} max={todayLocalIso()} aria-invalid={Boolean(basicErrors.birthDate)} aria-describedby="birth-date-hint" onChange={event => { setBirthDate(event.target.value); clearBasicError('birthDate'); }} />
            <small id="birth-date-hint" className={basicErrors.birthDate ? 'field-error' : undefined}>{basicErrors.birthDate ?? '만 나이 자격 확인에 사용해요. 날짜 원문은 서버로 보내지 않아요.'}</small>
          </label>
        </div>
        <aside className="onboarding-campus-notice" aria-label="고정된 대학교">
          <span>이용 대학교</span><strong>{FIXED_UNIVERSITY.name}</strong><small>이번 서비스는 고려대학교 세종캠퍼스를 기준으로 안내해요.</small>
        </aside>
        <details className="onboarding-optional">
          <summary><span>추천 문맥 더하기 <em>선택</em></span><small>학과 · 학년 · 입학연도 · 관심 혜택</small></summary>
          <p className="onboarding-optional-note">입력하지 않은 정보는 대화에서 하나씩 확인해요. 모르는 조건은 건너뛸 수 있어요.</p>
          <div className="onboarding-optional-fields">
            <div className="onboarding-field onboarding-search-field">
              <label htmlFor="major-search">학과 <span className="optional-label">선택</span></label>
              <input id="major-search" aria-label="학과 선택" value={majorQuery} autoComplete="off" placeholder="학과 이름 검색" disabled={busy}
                onChange={event => { const value = event.target.value; const searchable = value.trim().length >= 2; setMajorQuery(value); setMajor(null); setMajorBusy(hasApi && searchable); setMajorError(!hasApi && searchable); setMajors([]); }} />
              {major && <button type="button" className="selected-education" onClick={() => { setMajor(null); setMajorQuery(''); }}>선택됨 · {major.name} <span>변경</span></button>}
              {majorBusy && <small role="status">학과를 검색하고 있어요…</small>}
              {majorError && <small className="field-error" role="alert">학과 검색을 사용할 수 없어요. 학과 선택 없이 계속할 수 있습니다.</small>}
              {!major && majors.length > 0 && <div className="education-options" role="listbox" aria-label="학과 검색 결과">
                {majors.map(option => <button type="button" role="option" aria-selected="false" key={option.id} onClick={() => { setMajor(option); setMajorQuery(option.name); setMajors([]); setMajorError(false); }}>
                  {option.name}
                </button>)}
              </div>}
              {!major && hasApi && majorQuery.trim().length >= 2 && !majorBusy && !majorError && majors.length === 0 && <small>검색 결과가 없어요. 학과를 선택하지 않고 계속할 수 있습니다.</small>}
            </div>
            <label className="onboarding-field"><span>현재 학년 <span className="optional-label">선택</span></span>
              <select id="year-level" value={gradeLevel} onChange={event => setGradeLevel(event.target.value)}>
                <option value="">선택 안 함</option>{Array.from({ length: 4 }, (_, index) => <option key={index + 1} value={index + 1}>{index + 1}학년</option>)}<option value="extra">초과학기</option>
              </select>
            </label>
            <label className="onboarding-field"><span>입학 연도 <span className="optional-label">선택</span></span>
              <select id="admission-year" value={admissionYear} onChange={event => setAdmissionYear(event.target.value)}>
                <option value="">선택 안 함</option>{Array.from({ length: Math.min(30, currentYear - 1990 + 1) }, (_, index) => currentYear - index).map(year => <option key={year} value={year}>{year}학번</option>)}
              </select>
            </label>
            <label className="onboarding-field onboarding-query"><span>찾는 혜택 <span className="optional-label">선택</span></span>
              <input value={query} maxLength={300} placeholder="예: 교통비 지원, 장학금" onChange={event => setQuery(event.target.value)} />
            </label>
          </div>
        </details>
        {formError && <p id="onboarding-form-error" className="onboarding-error" role="alert">{formError}</p>}
      </div>
    </main>
    <footer className="onboarding-footer" aria-label="온보딩 진행">
      <div className="onboarding-footer-inner">
        <button type="button" className="chat-primary onboarding-next" disabled={busy} onClick={startConversation}>{busy ? '대화를 준비하고 있어요…' : '혜택 찾기 시작'}</button>
      </div>
    </footer>
  </div>;
}
