import { useState } from 'react';
import { Flight } from './Flight';
import '../../styles/introduction.css';

const examples = [
  ['교내 장학금', '성적이 좋으면 어떤 장학금을 받을 수 있어?', '성적우수장학금을 살펴보세요. 학과 추천이 필요하니 소속 학과의 선발 기준도 함께 확인해 보세요.', '어떤 기준을 확인해야 해?', '학과 공지에서 직전 학기 이수 학점과 성적 기준을 먼저 확인해 보세요. 학과를 알려주시면 관련 공지를 찾아볼게요.'],
  ['생활비 지원', '수업이 없는 시간에 일할 수 있을까?', '국가근로장학금은 근로 시간에 따라 장학금을 지급해요. 희망 근로지의 모집 시간표를 수업 일정과 비교해 보세요.', '근로지마다 요구하는 조건이 달라?', '네. 예를 들어 지난 동계 모집에서 빅데이터사이언스학부행정실은 엑셀과 한글 문서 작성 능력을 요구했어요.'],
  ['교통비 혜택', '버스로 통학하는데 교통비를 아낄 수 있어?', '대중교통 이용액의 일부를 돌려받는 K-패스를 살펴보세요. 주민등록 주소지가 참여 지역인지 확인하는 게 첫 단계예요.', '어디에서 신청해?', '참여 카드사에서 K-패스 카드를 발급받고, K-패스 홈페이지나 앱에서 카드를 등록하면 돼요.'],
];

function Logo() {
  return <a className="dd-logo" href="/" aria-label="돈드림 홈">
    <svg width="35" height="35" viewBox="0 0 36 36" aria-hidden="true">
      <path fill="currentColor" d="M2 18C2 8 9 3 19 3s16 6 16 15-7 15-17 15q-4 0-8-2l-7 2 1-8q-2-3-2-7"/>
      <path d="M10 13l4 11 4-10 4 10 4-11M8 17h20" stroke="white" strokeWidth="2.7" strokeLinecap="round" strokeLinejoin="round" fill="none"/>
    </svg>돈드림
  </a>;
}

function Preview() {
  const [active, setActive] = useState(0);
  const [, question, answer, followup, detail] = examples[active];
  return <section id="preview" className="dd-section">
    <small>상담 미리보기</small>
    <h2>이런 질문도 괜찮아요</h2>
    <div className="dd-choices">{examples.map(([name], i) =>
      <button key={name} aria-pressed={active === i} onClick={() => setActive(i)}>{name}</button>)}</div>
    <div className="dd-demo" aria-live="polite">
      <div key={active}>
        <p>{question}</p>
        <div><strong>돈드림</strong>{answer}</div>
        <p>{followup}</p>
        <div><strong>돈드림</strong>{detail}</div>
      </div>
    </div>
    <p>상담 예시예요. 실제 모집 일정과 조건은 공식 공고에서 확인해 주세요.</p>
  </section>;
}

export function LandingPage() {
  return <div className="introduction">
    <a className="skip-link" href="#main">본문으로 바로가기</a>
    <header><div className="dd-wrap">
      <Logo />
      <nav aria-label="소개 페이지"><a href="#preview">상담 예시</a><a href="#how">이용 방법</a><a href="#faq">자주 묻는 질문</a></nav>
      <a className="dd-start" href="/app/">시작하기</a>
    </div></header>
    <main id="main">
      <section className="dd-sky">
        <div className="dd-wrap">
          <div className="dd-copy">
            <span className="dd-tag"><svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="m1 9 11-6 11 6-11 6zM5 13v4q7 6 14 0v-4l-7 4zM21 11h2v7h-2z"/></svg>대학생 맞춤 혜택 찾기</span>
            <h1>나에게 맞는 혜택,<br/><em>돈드림</em>에 물어봐요</h1>
            <p>우리 학교 장학금부터 생활비 지원까지.<br/>대화로 내 조건에 맞는 혜택과 신청 방법을 찾아보세요.</p>
            <a className="dd-go" href="/app/">혜택 찾기 <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M4 12h16m-7-7 7 7-7 7"/></svg></a>
            <span className="dd-free">로그인 없이 바로 시작할 수 있어요</span>
          </div>
          <Flight/>
        </div>
        <div className="dd-clouds" aria-hidden="true"/>
      </section>
      <Preview/>
      <section id="how" className="dd-section">
        <small>이용 방법</small><h2>궁금한 혜택부터 신청까지</h2>
        <ol className="dd-wrap">
          <li><strong>편하게 질문해요</strong>학과와 학년을 입력하거나, 찾고 있는 혜택을 바로 물어보세요.</li>
          <li><strong>추천 이유를 확인해요</strong>내 조건과 맞는 부분, 더 확인할 자격 조건을 나눠서 알려드려요.</li>
          <li><strong>공식 안내로 이동해요</strong>마감일과 필요한 서류를 살펴보고 주관기관에서 신청하세요.</li>
        </ol>
      </section>
      <section id="faq" className="dd-section">
        <small>도움말</small><h2>자주 묻는 질문</h2>
        <details><summary>어떤 학교와 지역의 혜택을 찾을 수 있나요?</summary>고려대학교 세종캠퍼스 장학금과 교내 프로그램을 먼저 안내해요. 요청하면 전국 공통 혜택과 서울·세종 지역 지원도 찾아볼 수 있어요.</details>
        <details><summary>추천받으면 바로 신청할 수 있나요?</summary>돈드림은 학교와 기관의 공식 자료를 바탕으로 조건을 비교하고 AI가 그 이유를 설명해요. 모집 예상은 지난 공고를 바탕으로 한 참고 정보예요. 최종 자격과 접수 여부는 주관기관의 최신 공고에서 확인해 주세요.</details>
        <details><summary>관심 장학금은 어떻게 확인하나요?</summary>장학금 카드에서 관심을 누르면 같은 기기로 다시 방문했을 때 관심 목록과 새 모집 소식을 살펴볼 수 있어요.</details>
        <details><summary>입력한 정보는 저장되나요?</summary>게스트 답변은 서버에 저장하지 않아요. 관심 목록과 알림 확인 기록은 이 기기에 남아요.</details>
      </section>
    </main>
    <footer><div className="dd-wrap"><Logo/><details><summary>돈드림을 만드는 팀</summary>김민세 · 설계와 백엔드<br/>김도영 · 대화 입력 화면<br/>김누리한 · 추천 결과 화면<br/>전민서 · 데이터베이스<br/>한이소 · 추천과 공식 정보 수집</details></div></footer>
  </div>;
}
