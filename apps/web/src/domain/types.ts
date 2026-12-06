export type UnknownValue = "unknown";
export type EligibilityStatus = "eligible" | "needs_review" | "ineligible";
export type PeriodState = "open" | "upcoming" | "closed";
export type ReasonTone = "pass" | "pending" | "fail";

export interface Profile {
  studentStatus: string;
  age: number;
  citizenship: string;
  incomeBracket: number | UnknownValue;
  gradeScore: number | UnknownValue;
  housing: string;
  ownsHome: boolean | UnknownValue;
  participatingRegion: boolean | UnknownValue;
}

export type ProfileField = keyof Profile;
export type RuleValue = string | number | boolean | Array<string | number>;

export interface EligibilityRule {
  field: ProfileField;
  op: "eq" | "oneOf" | "gte" | "lte" | "between";
  value: RuleValue;
  label: string;
}

export type BenefitPeriod =
  | { type: "always"; label: string }
  | { type: "range"; start: string; end: string; label: string };

export interface Benefit {
  id: string;
  name: string;
  provider: string;
  category: string;
  summary: string;
  benefit: string;
  period: BenefitPeriod;
  verifiedAt: string;
  officialUrl: string;
  applyUrl: string;
  documents: string[];
  rules: EligibilityRule[];
  manualChecks: string[];
  sourceNote: string;
}

export interface EligibilityReason {
  tone: ReasonTone;
  text: string;
}

export interface EvaluatedBenefit extends Benefit {
  status: EligibilityStatus;
  periodState: PeriodState;
  reasons: EligibilityReason[];
}

export type Evidence = Record<string, unknown>;

export interface RecommendResponse {
  results: EvaluatedBenefit[];
  evidence?: Evidence[];
  source?: string;
  saved?: boolean;
}

export interface AiExplanationResponse {
  explanation?: string;
}

export interface RuntimeConfig {
  apiBaseUrl?: string;
  cognitoDomain?: string;
  cognitoClientId?: string;
  cognitoRedirectUri?: string;
}

declare global {
  interface Window {
    CAMPUS_FIT_CONFIG?: RuntimeConfig;
  }
}
