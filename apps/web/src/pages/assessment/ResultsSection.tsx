import { useMemo } from "react";
import { ResultCard } from "./ResultCard";
import type { EligibilityStatus, EvaluatedBenefit } from "../../domain/types";

export type ResultFilter = "all" | EligibilityStatus;

interface AiExplanationState {
  loading: boolean;
  visible: boolean;
  label: string;
  text: string;
}

interface ResultsSectionProps {
  results: EvaluatedBenefit[];
  filter: ResultFilter;
  aiExplanation: AiExplanationState;
  apiNotice: string;
  onFilterChange: (filter: ResultFilter) => void;
  onExplain: () => void;
}

export function ResultsSection({
  results,
  filter,
  aiExplanation,
  apiNotice,
  onFilterChange,
  onExplain
}: ResultsSectionProps) {
  const counts = useMemo(() => results.reduce((summary, item) => {
    summary[item.status] += 1;
    return summary;
  }, { eligible: 0, needs_review: 0, ineligible: 0 }), [results]);

  const filteredResults = useMemo(
    () => filter === "all" ? results : results.filter((item) => item.status === filter),
    [filter, results]
  );

  const tabs: Array<{ value: ResultFilter; label: string; count: number }> = [
    { value: "all", label: "전체", count: results.length },
    { value: "eligible", label: "지원 가능", count: counts.eligible },
    { value: "needs_review", label: "확인 필요", count: counts.needs_review },
    { value: "ineligible", label: "지원 어려움", count: counts.ineligible }
  ];

  return (
    <section className="results-section" id="results" aria-live="polite" aria-busy={aiExplanation.loading}>
      <div className="results-heading">
        <div>
          <p className="eyebrow">YOUR RESULTS</p>
          <h2>조건에 따른 탐색 결과</h2>
          <p>지원 가능 {counts.eligible}개, 추가 확인 {counts.needs_review}개를 찾았습니다.</p>
        </div>
        <button className="button button-secondary" type="button" onClick={onExplain} disabled={aiExplanation.loading}>
          {aiExplanation.loading ? "설명 생성 중…" : "AI로 결과 쉽게 설명"}
        </button>
      </div>

      {apiNotice && <p className="api-notice" role="status">{apiNotice}</p>}

      <div className="result-tabs" role="group" aria-label="결과 상태 필터">
        {tabs.map((tab) => (
          <button
            type="button"
            className={filter === tab.value ? "active" : ""}
            aria-pressed={filter === tab.value}
            onClick={() => onFilterChange(tab.value)}
            key={tab.value}
          >
            {tab.label} <span>{tab.count}</span>
          </button>
        ))}
      </div>

      {aiExplanation.visible && (
        <div className="ai-explanation">
          <div className="ai-explanation-heading">
            <span aria-hidden="true">✦</span><strong>AI 결과 설명</strong><em>{aiExplanation.label}</em>
          </div>
          <p>{aiExplanation.text}</p>
        </div>
      )}

      <div className="results-list">
        {filteredResults.map((result) => <ResultCard result={result} key={result.id} />)}
      </div>
      {filteredResults.length === 0 && (
        <div className="empty-state"><strong>이 상태의 결과가 없습니다.</strong><p>다른 탭을 선택하거나 입력 조건을 다시 확인해보세요.</p></div>
      )}
    </section>
  );
}
