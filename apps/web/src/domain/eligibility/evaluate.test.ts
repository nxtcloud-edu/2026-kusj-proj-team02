import { describe, expect, test } from "vitest";
import { BENEFITS } from "../benefits/catalog";
import { evaluateBenefit, evaluateBenefits, filterBenefitsByScope, periodState } from "./evaluate";
import parityData from "./eligibility-parity.json";
import type { Benefit, EligibilityReason, EligibilityStatus, PeriodState, Profile } from "../types";

const today = new Date("2026-12-06T12:00:00+09:00");
const profile: Profile = {
  citizenship: "KR",
  studentStatus: "enrolled",
  age: 23,
  incomeBracket: 4,
  gradeScore: 88,
  housing: "separateRent",
  ownsHome: false,
  participatingRegion: true
};

function benefitById(id: string): Benefit {
  const benefit = BENEFITS.find((item) => item.id === id);
  if (!benefit) throw new Error(`${id} 혜택을 찾을 수 없습니다.`);
  return benefit;
}

type ParityExpected = {
  status: EligibilityStatus;
  periodState: PeriodState;
  reasons?: EligibilityReason[];
};
type ParityFixture = {
  resultCases: Array<{
    name: string;
    asOf: string;
    profile: Profile;
    expected: Record<string, ParityExpected>;
  }>;
};

const parityFixture = parityData as ParityFixture;

describe("자격 규칙 엔진", () => {
  test("시연 프로필은 K-패스 지원 가능이다", () => {
    expect(evaluateBenefit(benefitById("k-pass"), profile, today).status).toBe("eligible");
  });

  test("알 수 없는 입력은 AI 추측 대신 확인 필요가 된다", () => {
    const unknownRegionProfile = { ...profile, participatingRegion: "unknown" as const };
    expect(evaluateBenefit(benefitById("k-pass"), unknownRegionProfile, today).status).toBe("needs_review");
  });

  test("필수 조건 실패는 지원 어려움이 된다", () => {
    const underageProfile = { ...profile, age: 18 };
    expect(evaluateBenefit(benefitById("k-pass"), underageProfile, today).status).toBe("ineligible");
  });

  test("신청 기간이 끝나면 규칙을 통과해도 지원 어려움이다", () => {
    const result = evaluateBenefit(benefitById("youth-rent-2026"), profile, today);
    expect(result.periodState).toBe("closed");
    expect(result.status).toBe("ineligible");
  });

  test("결과는 지원 가능, 확인 필요, 지원 어려움 순으로 정렬된다", () => {
    const results = evaluateBenefits(BENEFITS, profile, today);
    const weights = results.map(({ status }) => ({ eligible: 0, needs_review: 1, ineligible: 2 })[status]);
    expect(weights).toEqual([...weights].sort());
  });

  test("상시 혜택은 신청 가능 기간이다", () => {
    expect(periodState({ type: "always", label: "상시" }, today)).toBe("open");
  });

  test("서버가 정한 지역 범위에 맞춰 전국·지역 혜택을 남긴다", () => {
    const nationwide: Benefit = { ...benefitById("k-pass"), regions: ["national"] };
    const seoul: Benefit = { ...benefitById("national-scholarship-1"), regions: ["seoul"] };
    const sejong: Benefit = { ...benefitById("national-work-study"), regions: ["sejong"] };
    const records = [nationwide, seoul, sejong];
    expect(filterBenefitsByScope(records, "seoul").map(({ id }) => id)).toEqual(["k-pass", "national-scholarship-1"]);
    expect(filterBenefitsByScope(records, "sejong").map(({ id }) => id)).toEqual(["k-pass", "national-work-study"]);
    expect(filterBenefitsByScope(records, "both").map(({ id }) => id)).toEqual(["k-pass", "national-scholarship-1", "national-work-study"]);
    expect(filterBenefitsByScope(records, "national").map(({ id }) => id)).toEqual(["k-pass"]);
  });

  test("서버와 오프라인 판정은 같은 parity fixture에서 일치한다", () => {
    for (const parityCase of parityFixture.resultCases) {
      const asOf = new Date(`${parityCase.asOf}T12:00:00Z`);
      for (const [benefitId, expected] of Object.entries(parityCase.expected)) {
        const actual = evaluateBenefit(benefitById(benefitId), parityCase.profile, asOf);
        const projection: ParityExpected = {
          status: actual.status,
          periodState: actual.periodState,
          ...(expected.reasons ? { reasons: actual.reasons } : {})
        };
        expect(projection, `${parityCase.name} / ${benefitId}`).toEqual(expected);
      }
    }
  });
});
