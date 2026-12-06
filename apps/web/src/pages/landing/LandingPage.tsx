import { useEffect } from "react";
import { Brand } from "../../shared/ui/Brand";

function useRevealOnScroll(): void {
  useEffect(() => {
    document.documentElement.classList.add("js");
    const elements = document.querySelectorAll<HTMLElement>(".reveal");
    if (!("IntersectionObserver" in window)) {
      elements.forEach((element) => element.classList.add("revealed"));
      return;
    }

    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("revealed");
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.15 });

    elements.forEach((element) => observer.observe(element));
    return () => observer.disconnect();
  }, []);
}

export function LandingPage() {
  useRevealOnScroll();

  return (
    <>
      <a className="skip-link" href="#main">본문으로 바로가기</a>
      <header className="site-header shell">
        <Brand />
        <a className="button button-small button-ghost" href="/app/">로그인 없이 체험</a>
      </header>

      <main id="main">
        <section className="hero shell">
          <div className="hero-copy reveal">
            <p className="eyebrow">대학생 지원금·혜택 탐색</p>
            <h1>놓치던 혜택을<br /><span>내 조건에 맞게.</span></h1>
            <p className="hero-lede">
              흩어진 지원 정보를 몇 가지 질문으로 좁히고, 왜 받을 수 있는지와
              어디서 신청하는지까지 한 번에 확인하세요.
            </p>
            <div className="hero-actions">
              <a className="button button-primary" href="/app/">3분 진단 시작하기 <span aria-hidden="true">→</span></a>
              <a className="text-link" href="#trust">판정 방식 보기</a>
            </div>
            <ul className="trust-inline" aria-label="서비스 핵심 원칙">
              <li><span aria-hidden="true">✓</span> 회원가입 불필요</li>
              <li><span aria-hidden="true">✓</span> 입력 정보 미저장</li>
              <li><span aria-hidden="true">✓</span> 공식 출처 연결</li>
            </ul>
          </div>

          <div className="hero-visual reveal" aria-label="추천 결과 미리보기">
            <div className="visual-orbit visual-orbit-one" />
            <div className="visual-orbit visual-orbit-two" />
            <article className="preview-card preview-card-main">
              <div className="preview-topline">
                <span className="status-dot" />
                <span>맞춤 진단 완료</span>
                <span className="preview-count">4개</span>
              </div>
              <h2>민세님이 확인할 혜택</h2>
              <div className="mini-result">
                <div className="mini-icon">장</div>
                <div><strong>국가근로장학금</strong><span>지원 가능성이 높아요</span></div>
                <span className="pill pill-eligible">지원 가능</span>
              </div>
              <div className="mini-result">
                <div className="mini-icon mini-icon-blue">교</div>
                <div><strong>K-패스</strong><span>만 19세 이상 · 상시 신청</span></div>
                <span className="pill pill-eligible">지원 가능</span>
              </div>
              <div className="preview-footer">
                <span>공식 출처 기준</span>
                <strong>2026.12.06 확인</strong>
              </div>
            </article>
            <article className="preview-float preview-float-top">
              <span className="float-label">절약 가능성</span>
              <strong>월 교통비 30%</strong>
            </article>
            <article className="preview-float preview-float-bottom">
              <span className="float-check" aria-hidden="true">✓</span>
              <div><strong>판정 근거 공개</strong><span>추측 없이 조건별 확인</span></div>
            </article>
          </div>
        </section>

        <section className="metric-strip" aria-label="서비스 특징">
          <div className="shell metric-grid">
            <div><strong>3분</strong><span>평균 진단 흐름</span></div>
            <div><strong>3단계</strong><span>가능 · 확인 필요 · 어려움</span></div>
            <div><strong>100%</strong><span>공식 출처 표시</span></div>
            <div><strong>0건</strong><span>개인정보 서버 저장</span></div>
          </div>
        </section>

        <section className="section shell" id="trust">
          <div className="section-heading">
            <p className="eyebrow">HOW IT WORKS</p>
            <h2>추천보다 중요한 건<br />납득할 수 있는 근거입니다.</h2>
          </div>
          <div className="feature-grid">
            <article className="feature-card">
              <span className="feature-number">01</span>
              <div className="feature-icon" aria-hidden="true">⌁</div>
              <h3>최소 정보만 질문</h3>
              <p>나이, 학적, 소득구간처럼 판정에 필요한 정보만 브라우저에서 사용합니다.</p>
            </article>
            <article className="feature-card feature-card-accent">
              <span className="feature-number">02</span>
              <div className="feature-icon" aria-hidden="true">◎</div>
              <h3>규칙으로 먼저 판정</h3>
              <p>AI의 추측이 아니라 검증 가능한 조건식으로 후보와 탈락 이유를 구분합니다.</p>
            </article>
            <article className="feature-card">
              <span className="feature-number">03</span>
              <div className="feature-icon" aria-hidden="true">↗</div>
              <h3>공식 경로로 연결</h3>
              <p>기준일, 필요 서류, 공식 안내와 신청 링크를 결과마다 함께 제공합니다.</p>
            </article>
          </div>
        </section>

        <section className="section shell ai-section">
          <div>
            <p className="eyebrow">AI ASSISTED, RULE GROUNDED</p>
            <h2>AI는 판정을 바꾸지 않고<br />결과를 쉽게 설명합니다.</h2>
            <p>민감한 키는 브라우저에 두지 않습니다. 선택한 결과만 Lambda를 거쳐 AI에 전달하며, 자격 상태는 규칙 엔진이 정한 그대로 유지됩니다.</p>
          </div>
          <div className="ai-flow" aria-label="AI 처리 구조">
            <div><span>1</span><strong>조건 입력</strong><small>브라우저</small></div>
            <i aria-hidden="true">→</i>
            <div><span>2</span><strong>규칙 판정</strong><small>결정론적</small></div>
            <i aria-hidden="true">→</i>
            <div><span>3</span><strong>쉬운 설명</strong><small>Lambda + AI</small></div>
          </div>
        </section>

        <section className="cta-section">
          <div className="shell cta-inner">
            <div>
              <p className="eyebrow eyebrow-light">READY WHEN YOU ARE</p>
              <h2>지금 내 조건으로 확인해보세요.</h2>
            </div>
            <a className="button button-light" href="/app/">로그인 없이 시작하기 <span aria-hidden="true">→</span></a>
          </div>
        </section>
      </main>

      <footer className="site-footer shell">
        <Brand ariaLabel="돈드림 소개 홈" />
        <p>결과는 참고용이며 최종 자격은 반드시 해당 기관의 공식 안내에서 확인하세요.</p>
        <span>데이터 기준일 2026.12.06</span>
      </footer>
    </>
  );
}
