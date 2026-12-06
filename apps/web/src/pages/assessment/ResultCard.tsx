import type { EligibilityStatus, EvaluatedBenefit, ReasonTone } from "../../domain/types";

const STATUS_META: Record<EligibilityStatus, { label: string; icon: string; className: string }> = {
  eligible: { label: "지원 가능", icon: "✓", className: "eligible" },
  needs_review: { label: "확인 필요", icon: "?", className: "review" },
  ineligible: { label: "지원 어려움", icon: "×", className: "ineligible" }
};

const REASON_ICONS: Record<ReasonTone, string> = {
  pass: "✓",
  pending: "!",
  fail: "×"
};

interface ResultCardProps {
  result: EvaluatedBenefit;
}

export function ResultCard({ result }: ResultCardProps) {
  const meta = STATUS_META[result.status];

  return (
    <article className={`result-card result-${meta.className}`}>
      <div className="result-card-top">
        <div className="result-title-wrap">
          <span className="result-category">{result.category}</span>
          <h3>{result.name}</h3>
          <p>{result.provider}</p>
        </div>
        <span className={`pill pill-${meta.className}`}><b>{meta.icon}</b>{meta.label}</span>
      </div>
      <p className="result-description">{result.summary}</p>
      <div className="result-highlight"><span>지원 내용</span><strong>{result.benefit}</strong></div>
      <div className="result-columns">
        <div>
          <h4>판정 근거</h4>
          <ul className="reason-list">
            {result.reasons.map((reason, index) => (
              <li className={`reason-${reason.tone}`} key={`${reason.text}-${index}`}>
                <span>{REASON_ICONS[reason.tone]}</span>{reason.text}
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h4>필요 서류</h4>
          <ul className="document-list">
            {result.documents.map((document) => <li key={document}>{document}</li>)}
          </ul>
        </div>
      </div>
      <div className="result-meta">
        <span><b>신청 기간</b>{result.period.label}</span>
        <span><b>기준일</b>{result.verifiedAt}</span>
      </div>
      <p className="source-note">{result.sourceNote}</p>
      <div className="result-actions">
        <a className="button button-secondary button-small" href={result.officialUrl} target="_blank" rel="noopener noreferrer">공식 안내 보기</a>
        <a className="button button-primary button-small" href={result.applyUrl} target="_blank" rel="noopener noreferrer">신청 경로 열기 <span aria-hidden="true">↗</span></a>
      </div>
    </article>
  );
}
