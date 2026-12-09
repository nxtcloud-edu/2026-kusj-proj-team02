import { expect, test } from 'vitest';
import { compareBenefits } from './sort';
import { BENEFITS } from './catalog';
import { evaluateBenefits } from '../eligibility/evaluate';

test('equal scores use deadline and stable name/id, without crossing eligibility groups', () => {
  const [base] = evaluateBenefits(BENEFITS, { age:23, studentStatus:'enrolled', citizenship:'KR', incomeBracket:4, gradeScore:88, participatingRegion:true, ownsHome:false, housing:'separateRent' }, new Date('2026-12-09'));
  const early = {...base,id:'early',status:'eligible' as const,periodState:'open' as const,period:{type:'range' as const,start:'2026-01-01',end:'2026-12-15',label:''},recommendationScore:50};
  const late = {...early,id:'late',period:{...early.period,end:'2026-12-20'}};
  const ineligible = {...early,id:'ineligible',status:'ineligible' as const,recommendationScore:100};
  expect([late,ineligible,early].sort((a,b)=>compareBenefits(a,b,'recommended')).map(x=>x.id)).toEqual(['early','late','ineligible']);
  expect([late,early].sort((a,b)=>compareBenefits(a,b,'verified')).map(x=>x.id)).toEqual(['early','late']);
});
