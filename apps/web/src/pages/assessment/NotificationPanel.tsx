import type { Scholarship } from '../../domain/types';

interface Notice {
  key:string;
  label:string;
  target:Scholarship;
}

export function NotificationPanel({notices,preview,onOpen}:{
  notices: Notice[];
  preview?: Scholarship;
  onOpen: (notice:Notice)=>void;
}) {
  return <>
        <h3>새 소식 {notices.length}건</h3>
        <p>이용 중이거나 다시 방문하면 학교 공지 변경과 7일 이내 마감을 확인해요.</p>
        {!notices.length && <p>아직 새 알림이 없어요.</p>}
        {notices.map(n=><button className="ku-open ku-notice" key={n.key} onClick={()=>onOpen(n)}>{n.label}<b>공고 확인 →</b></button>)}
        {preview && <div className="ku-hint"><strong>알림 미리보기</strong><b>{preview.name}</b>
          <span>새 모집 공고가 게시되면 이곳에서 확인할 수 있어요. 실제 새 공고가 아닌 예시예요.</span>
          <a href={preview.history[0].url} target="_blank" rel="noreferrer">기존 공고 보기 ↗</a></div>}
  </>;
}
