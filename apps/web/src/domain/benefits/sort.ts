import type { EvaluatedBenefit } from '../types';
const order = { eligible: 0, needs_review: 1, ineligible: 2 };
const textCompare = (a: string, b: string) => a < b ? -1 : a > b ? 1 : 0;
const deadline = (item: EvaluatedBenefit) => item.period.type === 'range' && item.periodState !== 'closed' ? item.period.end : '9999-12-31';

// Same tuple as the API: status, chosen key, deadline, verified descending, NFC name, id.
export function compareBenefits(a: EvaluatedBenefit, b: EvaluatedBenefit, mode: string): number {
  const primary = mode === 'verified' ? textCompare(b.verifiedAt, a.verifiedAt)
    : mode === 'deadline' ? textCompare(deadline(a), deadline(b))
      : (b.recommendationScore ?? 0) - (a.recommendationScore ?? 0);
  return order[a.status] - order[b.status] || primary || textCompare(deadline(a), deadline(b))
    || textCompare(b.verifiedAt, a.verifiedAt) || textCompare(a.name.normalize('NFC'), b.name.normalize('NFC')) || textCompare(a.id, b.id);
}
