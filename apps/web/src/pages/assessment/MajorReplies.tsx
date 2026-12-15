import { useEffect, useState } from 'react';
import { requestMajors } from '../../shared/api/client';

export function MajorReplies({value, choose}: {value:string; choose:(name:string)=>void}) {
  const query = value.trim();
  const [result,setResult] = useState<{query:string; names:string[] | null}>();
  useEffect(()=>{
    if (query.length<2 || query.length>40) return;
    let active = true;
    const timer = window.setTimeout(async()=>{
      const rows = await requestMajors(query).catch(()=>null);
      if (active) setResult({query,names:rows?.map(item=>item.name) ?? null});
    },250);
    return ()=>{active=false; window.clearTimeout(timer);};
  },[query]);
  if (query.length>40) return null;
  if (query.length<2) return <p className="composer-hint">학과명을 두 글자 이상 입력하면 후보를 보여드려요.</p>;
  if (result?.query!==query) return <p role="status" className="composer-hint">학과를 찾고 있어요…</p>;
  if (!result.names?.length) return <p role="status" className="composer-hint">{result.names ?
    '일치하는 학과가 없어요. 학과명 일부로 다시 찾아보세요.' : '자동완성이 지연되고 있어요. 학과명을 직접 보내셔도 돼요.'}</p>;
  return <div className="suggested-replies" role="group" aria-label="학과 검색 결과">
    {result.names.map(name=><button key={name} type="button" className="suggested-reply" onClick={()=>choose(name)}>{name}</button>)}
  </div>;
}
