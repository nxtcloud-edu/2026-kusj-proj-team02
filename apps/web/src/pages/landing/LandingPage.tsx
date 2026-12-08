import '../../styles/conversation.css';
import '../../styles/introduction.css';

export function LandingPage() {
  return <div className="introduction">
    <a className="skip-link" href="#main">본문으로 바로가기</a>
    <header className="conversation-header"><a className="conversation-brand" href="/">돈드림</a><a className="chat-text-button" href="/app/">게스트로 시작</a></header>
    <main id="main" className="introduction-content">
      <p className="chat-muted">대학생을 위한 지원금·혜택 탐색</p>
      <h1>내 조건으로 찾고,<br />공식 안내로 확인해요.</h1>
      <p>흩어진 장학금과 생활 지원 정보를 한곳에서 살펴보세요. 필요한 질문에 답하면 지원 가능 여부와 이유, 공식 신청 경로를 함께 안내해요.</p>
      <a className="chat-primary" href="/app/">혜택 찾기</a>
      <p className="chat-muted">로그인 없이 체험할 수 있어요. 게스트 답변은 서버에 저장하지 않아요.</p>
      <section aria-labelledby="flow-title"><h2 id="flow-title">이렇게 이용해요</h2><ol><li><strong>기본 정보 알려주기</strong><p>학적·만 나이·국적을 입력해요.</p></li><li><strong>필요한 조건만 답하기</strong><p>후보 혜택에 필요한 질문만 확인해요. 모르는 내용은 건너뛸 수 있어요.</p></li><li><strong>추천과 공식 안내 확인하기</strong><p>지원 가능·확인 필요·지원 어려움과 판정 이유를 보고, 기관의 신청 안내로 이동해요.</p></li></ol></section>
      <section><h2>근거를 함께 보여드려요</h2><p>공식 출처와 정보 확인일을 결과마다 표시해요. 자격은 정해진 규칙으로 비교하고, AI는 결과를 쉽게 설명하는 데 사용해요.</p><p className="chat-muted">시연 데이터는 2026년 12월 6일 확인한 자료예요. 현재 접수 상태와 최종 자격은 반드시 공식 안내에서 다시 확인하세요.</p></section>
      <section><h2>돈드림을 만드는 팀</h2><p>김민세 · 설계와 백엔드<br />김도영 · 입력과 인증 화면<br />김누리한 · 추천 결과 화면<br />전민서 · 데이터베이스<br />한이소 · 추천과 공식 정보 수집</p></section>
    </main><footer className="introduction-footer">돈드림은 공식 기관을 대신하지 않으며, 최종 자격은 신청 기관에서 결정해요.</footer>
  </div>;
}
