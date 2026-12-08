import { useState } from 'react';
import type { useAuth } from './useAuth';

export function AccountView({ onClose, auth }: { onClose: () => void; auth: ReturnType<typeof useAuth> }) {
  const { loggedIn, handleAuth, authError, continueAsGuest } = auth;
  const [consent, setConsent] = useState(false);
  return <div className="account-view">
    <header className="account-header"><a className="conversation-brand" href="/">돈드림</a><nav><button className="chat-text-button" onClick={onClose}>혜택 찾기</button><button className="chat-text-button" onClick={onClose}>추천 결과</button><span className="chat-muted">{loggedIn ? '내 계정' : '게스트'}</span></nav></header>
    <main className="account-content">
      <h1 tabIndex={-1} data-autofocus>{consent ? '조건을 프로필에 저장할까요?' : loggedIn ? '내 프로필' : '어떻게 시작할까요?'}</h1>
      {consent ? <><p>로그인한 계정에 입력 조건을 보관해 다음 진단에서 다시 사용할 수 있는 기능을 준비하고 있어요.</p><section><h2>저장 전 확인</h2><h3>저장할 항목</h3><p>학적·만 나이·국적, 답변한 생활 조건과 학자금 지원구간</p><h3>이용 목적</h3><p>다음 대화에서 같은 조건으로 혜택을 찾는 데 사용해요.</p></section><p role="status" className="chat-muted">현재는 저장 기능을 준비 중이며, 이 화면에서 입력 조건을 저장하지 않습니다.</p><div className="detail-actions"><button className="chat-primary" disabled>동의하고 저장</button><button className="chat-text-button" onClick={() => setConsent(false)}>저장하지 않고 돌아가기</button></div></>
      : loggedIn ? <><div><p className="chat-muted">저장 상태</p><strong>프로필 저장 기능 준비 중</strong></div><section><h2>추천에 쓰는 조건</h2><h3>학적과 생활 조건</h3><p>학적, 거주 형태와 학자금 지원구간을 사용해요.</p><h3>저장 관리</h3><p>저장 기능이 제공되면 별도 동의를 받고 조건을 보관해요.</p></section><button className="chat-secondary" onClick={() => setConsent(true)}>저장 동의 보기</button><div className="detail-actions"><button className="chat-text-button" onClick={() => void handleAuth()}>로그아웃</button><button className="chat-text-button" onClick={onClose}>추천 대화로 돌아가기</button></div></>
      : <><p>게스트도 추천부터 공식 신청 안내까지 확인할 수 있어요.</p><section><h2>이용 방법</h2><h3>게스트</h3><p>지금 입력한 조건으로 추천을 둘러봐요.</p><h3>로그인</h3><p>로그인 후에도 입력 조건은 자동 저장하지 않아요. 프로필 저장 기능은 준비 중이에요.</p></section><div className="detail-actions"><button className="chat-primary" onClick={() => { continueAsGuest(); onClose(); }}>게스트로 시작</button><button className="chat-secondary" onClick={() => void handleAuth()}>로그인</button></div><p className="chat-muted">게스트 입력은 서버에 저장되지 않아요. 로그인 후에도 프로필 저장에 동의할 때만 보관해요.</p></>}
      {authError && <p className="chat-error" role="alert">{authError}</p>}
    </main>
  </div>;
}
