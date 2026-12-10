import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test } from 'vitest';
import contract from '../../../../../services/api/tests/fixtures/conversation-contract.json';
import type { ConversationProfile, EligibilityStatus, EvaluatedBenefit, RecommendResponse } from '../../domain/types';
import { ConversationResults } from './ConversationResults';

// 계약 fixture의 최종 추천 응답(4건: 지원 가능 1, 확인 필요 2, 지원 어려움 1)을 그대로 사용한다.
const response = contract.turns[3].response as unknown as RecommendResponse;
const profile: ConversationProfile = { age: 23, studentStatus: 'enrolled', citizenship: 'KR' };
const label: Record<EligibilityStatus, string> = { eligible: '지원 가능', needs_review: '확인 필요', ineligible: '지원 어려움' };
const find = (id: string): EvaluatedBenefit => response.results.find(item => item.id === id)!;

function card(item: EvaluatedBenefit, scope: Pick<typeof screen, 'getByRole'> = screen) {
  return scope.getByRole('button', { name: name => name.includes(label[item.status]) && name.includes(item.name) });
}
function renderResults(value: RecommendResponse = response) {
  return render(<ConversationResults response={value} profile={profile} query="통학 교통비" />);
}

describe('추천 결과 카드와 상세', () => {
  beforeEach(() => {
    HTMLDialogElement.prototype.showModal = function () { this.setAttribute('open', ''); };
    HTMLDialogElement.prototype.close = function () { this.removeAttribute('open'); };
  });
  afterEach(cleanup);

  test('세 판정 상태를 서버 순서대로 보여주고 건수를 표시한다', () => {
    renderResults();
    const names = screen.getAllByRole('button').filter(button => button.classList.contains('conversation-card'));
    expect(names).toHaveLength(response.results.length);
    response.results.forEach((item, index) => expect(names[index]).toBe(card(item)));
    expect(screen.getByText('4개 / 전체 4개')).toBeInTheDocument();
    expect(screen.getByText('지원 가능 1 · 확인 필요 2 · 지원 어려움 1')).toBeInTheDocument();
  });

  test('각 카드에서 기관 확인일과 신청 상태에 맞는 공식 링크를 제공한다', () => {
    renderResults();
    const open = find('k-pass');
    const openRow = card(open).closest('article')!;
    expect(within(card(open)).getByText(`기관 확인일 ${open.verifiedAt}`)).toBeInTheDocument();
    expect(within(openRow).getByRole('link', { name: '공식 신청 안내' })).toHaveAttribute('href', open.applyUrl);

    const closed = find('youth-rent-2026');
    const closedRow = card(closed).closest('article')!;
    expect(within(closedRow).getByRole('link', { name: '기관 원문 보기' })).toHaveAttribute('href', closed.officialUrl);
  });

  test('카드 요약은 실제 탈락·확인 사유를 보여준다', () => {
    renderResults();
    // 지원 어려움: 신청 기간 종료(fail)가 다른 확인 필요 항목에 가려지지 않는다.
    expect(within(card(find('youth-rent-2026'))).getByText('현재 공고의 신청 기간 종료')).toBeInTheDocument();
    expect(within(card(find('youth-rent-2026'))).getByText('접수 마감')).toBeInTheDocument();
    // 확인 필요: 기관의 최종 심사가 필요한 수동 확인 항목을 보여준다.
    expect(within(card(find('national-scholarship-1'))).getByText(find('national-scholarship-1').manualChecks[0])).toBeInTheDocument();
    // 지원 가능: 모든 조건이 충족이므로 혜택 설명을 보여준다.
    expect(within(card(find('k-pass'))).getByText(find('k-pass').benefit)).toBeInTheDocument();
  });

  test('확인 필요 상세는 확인 사유·서류·점수·확인일과 공식 링크를 제공한다', () => {
    renderResults();
    const item = find('national-scholarship-1');
    fireEvent.click(card(item));
    const detail = screen.getByRole('dialog', { name: '혜택 상세' });
    expect(within(detail).getByText(item.manualChecks[0])).toBeInTheDocument();
    item.documents.forEach(document => expect(within(detail).getByText(new RegExp(document.replace(/[()]/g, '\\$&')))).toBeInTheDocument());
    expect(within(detail).getByRole('heading', { name: `추천 점수 ${item.recommendationScore}점` })).toBeInTheDocument();
    expect(within(detail).getByText(/조건 충족: 25/)).toBeInTheDocument();
    expect(within(detail).getByText(`기관 정보 확인일 ${item.verifiedAt}`)).toBeInTheDocument();
    const official = within(detail).getByRole('link', { name: '기관 원문 보기' });
    const apply = within(detail).getByRole('link', { name: '공식 신청 안내' });
    expect(official).toHaveAttribute('href', item.officialUrl);
    expect(apply).toHaveAttribute('href', item.applyUrl);
    [official, apply].forEach(link => { expect(link).toHaveAttribute('target', '_blank'); expect(link).toHaveAttribute('rel', 'noopener noreferrer'); });
    // 이 혜택에는 수집된 근거가 없으므로 다른 혜택의 근거를 보여주지 않는다.
    expect(within(detail).queryByRole('link', { name: '공식 근거 원문' })).not.toBeInTheDocument();
  });

  test('근거는 선택한 혜택의 것만 중복 없이 보여준다', () => {
    const [hit] = response.evidence!;
    renderResults({ ...response, evidence: [hit, { ...hit }, { ...hit, benefitSlug: 'national-work-study', chunkId: 'other', sourceUrl: 'https://example.test/other' }] });
    fireEvent.click(card(find('k-pass')));
    const links = within(screen.getByRole('dialog', { name: '혜택 상세' })).getAllByRole('link', { name: '공식 근거 원문' });
    expect(links).toHaveLength(1);
    expect(links[0]).toHaveAttribute('href', hit.sourceUrl);
  });

  test('접수가 끝난 공고는 신청 링크 없이 기관 원문만 연다', () => {
    renderResults();
    fireEvent.click(card(find('youth-rent-2026')));
    const detail = screen.getByRole('dialog', { name: '혜택 상세' });
    expect(within(detail).queryByRole('link', { name: '공식 신청 안내' })).not.toBeInTheDocument();
    expect(within(detail).getByRole('link', { name: '기관 원문 보기' })).toHaveAttribute('href', find('youth-rent-2026').officialUrl);
    expect(within(detail).getByText('현재 공고의 신청 기간 종료')).toBeInTheDocument();
  });

  test('두 결과 메시지가 각자 필터를 유지하고 상세를 닫으면 같은 카드로 포커스가 돌아온다', () => {
    render(<><ConversationResults response={response} profile={profile} query="" /><ConversationResults response={response} profile={profile} query="" /></>);
    const [first, second] = screen.getAllByRole('region', { name: '추천 결과' });
    fireEvent.click(within(first).getByRole('button', { name: '필터·정렬' }));
    const filter = screen.getByRole('dialog', { name: '이 답변의 필터·정렬' });
    fireEvent.click(within(filter).getByRole('button', { name: '교통' }));
    fireEvent.click(within(filter).getByRole('button', { name: '이 응답에 적용' }));
    expect(within(first).getByText('1개 / 전체 4개')).toBeInTheDocument();
    expect(within(first).getByRole('button', { name: '교통 ×' })).toBeInTheDocument();
    expect(within(second).getByText('4개 / 전체 4개')).toBeInTheDocument();

    // 마우스 클릭이 버튼에 포커스를 주지 않는 브라우저(Safari)와 같은 조건으로 연다.
    const target = card(find('national-work-study'), within(second));
    expect(document.activeElement).not.toBe(target);
    fireEvent.click(target);
    fireEvent.click(within(screen.getByRole('dialog', { name: '혜택 상세' })).getByRole('button', { name: '대화로 돌아가기' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(document.activeElement).toBe(target);
    expect(within(first).getByText('1개 / 전체 4개')).toBeInTheDocument();
    expect(within(second).getByText('4개 / 전체 4개')).toBeInTheDocument();
  });
});
