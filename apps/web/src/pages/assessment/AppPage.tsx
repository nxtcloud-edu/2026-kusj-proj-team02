import { useCallback, useState } from "react";
import { Brand } from "../../shared/ui/Brand";
import { BENEFITS } from "../../domain/benefits/catalog";
import { evaluateBenefits } from "../../domain/eligibility/evaluate";
import { useAuth } from "../../shared/auth/useAuth";
import { requestAiExplanation, requestRecommendations } from "../../shared/api/client";
import type { Evidence, EvaluatedBenefit, Profile } from "../../domain/types";
import { ProfileForm } from "./ProfileForm";
import { DEMO_FORM_VALUES, INITIAL_FORM_VALUES, toProfile, type FormValues } from "./profileModel";
import { ResultsSection, type ResultFilter } from "./ResultsSection";

const EMPTY_AI_EXPLANATION = { loading: false, visible: false, label: "", text: "" };

export function AppPage() {
  const { loggedIn, handleAuth } = useAuth();
  const [formValues, setFormValues] = useState<FormValues>(INITIAL_FORM_VALUES);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [results, setResults] = useState<EvaluatedBenefit[]>([]);
  const [evidence, setEvidence] = useState<Evidence[]>([]);
  const [filter, setFilter] = useState<ResultFilter>("all");
  const [submitting, setSubmitting] = useState(false);
  const [apiNotice, setApiNotice] = useState("");
  const [aiExplanation, setAiExplanation] = useState(EMPTY_AI_EXPLANATION);

  const runRecommendation = useCallback(async (values: FormValues) => {
    const nextProfile = toProfile(values);
    setSubmitting(true);
    setApiNotice("");
    setAiExplanation(EMPTY_AI_EXPLANATION);

    let nextResults = evaluateBenefits(BENEFITS, nextProfile);
    let nextEvidence: Evidence[] = [];
    try {
      const remote = await requestRecommendations(nextProfile, values.query.trim());
      if (remote?.results?.length) {
        nextResults = remote.results;
        nextEvidence = remote.evidence ?? [];
      } else if (!window.CAMPUS_FIT_CONFIG?.apiBaseUrl) {
        setApiNotice("현재는 오프라인 시연 데이터로 판정했습니다.");
      }
    } catch (error: unknown) {
      console.warn("추천 API를 사용할 수 없어 내장 데모 데이터로 판정합니다.", error);
      setApiNotice("서버 연결이 원활하지 않아 오프라인 시연 데이터로 판정했습니다.");
    } finally {
      setProfile(nextProfile);
      setResults(nextResults);
      setEvidence(nextEvidence);
      setFilter("all");
      setSubmitting(false);
      requestAnimationFrame(() => document.getElementById("results")?.scrollIntoView({ behavior: "smooth", block: "start" }));
    }
  }, []);

  const handleFormChange = useCallback((name: keyof FormValues, value: string) => {
    setFormValues((current) => ({ ...current, [name]: value }));
  }, []);

  const handleDemo = () => {
    setFormValues(DEMO_FORM_VALUES);
    void runRecommendation(DEMO_FORM_VALUES);
  };

  const handleReset = () => {
    setFormValues(INITIAL_FORM_VALUES);
    setProfile(null);
    setResults([]);
    setEvidence([]);
    setFilter("all");
    setApiNotice("");
    setAiExplanation(EMPTY_AI_EXPLANATION);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleExplain = async () => {
    if (!profile || results.length === 0) return;
    setAiExplanation((current) => ({ ...current, loading: true }));

    try {
      const payloadResults = results.map(({ id, name, status, reasons, sourceNote, officialUrl }) => ({
        id,
        name,
        status,
        reasons,
        sourceNote,
        officialUrl
      }));
      const remote = await requestAiExplanation({ profile, results: payloadResults, evidence: evidence.slice(0, 6) });
      if (remote?.explanation) {
        setAiExplanation({ loading: false, visible: true, label: "Lambda + Amazon Bedrock", text: remote.explanation });
        return;
      }

      const topNames = results
        .filter((item) => item.status !== "ineligible")
        .slice(0, 2)
        .map((item) => item.name)
        .join(", ");
      setAiExplanation({
        loading: false,
        visible: true,
        label: "오프라인 시연용 설명",
        text: `${topNames || "현재 조건의 혜택"}을 우선 확인해보세요. ‘확인 필요’ 항목은 입력 정보가 부족하거나 기관의 별도 심사가 필요한 경우입니다. 신청 전 각 카드의 공식 안내에서 최신 조건과 기간을 다시 확인해야 합니다.`
      });
    } catch (error: unknown) {
      console.warn("AI 설명 요청에 실패했습니다.", error);
      setAiExplanation({
        loading: false,
        visible: true,
        label: "연결 오류",
        text: "AI 설명 서버에 연결하지 못했습니다. 규칙 판정 결과와 공식 출처는 그대로 확인할 수 있습니다."
      });
    }
  };

  return (
    <>
      <a className="skip-link" href="#main">본문으로 바로가기</a>
      <header className="app-header">
        <div className="shell app-header-inner">
          <Brand />
          <div className="header-actions">
            <span className="privacy-chip"><span aria-hidden="true">●</span> 게스트 입력 정보 미저장</span>
            <button className="button button-small button-secondary" type="button" onClick={() => void handleAuth()}>
              {loggedIn ? "로그아웃" : "로그인"}
            </button>
            <button className="button button-small button-ghost" type="button" onClick={handleReset}>처음부터</button>
          </div>
        </div>
      </header>

      <main id="main" className="shell app-main">
        <section className="app-intro">
          <div>
            <p className="eyebrow">PERSONAL CHECK</p>
            <h1>몇 가지만 알려주시면<br />맞는 혜택을 좁혀드릴게요.</h1>
            <p>모르는 항목은 그대로 두어도 됩니다. 그 경우 결과에 ‘확인 필요’로 표시합니다.</p>
          </div>
          <div className="demo-panel">
            <div><strong>발표 시연 모드</strong><span>예시 대학생 정보로 즉시 체험</span></div>
            <button className="button button-secondary button-small" type="button" onClick={handleDemo} disabled={submitting}>예시 입력</button>
          </div>
        </section>

        <div className="app-layout">
          <ProfileForm
            values={formValues}
            submitting={submitting}
            onChange={handleFormChange}
            onSubmit={(values) => void runRecommendation(values)}
          />
          <aside className="side-guide" aria-label="진단 안내">
            <div className="guide-card">
              <span className="guide-icon" aria-hidden="true">⌁</span>
              <h2>이렇게 판정해요</h2>
              <ol>
                <li><span>1</span><p><strong>구조화된 조건 비교</strong>나이·학적·구간을 공식 기준과 대조</p></li>
                <li><span>2</span><p><strong>불확실성 분리</strong>정보가 부족하면 임의 추정 없이 표시</p></li>
                <li><span>3</span><p><strong>공식 출처 재확인</strong>결과마다 신청 기관으로 바로 연결</p></li>
              </ol>
            </div>
            <div className="guide-footnote"><strong>AI 사용 원칙</strong><p>AI는 규칙 판정을 바꾸지 않고, 선택된 결과를 이해하기 쉽게 요약하는 데만 사용합니다.</p></div>
          </aside>
        </div>

        {results.length > 0 && (
          <ResultsSection
            results={results}
            filter={filter}
            aiExplanation={aiExplanation}
            apiNotice={apiNotice}
            onFilterChange={setFilter}
            onExplain={() => void handleExplain()}
          />
        )}
      </main>

      <footer className="app-footer shell">
        <p>본 서비스는 공식 기관을 대신하지 않으며 최종 자격·일정은 신청 전 반드시 원문에서 확인해야 합니다.</p>
        <a href="/">서비스 소개로 돌아가기</a>
      </footer>
    </>
  );
}
