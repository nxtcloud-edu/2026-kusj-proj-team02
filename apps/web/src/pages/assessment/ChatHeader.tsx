import type { ReactNode } from 'react';

export function ChatHeader({tools,busy,onEdit,onReset}:{
  tools:ReactNode;
  busy:boolean;
  onEdit:()=>void;
  onReset:()=>void;
}) {
  return <header className="conversation-header">
    <a href="/" className="conversation-brand">돈드림</a>
    <nav aria-label="대화 도구">
      {tools}
      <button className="chat-text-button" disabled={busy} onClick={onEdit}>내 조건 수정</button>
      <button className="chat-text-button" onClick={onReset}>새 대화</button>
    </nav>
  </header>;
}
