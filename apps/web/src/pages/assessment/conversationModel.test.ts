import { describe, expect, test } from 'vitest';
import { offlineStep, parseAnswer, parseBasicAnswer } from './conversationModel';
import type { ConversationProfile } from '../../domain/types';

const today = new Date('2026-12-07T00:00:00Z');
const basic: ConversationProfile = { age: 23, studentStatus: 'enrolled', citizenship: 'KR' };
describe('대화 단계 계약', () => {
  test('후보 규칙으로 질문하고 모름을 재질문하지 않는다', () => {
    expect(offlineStep(basic, today)).toMatchObject({ stage: 'question', question: { field: 'incomeBracket', benefitCount: 2 } });
    const skipped = { ...basic, incomeBracket: 'unknown' as const };
    expect(offlineStep(skipped, today)).toMatchObject({ stage: 'question', question: { field: 'gradeScore' } });
    expect(offlineStep({ ...skipped, gradeScore: 88, participatingRegion: false }, today).stage).toBe('results');
  });
  test('명확히 탈락한 후보의 추가 질문을 생략한다', () => {
    expect(offlineStep({ age: 14, studentStatus: 'graduated', citizenship: 'other' }, today).stage).toBe('results');
  });
  test('기본정보를 추측하지 않고 명시된 값만 받는다', () => {
    expect(parseBasicAnswer('재학생 · 만 23세 · 대한민국 국적')).toEqual(basic);
    expect(parseBasicAnswer('23세')).toBeNull();
    expect(parseBasicAnswer('재학생 만 101세 대한민국')).toBeNull();
  });
  test('0과 false를 유효한 답으로 유지하고 범위 밖 값을 거부한다', () => {
    expect(parseAnswer('gradeScore', '0점')).toBe(0);
    expect(parseAnswer('participatingRegion', '아니오')).toBe(false);
    expect(parseAnswer('incomeBracket', '0')).toBeUndefined();
    expect(parseAnswer('gradeScore', '101')).toBeUndefined();
    expect(parseAnswer('incomeBracket', '4구간이에요.')).toBe(4);
  });
});
