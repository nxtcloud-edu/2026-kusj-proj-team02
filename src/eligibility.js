const UNKNOWN_VALUES = new Set([undefined, null, "", "unknown"]);

export function isUnknown(value) {
  return UNKNOWN_VALUES.has(value) || Number.isNaN(value);
}

function compare(actual, rule) {
  if (isUnknown(actual)) return null;
  switch (rule.op) {
    case "eq": return actual === rule.value;
    case "oneOf": return rule.value.includes(actual);
    case "gte": return Number(actual) >= rule.value;
    case "lte": return Number(actual) <= rule.value;
    case "between": return Number(actual) >= rule.value[0] && Number(actual) <= rule.value[1];
    default: throw new Error(`지원하지 않는 연산자: ${rule.op}`);
  }
}

export function periodState(period, today = new Date()) {
  if (period.type === "always") return "open";
  const stamp = today.toISOString().slice(0, 10);
  if (stamp < period.start) return "upcoming";
  if (stamp > period.end) return "closed";
  return "open";
}

export function evaluateBenefit(benefit, profile, today = new Date()) {
  const checks = benefit.rules.map((rule) => {
    const passed = compare(profile[rule.field], rule);
    return { label: rule.label, passed, field: rule.field };
  });
  const period = periodState(benefit.period, today);
  const hasFailure = checks.some((check) => check.passed === false);
  const hasUnknown = checks.some((check) => check.passed === null);

  let status = "eligible";
  if (hasFailure || period === "closed") status = "ineligible";
  else if (hasUnknown || benefit.manualChecks.length > 0 || period === "upcoming") status = "needs_review";

  const reasons = checks.map((check) => {
    if (check.passed === true) return { tone: "pass", text: `${check.label} 조건 충족` };
    if (check.passed === false) return { tone: "fail", text: `${check.label} 조건 불충족` };
    return { tone: "pending", text: `${check.label} 정보 확인 필요` };
  });
  if (period === "closed") reasons.push({ tone: "fail", text: "현재 공고의 신청 기간 종료" });
  if (period === "upcoming") reasons.push({ tone: "pending", text: "신청 기간 시작 전" });
  benefit.manualChecks.forEach((text) => reasons.push({ tone: "pending", text }));

  return { ...benefit, status, periodState: period, reasons };
}

export function evaluateBenefits(benefits, profile, today = new Date()) {
  const weight = { eligible: 0, needs_review: 1, ineligible: 2 };
  return benefits
    .map((benefit) => evaluateBenefit(benefit, profile, today))
    .sort((a, b) => weight[a.status] - weight[b.status]);
}
