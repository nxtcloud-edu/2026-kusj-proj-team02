import type { ChatRequest, ChatState, ChatTurn, ConversationProfile, Profile } from '../../domain/types';
import { offlineStep, parseAnswer, parseBasicAnswer } from './conversationModel';

export const emptyChat = (): ChatState => ({ profile: {}, query: '', sort: 'recommended', filters: {} });
export const fieldLabels: Record<keyof Profile, string> = {
  studentStatus: '학적', age: '만 나이', citizenship: '국적', incomeBracket: '학자금 지원구간',
  gradeScore: '백분위 점수', housing: '거주 형태', ownsHome: '본인 주택 소유', participatingRegion: 'K-패스 참여 지역',
};
export const choices: Partial<Record<keyof Profile, [string | boolean, string][]>> = {
  studentStatus: [['enrolled', '재학'], ['new', '입학 예정·신입'], ['leave', '휴학'], ['graduated', '졸업']],
  citizenship: [['KR', '대한민국'], ['other', '기타 국적']],
  housing: [['withParents', '부모님과 거주'], ['separateRent', '별도 월세 거주'], ['other', '기타']],
  ownsHome: [[true, '예'], [false, '아니오']], participatingRegion: [[true, '예'], [false, '아니오']],
};
export function displayValue(field: keyof Profile, value: Profile[keyof Profile]) {
  return value === 'unknown' ? '모름' : choices[field]?.find(([key]) => key === value)?.[1] ?? String(value);
}
export function hasBasic(profile: Partial<Profile>): profile is ConversationProfile {
  return profile.age !== undefined && profile.studentStatus !== undefined && profile.citizenship !== undefined;
}

// Explicit offline demo only: this never pretends to provide model understanding.
export function offlineChat(request: ChatRequest): ChatTurn {
  const state: ChatState = { ...request.state, profile: { ...request.state.profile } };
  const basicQuestion = { field: 'studentStatus' as const, prompt: '학적·만 나이·국적을 알려주세요. 예: 재학생 · 만 23세 · 대한민국 국적', benefitCount: 0, canSkip: false };
  if (request.action === 'message') {
    if (!hasBasic(state.profile)) {
      const basic = parseBasicAnswer(request.message ?? '');
      if (!basic) return { kind: 'question', state, message: basicQuestion.prompt, question: basicQuestion };
      state.profile = basic;
    } else {
      const step = offlineStep(state.profile);
      if (step.stage === 'question') {
        const value = parseAnswer(step.question.field, request.message ?? '');
        if (value === undefined) return { kind: 'question', state, message: '오프라인 시연에서는 숫자, 예·아니오 또는 모름으로 답해주세요.', question: step.question };
        state.profile = { ...state.profile, [step.question.field]: value };
      } else state.query = request.message ?? '';
    }
  }
  if (!hasBasic(state.profile)) {
    const field = (['studentStatus', 'age', 'citizenship'] as const).find(key => state.profile[key] === undefined)!;
    const prompt = `${fieldLabels[field]}을 알려주세요.`;
    return { kind: 'question', state, message: prompt, question: { field, prompt, canSkip: field !== 'age', benefitCount: 0 } };
  }
  const step = offlineStep(state.profile);
  return step.stage === 'question'
    ? { kind: 'question', state, message: step.question.prompt, question: step.question }
    : { kind: 'results', state, message: '오프라인 규칙으로 비교했어요. 자연어 검색·AI는 지원하지 않아요.', recommendation: step };
}
