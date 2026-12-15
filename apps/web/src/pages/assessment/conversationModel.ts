import { BENEFITS } from '../../domain/benefits/catalog';
import { evaluateBenefits, filterBenefitsByScope } from '../../domain/eligibility/evaluate';
import type { AdditionalField, ConversationProfile, ConversationStep, Profile, RegionScope } from '../../domain/types';

export const QUESTION_INFO: Record<AdditionalField, { prompt: string; hint: string; placeholder: string }> = {
  incomeBracket: { prompt: '학자금 지원구간은 몇 구간인가요?', hint: '한국장학재단에서 안내받은 구간이에요. 모르면 건너뛰어도 괜찮아요.', placeholder: '지원구간을 입력하세요 (가~마 또는 기존 1~10)' },
  gradeScore: { prompt: '직전 학기 백분위 점수는 몇 점인가요?', hint: '직전 학기 성적을 100점 기준으로 확인해요.', placeholder: '백분위 점수를 입력하세요 (0~100)' },
  participatingRegion: { prompt: '주민등록 주소지가 K-패스 참여 지역인가요?', hint: '주민등록 주소지 기준이에요. 확실하지 않으면 모름을 선택하세요.', placeholder: '예 / 아니오 / 모름' },
  housing: { prompt: '현재 어떤 형태로 거주하나요?', hint: '부모와 함께 사는지, 따로 월세로 사는지 알려주세요.', placeholder: '부모와 거주 / 별도 월세 / 기타' },
  ownsHome: { prompt: '본인 명의의 주택이 있나요?', hint: '본인 명의 주택의 소유 여부를 확인해요.', placeholder: '예 / 아니오 / 모름' }
};

export function completeProfile(profile: ConversationProfile): Profile {
  return { incomeBracket: 'unknown', gradeScore: 'unknown', participatingRegion: 'unknown', housing: 'unknown', ownsHome: 'unknown', ...profile };
}

// Match the step contract using the same catalog snapshot as the offline rule engine.
export function offlineStep(profile: ConversationProfile, today = new Date(), regionScope: RegionScope = 'national', query = ''): ConversationStep {
  const compact = (text: string) => text.toLowerCase().replace(/[^가-힣a-z0-9]/g, '');
  const term = compact(query).replace('통학비', '통학');
  const catalog = filterBenefitsByScope(BENEFITS, regionScope);
  const matches = catalog.filter(item => [item.name, item.category, ...(item.guide?.aliases ?? [])].some(word => term.includes(compact(word))));
  const results = evaluateBenefits(!term || term.includes('전체') ? catalog : matches, completeProfile(profile), today);
  const counts = new Map<AdditionalField, number>();
  for (const result of results.filter(item => item.status !== 'ineligible')) {
    for (const field of new Set(result.rules.map(rule => rule.field))) {
      if (field in QUESTION_INFO && !(field in profile)) {
        const key = field as AdditionalField;
        counts.set(key, (counts.get(key) ?? 0) + 1);
      }
    }
  }
  const fields = (Object.keys(QUESTION_INFO) as AdditionalField[]).filter(field => counts.has(field));
  fields.sort((a, b) => counts.get(b)! - counts.get(a)!);
  const field = fields[0];
  return field ? { stage: 'question', question: { field, prompt: QUESTION_INFO[field].prompt, benefitCount: counts.get(field)!, canSkip: true } }
    : { stage: 'results', results, source: 'offline', saved: false };
}

export function parseBasicAnswer(text: string): ConversationProfile | null {
  const age = text.match(/(?:만\s*)?(\d{1,3})\s*세/);
  const studentStatus = /졸업/.test(text) ? 'graduated' : /휴학/.test(text) ? 'leave' : /입학|신입/.test(text) ? 'new' : /재학|대학생/.test(text) ? 'enrolled' : undefined;
  const citizenship = /외국|기타\s*국적/.test(text) ? 'other' : /대한민국|한국\s*국적/.test(text) ? 'KR' : undefined;
  if (!age || !studentStatus || !citizenship || +age[1] < 14 || +age[1] > 100) return null;
  return { age: +age[1], studentStatus, citizenship };
}

export function parseAnswer(field: AdditionalField, text: string): Profile[AdditionalField] | undefined {
  const value = text.trim();
  if (/^(모름|모르겠어요|건너뛰기|unknown)$/.test(value)) return 'unknown';
  if (field === 'incomeBracket' || field === 'gradeScore') {
    if (field === 'incomeBracket' && /^[가나다라마](?:\s*구간)?$/.test(value)) return value[0] as Profile['incomeBracket'];
    const match = value.match(/^(\d{1,3})(?:\s*(구간|점)(?:이에요|입니다|이요)?)?[.!]?$/);
    if (match?.[2] && match[2] !== (field === 'incomeBracket' ? '구간' : '점')) return undefined;
    if (!match) return undefined;
    const n = Number(match[1]);
    return n >= (field === 'incomeBracket' ? 1 : 0) && n <= (field === 'incomeBracket' ? 10 : 100) ? n : undefined;
  }
  if (field === 'housing') return /부모/.test(value) ? 'withParents' : /월세/.test(value) ? 'separateRent' : /기타/.test(value) ? 'other' : undefined;
  if (/^(예|네|있어요|참여|true)$/.test(value)) return true;
  if (/^(아니오|아니요|없어요|미참여|false)$/.test(value)) return false;
  return undefined;
}
