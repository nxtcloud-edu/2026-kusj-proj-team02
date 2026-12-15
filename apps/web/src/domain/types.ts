export type UnknownValue = "unknown";
export type EligibilityStatus = "eligible" | "needs_review" | "ineligible";
export type PeriodState = "open" | "upcoming" | "closed";
export type ReasonTone = "pass" | "pending" | "fail";
export type BenefitRegion = "national" | "seoul" | "sejong";
export type RegionScope = "national" | "seoul" | "sejong" | "both";

export interface Profile {
  studentStatus: string;
  age: number;
  citizenship: string;
  incomeBracket: number | "가" | "나" | "다" | "라" | "마" | UnknownValue;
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
  guide?: { steps?: string; aliases?: string[] };
  sourceNote: string;
  regions?: BenefitRegion[];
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
export type ConversationField = AdditionalField | "query" | "majorId" | "yearLevel" | "majorTrack" | "additionalMajor";
export interface SuggestedReply {
  label: string;
  text: string;
}

export interface ConversationQuestion {
  field: ConversationField;
  prompt: string;
  benefitCount: number;
  canSkip: boolean;
  suggestedReplies?: SuggestedReply[];
}
export type ConversationStep = { stage: "question"; question: Omit<ConversationQuestion, "field"> & { field: AdditionalField } } | ({ stage: "results" } & RecommendResponse);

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

export interface Milestone { title: string; at: string; url: string; estimated: boolean }
export interface Scholarship {
  resultGroup?: string;
  criteriaEvidence?: Record<string,{quote:string;source:string}>;
  series?: boolean;
  matchNote?: string;
  id: string; name: string; category: string; tags: string[]; status: string; summary: string; check: string;
  reasons: string[]; changed: string; apply?: string; contact?: string;
  history: { title: string; date: string; url: string }[];
  files: { name: string; url: string }[];
  eligibility?: string;
  deadline?: string;
  additional?: {date:string;url:string;title:string}[];
  estimate?: { confidence: string; label: string; count: number; start: string; end: string; center: string };
  events: Milestone[];
  related?: { name: string; url: string };
}
export type TopicId = string;
export interface ChatState {
  graduationYearMonth?: string;
  nextTermEnrollment?: 'yes'|'no';
  requestedPeriod?: 'beforeGraduation'|'thisTerm'|'nextTerm';
  outsideRegion?: boolean;
  detailNeeds?: string[];
  unresolved?: string[];
  checkedPassages?: string[];
  researchOwners?: string[];
  programName?: string;
  academicField?: 'majorId'|'yearLevel'|'majorTrack'|'additionalMajor';
  academicSkipped?: NonNullable<ChatState['academicField']>[];
  excludedTerms?: string[];
  requiredTerms?: string[];
  availability?: 'open'|'eligible'|'upcoming'|'all';
  subject?:string;
  destination?:string;
  activeTopicId?: TopicId;
  topics?: {id: TopicId; query:string; schoolIds?:string[]}[];
  explore?: 'school' | 'public';
  schoolIds?: string[];
  offer?: 'public' | 'watch';
  preferences?: string[];
  schoolFocus?: string;
  officialFocus?: string;
  retryCount?: number;
  retryField?: AdditionalField | "query";
  profile: Partial<Profile>;
  query: string;
  queryConfirmed: boolean;
  focusedBenefitId?: string;
  comparisonIds?: string[];
  lastIntent?: string;
  recentTurns?: { intent: string; ids: string[] }[];
  askedCount?: number;
  regionScope?: RegionScope;
  sort: 'recommended' | 'deadline' | 'verified';
  filters: { status?: EligibilityStatus; category?: string; provider?: string; periodState?: PeriodState };
  education?: EducationContext;
}
export interface EducationContext {
  majorTrack?: '심화전공'|'이중전공'|'융합전공'|'미정';
  additionalMajor?: string;
  universityId?: string;
  universityName?: string;
  majorId?: string;
  majorName?: string;
  extraSemester?: boolean;
  yearLevel?: number | UnknownValue;
  admissionYear?: number | UnknownValue;
}
export interface EducationOption { id: string; name: string; }
export interface ChatRequest {
  resumeTopicId?: TopicId;
  history?: {user:string; assistant:string}[];
  action: 'onboard' | 'message' | 'confirm' | 'continue' | 'research_more';
  message?: string;
  state: ChatState;
}
export interface OfficialCard {
  resultGroup?: string;
  periodState?: "open"|"upcoming";
  relatedSources?: {name:string; url:string}[];
  id?: string;
  area?: string;
  name: string;
  provider: string;
  url: string;
  checked: string;
  source?: 'gov24' | 'youth' | 'bokjiro' | 'local' | 'lh';
  summary?: string;
  check?: string;
  target?: string;
  criteria?: string;
  benefit?: string;
  method?: string;
  documents?: string;
  forms?: string;
  notice?: string;
  period?: string;
}
export interface DetailItem {
  label:string;
  value:string;
  status:'met'|'unmet'|'review'|'source'|'history';
  sourceIds:string[];
  document?:string;
  method?:string;
  location?:string;
  url?:string;
}
export interface ChatTurn {
  research?: {coverage?:'complete'|'partial'|'missing'; documents?:Record<string,number>; canResearchMore?:boolean; blockedTerm?:string; closedNotice?:{name:string; quote:string}; requested:string[]; missing:string[]; outsideRegion:boolean; sources:number; web:NonNullable<ChatTurn['searchStatus']>};
  subject?:string;
  searchSummary?: {departmentCoverage?:string;needsMajor?:boolean;departmentBoard?:boolean;school:number;official:number;benefits:number;web:number};
  evidenceStatus?: 'sufficient'|'partial'|'missing';
  programs?: Scholarship[];
  relatedBenefits?: string[];
  alternatives?: string[];
  matchReasons?: Record<string,string[]>;
  missingConditions?: Record<string,string[]>;
  programHistory?: Record<string,Scholarship['history']>;
  nextOpportunity?: Record<string,Scholarship['estimate']>;
  secondaryTopic?: string;
  secondary?: {id:string;name:string}[];
  topicRelation?: 'continue'|'switch'|'resume'|'aside'|'compound'|'refine'|'clarify';
  searchStatus?: 'not_requested'|'disabled'|'unavailable'|'ok'|'empty';
  searchConstraints?: string[];
  resultGroups?: Record<string,string[]>;
  evidence?: {name:string;url:string;checked:string}[];
  components?: {items?:DetailItem[]; type:'steps'|'documents'|'compare'|'topic'|'requirements'|'overview'|'selection'|'quota'|'amount'|'contact'|'timeline'|'coverage'|'variants'|'factcheck'|'notice'|'forecast';label:string;lines:string[]}[];
  suggestedActions?: string[];
  generated?: boolean;
  paragraphs?: {text:string; sourceIds:string[]}[];
  sources?: {id:string; name:string; url:string}[];
  actions?: string[];
  watchIds?: string[];
  scholarships?: Scholarship[];
  official?: OfficialCard[];
  blocks?: { type: 'validation' | 'hint' | 'overview' | 'eligibility' | 'benefit' | 'application' | 'documents' | 'compare' | 'results' | 'empty' | 'notice'; title: string; lines: string[] }[];
  kind: 'question' | 'confirm' | 'results' | 'message' | 'fallback';
  state: ChatState;
  message: string;
  assistantMessage?: string;
  question?: Omit<ConversationQuestion, 'field'> & { field: keyof Profile | ConversationField };
  proposal?: ChatState;
  recommendation?: RecommendResponse;
  references?: EvaluatedBenefit[];
  retryAfter?: number;
  failure?: 'provider' | 'invalid_response' | 'rate_limit' | 'unavailable';
}

export interface RuntimeConfig {
  apiBaseUrl?: string;
}

declare global {
  interface Window {
    CAMPUS_FIT_CONFIG?: RuntimeConfig;
  }
}
