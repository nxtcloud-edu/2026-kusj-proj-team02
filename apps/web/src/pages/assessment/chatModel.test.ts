import { describe, expect, test } from 'vitest';
import type { ChatRequest } from '../../domain/types';
import { emptyChat, offlineChat } from './chatModel';

describe('오프라인 대화 온보딩', () => {
  const initialState = {
    ...emptyChat(),
    profile: { studentStatus: 'enrolled', age: 23, citizenship: 'KR' },
  };

  test('기본 정보 뒤 관심 질문을 먼저 하고 시작 인사를 보여준다', () => {
    const response = offlineChat({ action: 'onboard', state: initialState });

    expect(response.kind).toBe('question');
    expect(response.question?.field).toBe('query');
    expect(response.state.queryConfirmed).toBe(false);
    expect(response.assistantMessage).toContain('안녕하세요');
  });

  test('관심 분야 건너뛰기는 확인 상태로 바꾸고 조건 질문 하나만 반환한다', () => {
    const first = offlineChat({ action: 'onboard', state: initialState });
    const skip: ChatRequest = { action: 'continue', state: first.state };
    const next = offlineChat(skip);

    expect(next.state.query).toBe('');
    expect(next.state.queryConfirmed).toBe(true);
    expect(next.question?.field).not.toBe('query');
    expect(next.kind).toBe('question');
  });
});

test('오프라인 관심사는 조건 답변으로 중복 해석하지 않는다', () => {
  const response = offlineChat({ action: 'message', message: '통학비', state: {
    ...emptyChat(), profile: { age: 23, studentStatus: 'enrolled', citizenship: 'KR' }
  } });
  expect(response.question?.field).toBe('participatingRegion');
  expect(response.state.profile.incomeBracket).toBeUndefined();
});
