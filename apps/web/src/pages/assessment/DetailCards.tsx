import type {ChatTurn, DetailItem} from '../../domain/types';

const status = {met:'충족',unmet:'불충족',review:'추가 확인',history:'지난 모집',source:'공식 자료'};

function Evidence({item,turn}:{item:DetailItem;turn:ChatTurn}) {
  const source=turn.sources?.find(s=>item.sourceIds.includes(s.id));
  const link=item.url ?? source?.url;
  if(!link?.startsWith('https://')) return null;
  return <details className="detail-proof">
    <summary>{item.location ?? '근거'} 보기{item.method==='ocr' && ' · 이미지 문자 인식'}</summary>
    <p>{source?.name ?? item.label}</p>
    {item.value.length>108 && <blockquote>{item.value}</blockquote>}
    <a href={link} target="_blank" rel="noopener noreferrer">{item.document ?? '공식 원문'} ↗</a>
    {source && source.url!==link && <a href={source.url} target="_blank" rel="noopener noreferrer">공고 보기 ↗</a>}
  </details>;
}

type Block=NonNullable<ChatTurn['components']>[number];

function Value({value}:{value:string}) {
  const pairs=value.split(' | ').map(part=>part.match(/^([^ ]{1,12})\s+(.+)$/));
  if(pairs.length>=3 && pairs.every(Boolean)) return <dl className="detail-fields">
    {pairs.slice(0,6).map((pair,i)=>pair && <div key={i}><dt>{pair[1]}</dt><dd>{pair[2]}</dd></div>)}
  </dl>;
  const visible=value.length>108 ? value.slice(0,108).replace(/\s+\S*$/,'')+'…' : value;
  return <p>{visible}</p>;
}

function Card({block,turn}:{block:Block;turn:ChatTurn}) {
  const items=block.items ?? [];
  const split=['variants','compare','quota'].includes(block.type);
  const List=block.type==='steps'?'ol':'ul';
  return <section className={'detail-card detail-'+block.type} aria-label={block.label}>
    <h3>{block.label}</h3>
    <List className={split?'detail-grid':''}>{items.map((item,i)=>
      <li key={i}>
        <div className="detail-heading">
          <strong>{item.label.replace(/\s*\([^()]{12,}\)\s*$/, "")}</strong>
          {item.status!=='source' && <span data-status={item.status}>{status[item.status]}</span>}
        </div>
        <Value value={item.value}/>
        <Evidence item={item} turn={turn}/>
      </li>)}</List>
  </section>;
}

export function DetailCards({turn}:{turn:ChatTurn}) {
  const cards=turn.components?.filter(c=>c.items?.length).slice(0,4);
  if(!cards?.length) return null;
  return <div className="detail-stack">
    {cards.slice(0,2).map(c=><Card key={c.type+c.label} block={c} turn={turn}/>)}
    {cards.length>2 && <details><summary>세부 항목 {cards.length-2}개 더 보기</summary>
      {cards.slice(2).map(c=><Card key={c.type+c.label} block={c} turn={turn}/>)}
    </details>}
  </div>;
}
