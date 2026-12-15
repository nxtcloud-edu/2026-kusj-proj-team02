import type {Scholarship} from '../../domain/types';

export function group(card: Scholarship) {
  if (card.resultGroup) return ({
    open:"신청 가능", review:"접수 중 · 자격 확인", unverified:"추가 확인", alternative:"관련 대안",
    excluded:"조건 불충족", past:"지난 모집", upcoming:"접수 예정", forecast:"다음 모집"
  } as Record<string,string>)[card.resultGroup] || "추가 확인";
  if (card.eligibility === '조건 불충족') return '조건 불충족';
  if (card.category==='프로그램' && !card.matchNote) return '프로그램';
  if (card.matchNote) return '관련 대안';
  if (card.status === '접수 중') return '접수 중';
  if (card.status === '접수 예정') return '접수 예정';
  if (card.estimate || card.additional?.length) return '다음 모집';
  return ['마감','과거 이력'].includes(card.status) ? '지난 모집' : '확인 필요';
}
