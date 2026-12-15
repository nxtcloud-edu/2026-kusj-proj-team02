import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import contract from '../../../../../services/api/tests/fixtures/conversation-contract.json';
import type { ConversationProfile, RecommendResponse } from '../../domain/types';
import { requestAiExplanation } from '../../shared/api/client';
import { ConversationResults } from './ConversationResults';

vi.mock('../../shared/api/client', async () => {
  const actual = await vi.importActual<typeof import('../../shared/api/client')>('../../shared/api/client');
  return { ...actual, requestAiExplanation: vi.fn() };
});

const response = contract.turns[3].response as unknown as RecommendResponse;
const profile: ConversationProfile = { age: 23, studentStatus: 'enrolled', citizenship: 'KR' };
const requestExplanation = vi.mocked(requestAiExplanation);

describe('카드에서 바로 확인하는 추천 근거', () => {
  beforeEach(() => { vi.clearAllMocks(); });
  afterEach(cleanup);
  test.each([response, {...response, source:'offline' as const}])('규칙 근거와 공식 신청을 함께 표시한다 ($source)', data => {
    render(<ConversationResults response={data} profile={profile} query="통학 교통비" />);
    const card = screen.getByRole('button',{name:/지원 가능.*K-패스/});
    expect(card).toHaveTextContent('추천 근거');
    for (const reason of data.results.find(r=>r.name.includes('K-패스'))!.reasons.filter(r=>r.tone==='pass').slice(0,2))
      expect(card).toHaveTextContent(reason.text);
    expect(screen.getAllByRole('link',{name:'공식 신청 안내'}).length).toBeGreaterThan(0);
    expect(screen.queryByText(/정부24에서 더 찾아보기/)).toBeNull();
    expect(requestExplanation).not.toHaveBeenCalled();
  });
});
