import type { ChatTurn } from '../../domain/types';
export function ChatResponse({ turn }: { turn: ChatTurn }) {
  if (turn.generated) return <div className="chat-response generated-answer">
    {turn.paragraphs?.map(({text,sourceIds}, i) => <p key={i}
      {...(turn.kind==='question' && i===turn.paragraphs!.length-1 ? {role:'heading','aria-level':2} : {})}
      style={{animationDelay:Math.min(180,i*50)+'ms'}}>
      {text}
      {sourceIds.map(id => {
        const source = turn.sources?.find(s=>s.id===id);
        return source && <a key={id} href={source.url} className="citation" target="_blank" rel="noopener noreferrer"
          aria-label={(turn.sources!.indexOf(source)+1)+' '+source.name+' 공식 근거'} title={source.name}>{turn.sources!.indexOf(source)+1}</a>;
      })}
    </p>)}
  </div>;
  if (turn.scholarships) {
    const [lead,...lines]=turn.message.split('\n');
    return <div className="chat-response ku-answer">
      <strong>{lead}</strong>
      {lines.filter(Boolean).map((line,i)=><p key={i} className={turn.scholarships?.some(c=>c.name===line)?'ku-subtitle':undefined}>{line}</p>)}
    </div>;
  }
  if (!turn.blocks?.length) return turn.kind === 'question' ? null : <p className="chat-response">{turn.message}</p>;
  return <div className="chat-response answer-blocks">
    {turn.blocks.map(({ type, title, lines }, index) => <div key={index} className={`answer-block answer-${type}`}>
      <strong>{title}</strong>
      {type === 'application' && lines.length > 1
        ? <><p>{lines[0]}</p><ol>{lines.slice(1).map((step, i) => <li key={i}>{step}</li>)}</ol></>
        : lines.length > 1 && ['documents', 'eligibility'].includes(type)
        ? <ul>{lines.map((line, i) => <li key={i}>{line}</li>)}</ul>
        : lines.map((line, i) => <p key={i}>{line}</p>)}
    </div>)}
  </div>;
}
