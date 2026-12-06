import type { FormEvent } from "react";
import type { FormValues } from "./profileModel";

interface ProfileFormProps {
  values: FormValues;
  submitting: boolean;
  onChange: (name: keyof FormValues, value: string) => void;
  onSubmit: (values: FormValues) => void;
}

export function ProfileForm({ values, submitting, onChange, onSubmit }: ProfileFormProps) {
  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onSubmit(values);
  };

  return (
    <section className="question-card" aria-labelledby="form-title">
      <div className="card-heading">
        <span className="step-badge">STEP 1</span>
        <div><h2 id="form-title">내 조건 입력</h2><p><span aria-hidden="true">*</span> 표시는 필수 항목입니다.</p></div>
      </div>

      <form onSubmit={handleSubmit}>
        <div className="form-grid">
          <fieldset className="field field-wide">
            <legend>현재 학적 <span aria-label="필수">*</span></legend>
            <div className="choice-grid choice-grid-four">
              {[
                ["enrolled", "재학생"],
                ["new", "신·편입생"],
                ["leave", "휴학생"],
                ["graduated", "졸업생"]
              ].map(([value, label]) => (
                <label className="choice" key={value}>
                  <input
                    type="radio"
                    name="studentStatus"
                    value={value}
                    checked={values.studentStatus === value}
                    onChange={(event) => onChange("studentStatus", event.target.value)}
                    required
                  />
                  <span>{label}</span>
                </label>
              ))}
            </div>
          </fieldset>

          <label className="field">
            <span>나이 <b aria-label="필수">*</b></span>
            <div className="input-with-unit">
              <input
                name="age"
                type="number"
                min="14"
                max="100"
                placeholder="예: 23"
                value={values.age}
                onChange={(event) => onChange("age", event.target.value)}
                required
              />
              <em>세</em>
            </div>
          </label>

          <label className="field">
            <span>국적 <b aria-label="필수">*</b></span>
            <select name="citizenship" value={values.citizenship} onChange={(event) => onChange("citizenship", event.target.value)} required>
              <option value="">선택해주세요</option>
              <option value="KR">대한민국</option>
              <option value="other">그 외</option>
            </select>
          </label>

          <label className="field">
            <span>학자금 지원구간</span>
            <select name="incomeBracket" value={values.incomeBracket} onChange={(event) => onChange("incomeBracket", event.target.value)}>
              <option value="unknown">모름 / 아직 산정 전</option>
              {Array.from({ length: 10 }, (_, index) => index + 1).map((bracket) => (
                <option value={bracket} key={bracket}>{bracket}구간</option>
              ))}
            </select>
          </label>

          <label className="field">
            <span>직전 학기 백분위</span>
            <div className="input-with-unit">
              <input
                name="gradeScore"
                type="number"
                min="0"
                max="100"
                placeholder="모르면 비워두기"
                value={values.gradeScore}
                onChange={(event) => onChange("gradeScore", event.target.value)}
              />
              <em>점</em>
            </div>
          </label>

          <fieldset className="field field-wide">
            <legend>주거 상황</legend>
            <div className="choice-grid choice-grid-three">
              {[
                ["withParents", "부모님과 거주"],
                ["separateRent", "따로 월세 거주"],
                ["other", "그 외 / 모름"]
              ].map(([value, label]) => (
                <label className="choice" key={value}>
                  <input
                    type="radio"
                    name="housing"
                    value={value}
                    checked={values.housing === value}
                    onChange={(event) => onChange("housing", event.target.value)}
                  />
                  <span>{label}</span>
                </label>
              ))}
            </div>
          </fieldset>

          <label className="field">
            <span>본인 명의 주택 보유</span>
            <select name="ownsHome" value={values.ownsHome} onChange={(event) => onChange("ownsHome", event.target.value)}>
              <option value="unknown">모름 / 선택 안 함</option>
              <option value="false">없음</option>
              <option value="true">있음</option>
            </select>
          </label>

          <label className="field">
            <span>K-패스 참여 지역 거주</span>
            <select name="participatingRegion" value={values.participatingRegion} onChange={(event) => onChange("participatingRegion", event.target.value)}>
              <option value="unknown">모름 / 확인 필요</option>
              <option value="true">예</option>
              <option value="false">아니오</option>
            </select>
          </label>

          <label className="field field-wide">
            <span>찾고 싶은 혜택 <small>(선택)</small></span>
            <input
              name="query"
              type="text"
              maxLength={300}
              placeholder="예: 통학 교통비와 월세 부담을 줄이고 싶어요"
              value={values.query}
              onChange={(event) => onChange("query", event.target.value)}
            />
            <small className="field-help">배포 환경에서는 크롤링한 공식 원문을 벡터 검색해 관련 혜택을 먼저 보여줍니다.</small>
          </label>
        </div>

        <div className="form-notice">
          <span aria-hidden="true">i</span>
          <p>입력값은 현재 브라우저에서 판정에만 사용되며, 로그인하지 않은 경우 서버나 데이터베이스에 저장하지 않습니다.</p>
        </div>
        <button className="button button-primary button-full" type="submit" disabled={submitting}>
          {submitting ? "혜택을 찾는 중…" : <>내 혜택 결과 보기 <span aria-hidden="true">→</span></>}
        </button>
      </form>
    </section>
  );
}
