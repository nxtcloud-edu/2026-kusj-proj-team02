import { fireEvent, screen } from '@testing-library/react';
import { vi } from 'vitest';
import { evaluateBenefits } from '../../domain/eligibility/evaluate';
import benefitCatalog from '../../domain/benefits/catalog.json';
import type { Benefit, ChatState, ChatTurn, Profile, RecommendResponse } from '../../domain/types';

export const readyState: ChatState = {
  profile: {
    studentStatus: 'enrolled', age: 23, citizenship: 'KR',
    incomeBracket: 4, gradeScore: 88, participatingRegion: true, housing: 'separateRent', ownsHome: false,
  },
  query: '', queryConfirmed: true, regionScope: 'national', sort: 'recommended', filters: {},
  education: { universityId: '0000070', universityName: '고려대학교 세종캠퍼스' },
};

const benefits = benefitCatalog as Benefit[];
const results = evaluateBenefits(benefits, readyState.profile as Profile, new Date('2026-12-13T12:00:00Z'));
export const readyRecommendation: RecommendResponse = {
  results, count: results.length, totalCount: results.length, sort: 'recommended', filters: {},
  searchStatus: 'not_requested', source: 'rds-mysql', saved: false,
};

export const readyTurn: ChatTurn = {
  kind: 'results', state: readyState, message: '기본 정보와 필요한 조건을 확인했어요.', recommendation: readyRecommendation,
};

const interestTurn: ChatTurn = {
  kind: 'question',
  state: { ...readyState, profile: { studentStatus: 'enrolled', age: 23, citizenship: 'KR' }, queryConfirmed: false },
  message: '어떤 혜택을 찾고 있나요?',
  question: { field: 'query', prompt: '어떤 혜택을 찾고 있나요?', benefitCount: 4, canSkip: true, suggestedReplies: [] },
};

export function webResponse(body: unknown, status = 200) {
  if (body && typeof body==='object' && 'kind' in body && body.kind!=='fallback') {
    const turn = body as ChatTurn;
    const message = turn.message || turn.question?.prompt || '';
    body = {generated:true, paragraphs:[{text:message,sourceIds:[]}],sources:[],...turn,message};
  }
  return { ok: status >= 200 && status < 300, status, json: async () => body };
}

export function readyFetcher(...nextResponses: unknown[]) {
  const fetcher = vi.fn();
  fetcher.mockResolvedValueOnce(webResponse(interestTurn));
  fetcher.mockResolvedValueOnce(webResponse(readyTurn));
  for (const response of nextResponses) fetcher.mockReturnValueOnce(response);
  return fetcher;
}

export async function completeOnboarding() {
  fireEvent.click(screen.getByRole('radio', { name: '재학 중' }));
  fireEvent.click(screen.getByRole('radio', { name: '대한민국' }));
  fireEvent.change(document.querySelector<HTMLInputElement>('input[type="date"]')!, { target: { value: '2000-01-01' } });
  fireEvent.click(screen.getByRole('button', { name: '혜택 찾기 시작' }));
  await screen.findByRole('heading', { name: '어떤 혜택을 찾고 있나요?' });
  fireEvent.click(screen.getByRole('button', { name: '전체 혜택 둘러보기' }));
  await screen.findByRole('heading', { name: '조건에 맞춰 혜택을 확인했어요' });
}
