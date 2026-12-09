import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import contract from '../../../../../services/api/tests/fixtures/conversation-contract.json';
import type { ConversationProfile, RecommendResponse } from '../../domain/types';
import { ApiError, requestAiExplanation } from '../../shared/api/client';
import { ConversationResults } from './ConversationResults';

vi.mock('../../shared/api/client', async () => {
  const actual = await vi.importActual<typeof import('../../shared/api/client')>('../../shared/api/client');
  return { ...actual, requestAiExplanation: vi.fn() };
});

const response = contract.turns[3].response as unknown as RecommendResponse;
const profile: ConversationProfile = { age: 23, studentStatus: 'enrolled', citizenship: 'KR' };
const requestExplanation = vi.mocked(requestAiExplanation);

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>(done => { resolve = done; });
  return { promise, resolve };
}

describe('AI 설명 상태', () => {
  beforeEach(() => { vi.clearAllMocks(); });
  afterEach(cleanup);

  test('설명을 불러오는 동안 중복 요청을 막고 완료 뒤 기존 결과를 보존한다', async () => {
    const pending = deferred<{ explanation: string } | null>();
    requestExplanation.mockReturnValueOnce(pending.promise);
    render(<ConversationResults response={response} profile={profile} query="통학 교통비" />);

    fireEvent.click(screen.getByRole('button', { name: '추천 이유 쉽게 보기' }));
    expect(screen.getByRole('button', { name: '설명 준비 중…' })).toBeDisabled();
    expect(screen.getByRole('status')).toHaveTextContent('AI 설명을 준비하고 있어요');
    fireEvent.click(screen.getByRole('button', { name: '설명 준비 중…' }));
    expect(requestExplanation).toHaveBeenCalledTimes(1);

    pending.resolve({ explanation: 'K-패스는 참여 지역 조건을 충족해 추천했어요.' });
    expect(await screen.findByText('K-패스는 참여 지역 조건을 충족해 추천했어요.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /지원 가능.*K-패스/ })).toBeInTheDocument();
  });

  test('Lambda 설명 실패에서는 기존 판정과 공식 링크가 유지된다고 안내하고 재시도할 수 있다', async () => {
    requestExplanation.mockRejectedValueOnce(new ApiError(502));
    render(<ConversationResults response={response} profile={profile} query="통학 교통비" />);

    fireEvent.click(screen.getByRole('button', { name: '추천 이유 쉽게 보기' }));
    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('쉬운 설명을 불러오지 못했어요');
    expect(alert).toHaveTextContent('기존 판정과 카드에 표시된 공식 링크는 유지돼요');
    expect(screen.getByRole('button', { name: '설명 다시 시도' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /지원 가능.*K-패스/ })).toBeInTheDocument();
  });

  test('설명 요청 중 카탈로그를 다시 읽지 못한 오류는 Lambda 실패와 구분한다', async () => {
    requestExplanation.mockRejectedValueOnce(new ApiError(503));
    render(<ConversationResults response={response} profile={profile} query="통학 교통비" />);

    fireEvent.click(screen.getByRole('button', { name: '추천 이유 쉽게 보기' }));
    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('추천 데이터를 다시 확인할 수 없어요');
    expect(alert).toHaveTextContent('마지막 추천 결과와 공식 링크는 유지돼요');
    expect(alert).not.toHaveTextContent('쉬운 설명을 불러오지 못했어요');
  });

  test('오프라인 결과에서는 AI 요청 없이 규칙 비교임을 명확히 표시한다', async () => {
    render(<ConversationResults response={{ ...response, source: 'offline' }} profile={profile} query="통학 교통비" />);

    fireEvent.click(screen.getByRole('button', { name: '추천 이유 쉽게 보기' }));
    expect(requestExplanation).not.toHaveBeenCalled();
    expect(screen.getByRole('status')).toHaveTextContent('오프라인 시연의 규칙 비교예요');
    expect(screen.getByRole('status')).toHaveTextContent('자연어 AI 설명은 연결되지 않았어요');
    expect(screen.getByRole('button', { name: /지원 가능.*K-패스/ })).toBeInTheDocument();
  });
});
