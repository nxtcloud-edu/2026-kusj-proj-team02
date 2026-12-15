import type {
  Benefit,
  BenefitRegion,
  EligibilityRule,
  EvaluatedBenefit,
  PeriodState,
  Profile,
  RegionScope
} from "../types";

const UNKNOWN_VALUES = new Set<unknown>([undefined, null, "", "unknown"]);

export function isUnknown(value: unknown): boolean {
  return UNKNOWN_VALUES.has(value) || (typeof value === "number" && Number.isNaN(value));
}

function compare(actual: Profile[keyof Profile], rule: EligibilityRule): boolean | null {
  if (isUnknown(actual) || /^[가나다라마]$/.test(String(actual))) return null;

  switch (rule.op) {
    case "eq":
      return actual === rule.value;
    case "oneOf":
      return Array.isArray(rule.value) && rule.value.includes(actual as string | number);
    case "gte":
      return Number(actual) >= Number(rule.value);
    case "lte":
      return Number(actual) <= Number(rule.value);
    case "between": {
      if (!Array.isArray(rule.value) || rule.value.length !== 2) {
        throw new Error("between 연산자는 두 개의 경계값이 필요합니다.");
      }
      const [minimum, maximum] = rule.value;
      return Number(actual) >= Number(minimum) && Number(actual) <= Number(maximum);
    }
    default: {
      const exhaustiveCheck: never = rule.op;
      throw new Error(`지원하지 않는 연산자: ${String(exhaustiveCheck)}`);
    }
  }
}

export function periodState(period: Benefit["period"], today = new Date()): PeriodState {
  if (period.type === "always") return "open";
  const stamp = today.toISOString().slice(0, 10);
  if (stamp < period.start) return "upcoming";
  if (stamp > period.end) return "closed";
  return "open";
}

export function evaluateBenefit(benefit: Benefit, profile: Profile, today = new Date()): EvaluatedBenefit {
  const checks = benefit.rules.map((rule) => ({
    label: rule.field === 'incomeBracket' && /^[가나다라마]$/.test(String(profile.incomeBracket))
      ? '새 학자금 지원구간 기준' : rule.label,
    passed: compare(profile[rule.field], rule)
  }));
  const currentPeriod = periodState(benefit.period, today);
  const hasFailure = checks.some((check) => check.passed === false);
  const hasUnknown = !checks.length || checks.some((check) => check.passed === null);

  const status = hasFailure || currentPeriod === "closed"
    ? "ineligible"
    : hasUnknown || benefit.manualChecks.length > 0 || currentPeriod === "upcoming"
      ? "needs_review"
      : "eligible";

  const reasons = checks.map((check) => {
    if (check.passed === true) return { tone: "pass" as const, text: `${check.label} 조건 충족` };
    if (check.passed === false) return { tone: "fail" as const, text: `${check.label} 조건 불충족` };
    return { tone: "pending" as const, text: `${check.label} 정보 확인 필요` };
  });

  if (!checks.length) reasons.push({ tone: "pending", text: "등록된 판정 기준 확인 필요" });
  if (currentPeriod === "closed") reasons.push({ tone: "fail", text: "현재 공고의 신청 기간 종료" });
  if (currentPeriod === "upcoming") reasons.push({ tone: "pending", text: "신청 기간 시작 전" });
  benefit.manualChecks.forEach((text) => reasons.push({ tone: "pending", text }));

  return { ...benefit, status, periodState: currentPeriod, reasons };
}

export function evaluateBenefits(benefits: readonly Benefit[], profile: Profile, today = new Date()): EvaluatedBenefit[] {
  const weight = { eligible: 0, needs_review: 1, ineligible: 2 } as const;
  return benefits
    .map((benefit) => evaluateBenefit(benefit, profile, today))
    .sort((left, right) => weight[left.status] - weight[right.status]);
}

export function filterBenefitsByScope(benefits: readonly Benefit[], scope: RegionScope | undefined): Benefit[] {
  const selected: BenefitRegion[] = scope === "both" ? ["seoul", "sejong"]
    : scope === "seoul" || scope === "sejong" ? [scope] : [];
  return benefits.filter((benefit) => {
    const regions: BenefitRegion[] = benefit.regions?.length ? benefit.regions : ["national"];
    return regions.includes("national") || selected.some(region => regions.includes(region));
  });
}
