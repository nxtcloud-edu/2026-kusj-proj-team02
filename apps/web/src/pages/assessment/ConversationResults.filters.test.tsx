import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test } from 'vitest';
import contract from '../../../../../services/api/tests/fixtures/conversation-contract.json';
import type { ConversationProfile, RecommendResponse } from '../../domain/types';
import { ConversationResults } from './ConversationResults';

const response = contract.turns[3].response as unknown as RecommendResponse;
const profile: ConversationProfile = { age: 23, studentStatus: 'enrolled', citizenship: 'KR' };

function renderResults(value: RecommendResponse = response) {
  return render(<ConversationResults response={value} profile={profile} query="통학 교통비" />);
}
function cards(scope: Pick<typeof screen, 'getAllByRole'> = screen) {
  return scope.getAllByRole('button').filter(button => button.classList.contains('conversation-card'));
}
function apply(scope: Pick<typeof screen, 'getByRole'>, labels: string[]) {
  fireEvent.click(scope.getByRole('button', { name: '필터·정렬' }));
  const dialog = screen.getByRole('dialog', { name: '이 답변의 필터·정렬' });
  labels.forEach(label => fireEvent.click(within(dialog).getByRole('button', { name: label })));
  fireEvent.click(within(dialog).getByRole('button', { name: '이 응답에 적용' }));
}

describe('추천 결과 정렬·필터', () => {
  beforeEach(() => {
    HTMLDialogElement.prototype.showModal = function () { this.setAttribute('open', ''); };
    HTMLDialogElement.prototype.close = function () { this.removeAttribute('open'); };
  });
  afterEach(cleanup);

  test('서버가 반환한 필터와 정렬을 active chip·건수에 그대로 반영한다', () => {
    renderResults({ ...response, filters: { category: '교통' }, sort: 'deadline' });

    expect(cards()).toHaveLength(1);
    expect(screen.getByText('1개 / 전체 4개')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '교통 ×' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '마감 임박순 ×' })).toBeInTheDocument();
  });

  test('필터 조합·정렬을 적용한 뒤 전체 초기화하면 이 응답만 기본 목록으로 돌아간다', () => {
    render(<><ConversationResults response={response} profile={profile} query="" /><ConversationResults response={response} profile={profile} query="" /></>);
    const [first, second] = screen.getAllByRole('region', { name: '추천 결과' });

    apply(within(first), ['교통', '지원 가능', '진행', '국토교통부·한국교통안전공단', '마감 임박순']);
    expect(cards(within(first))).toHaveLength(1);
    expect(within(first).getByText('1개 / 전체 4개')).toBeInTheDocument();
    expect(within(first).getByRole('button', { name: '교통 ×' })).toBeInTheDocument();
    expect(within(first).getByRole('button', { name: '지원 가능 ×' })).toBeInTheDocument();
    expect(within(first).getByRole('button', { name: '진행 ×' })).toBeInTheDocument();
    expect(within(first).getByRole('button', { name: '국토교통부·한국교통안전공단 ×' })).toBeInTheDocument();
    expect(within(first).getByRole('button', { name: '마감 임박순 ×' })).toBeInTheDocument();
    expect(cards(within(second))).toHaveLength(4);

    fireEvent.click(within(first).getByRole('button', { name: '전체 초기화' }));
    expect(cards(within(first))).toHaveLength(4);
    expect(within(first).queryByRole('button', { name: '교통 ×' })).not.toBeInTheDocument();
    expect(within(first).queryByRole('button', { name: '지원 가능 ×' })).not.toBeInTheDocument();
    expect(within(first).queryByRole('button', { name: '진행 ×' })).not.toBeInTheDocument();
    expect(within(first).queryByRole('button', { name: '국토교통부·한국교통안전공단 ×' })).not.toBeInTheDocument();
    expect(within(first).queryByRole('button', { name: '마감 임박순 ×' })).not.toBeInTheDocument();
    expect(cards(within(second))).toHaveLength(4);
  });

  test('필터 서랍은 계약의 세 정렬을 모두 제공한다', () => {
    renderResults();
    fireEvent.click(screen.getByRole('button', { name: '필터·정렬' }));
    const dialog = screen.getByRole('dialog', { name: '이 답변의 필터·정렬' });
    ['추천순', '마감 임박순', '최근 확인순'].forEach(label => expect(within(dialog).getByRole('button', { name: label })).toBeInTheDocument());
  });
});
