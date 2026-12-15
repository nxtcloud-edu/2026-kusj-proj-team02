import type { ChatRequest, ChatState, ChatTurn, ConversationProfile, Profile } from '../../domain/types';
import { QUESTION_INFO, offlineStep, parseAnswer, parseBasicAnswer } from './conversationModel';

export const emptyChat = (): ChatState => ({ profile: {}, query: '', queryConfirmed: false, regionScope: 'national', sort: 'recommended', filters: {}, education: {} });
function offlineRegionScope(query: string): ChatState['regionScope'] {
  const seoul = query.includes('서울');
  const sejong = query.includes('세종');
  return seoul && sejong ? 'both' : seoul ? 'seoul' : sejong ? 'sejong' : 'national';
}
export const fieldLabels: Record<keyof Profile, string> = {
  studentStatus: '학적', age: '만 나이', citizenship: '국적', incomeBracket: '학자금 지원구간',
  gradeScore: '백분위 점수', housing: '거주 형태', ownsHome: '본인 주택 소유', participatingRegion: 'K-패스 참여 지역',
};
export const choices: Partial<Record<keyof Profile, [string | boolean | number, string][]>> = {
  incomeBracket: [...Array.from('가나다라마', (key): [string, string] => [key, key + '구간']),
    ...Array.from({length: 10}, (_, i): [number, string] => [i + 1, (i + 1) + '구간 (기존)'])],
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
  const assistantMessage = request.action === 'onboard'
    ? '안녕하세요! 입력하신 정보로 맞춤 혜택을 살펴볼게요.'
    : undefined;
  const basicQuestion = { field: 'studentStatus' as const, prompt: '학적·만 나이·국적을 알려주세요. 예: 재학생 · 만 23세 · 대한민국 국적', benefitCount: 0, canSkip: false };
  if (request.action === 'continue') {
    if (!state.queryConfirmed) state.queryConfirmed = true;
    else if (hasBasic(state.profile)) {
      const current = offlineStep(state.profile, new Date(), state.regionScope ?? 'national', state.query);
      if (current.stage === 'question') state.profile = { ...state.profile, [current.question.field]: 'unknown' };
    }
  }
  if (request.action === 'onboard' && state.query.trim()) {
    state.queryConfirmed = true;
    state.regionScope = offlineRegionScope(state.query);
  }
  if (request.action === 'message' && !state.queryConfirmed) {
    state.query = hasBasic(state.profile) ? request.message ?? '' : '';
    state.queryConfirmed = true;
    state.regionScope = offlineRegionScope(state.query);
  }
  if (!state.queryConfirmed) {
    const prompt = '어떤 혜택을 찾고 있나요? 관심 분야나 궁금한 내용을 편하게 적어주세요.';
    return { kind: 'question', state, message: prompt, ...(assistantMessage ? { assistantMessage } : {}), question: {
      field: 'query', prompt, benefitCount: 0, canSkip: true, suggestedReplies: [],
    } };
  }
  if (request.action === 'message' && (request.state.queryConfirmed || !hasBasic(state.profile))) {
    if (!hasBasic(state.profile)) {
      const basic = parseBasicAnswer(request.message ?? '');
      if (!basic) return { kind: 'question', state, message: basicQuestion.prompt, question: basicQuestion };
      state.profile = basic;
    } else {
      const step = offlineStep(state.profile as ConversationProfile, new Date(), state.regionScope ?? 'national', state.query);
      if (step.stage === 'question') {
        const value = parseAnswer(step.question.field, request.message ?? '');
        if (value === undefined) return { kind: 'question', state, blocks: [{ type: 'validation', title: '답변을 다시 확인해 주세요', lines: [QUESTION_INFO[step.question.field].placeholder] }], message: QUESTION_INFO[step.question.field].placeholder, question: step.question };
        state.profile = { ...state.profile, [step.question.field]: value };
      } else {
        state.query = request.message ?? '';
        state.queryConfirmed = true;
      }
    }
  }
  if (!hasBasic(state.profile)) {
    const field = (['studentStatus', 'age', 'citizenship'] as const).find(key => state.profile[key] === undefined)!;
    const prompt = `${fieldLabels[field]}을 알려주세요.`;
    return { kind: 'question', state, message: prompt, ...(assistantMessage ? { assistantMessage } : {}), question: { field, prompt, canSkip: field !== 'age', benefitCount: 0 } };
  }
  const step = offlineStep(state.profile, new Date(), state.regionScope ?? 'national', state.query);
  return step.stage === 'question'
    ? { kind: 'question', state, message: step.question.prompt, ...(assistantMessage ? { assistantMessage } : {}), question: step.question }
    : { kind: 'results', state, message: !step.results.length ? '등록된 항목을 찾지 못했어요. 전체 혜택을 입력해 보세요.' : '오프라인 규칙으로 비교했어요. 자연어 검색·AI는 지원하지 않아요.', ...(assistantMessage ? { assistantMessage } : {}), recommendation: step };
}
