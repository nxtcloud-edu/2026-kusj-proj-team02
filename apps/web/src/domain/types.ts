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
  recommendationScore?: number;
  scoreBreakdown?: Record<string, number>;
  status: EligibilityStatus;
  periodState: PeriodState;
  reasons: EligibilityReason[];
}

export type ConversationProfile = Pick<Profile, "age" | "studentStatus" | "citizenship"> & Partial<Profile>;
export type AdditionalField = Exclude<keyof Profile, "age" | "studentStatus" | "citizenship">;
export interface SuggestedReply {
  label: string;
  text: string;
}

export interface ConversationQuestion {
  field: AdditionalField;
  prompt: string;
  benefitCount: number;
  canSkip: boolean;
  suggestedReplies?: SuggestedReply[];
}
export type ConversationStep = { stage: "question"; question: ConversationQuestion } | ({ stage: "results" } & RecommendResponse);

export interface Evidence {
  benefitSlug: string;
  chunkId: string;
  sourceUrl: string;
  title: string;
  excerpt: string;
  fetchedAt: string;
  score: number;
}

export interface RecommendResponse {
  count?: number;
  totalCount?: number;
  sort?: 'recommended' | 'deadline' | 'verified';
  filters?: ChatState['filters'];
  searchStatus?: "not_requested" | "empty" | "unavailable" | "ok";
  results: EvaluatedBenefit[];
  evidence?: Evidence[];
  source?: string;
  saved?: boolean;
}

export interface AiExplanationResponse {
  explanation?: string;
}

export interface ChatState {
  profile: Partial<Profile>;
  query: string;
  sort: 'recommended' | 'deadline' | 'verified';
  filters: { status?: EligibilityStatus; category?: string; provider?: string; periodState?: PeriodState };
}
export interface ChatRequest {
  action: 'message' | 'confirm' | 'continue';
  message?: string;
  state: ChatState;
}
export interface ChatTurn {
  kind: 'question' | 'confirm' | 'results' | 'message' | 'fallback';
  state: ChatState;
  message: string;
  question?: Omit<ConversationQuestion, 'field'> & { field: keyof Profile };
  proposal?: ChatState;
  recommendation?: RecommendResponse;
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
