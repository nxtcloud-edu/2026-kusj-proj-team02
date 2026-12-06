import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";
import { BENEFITS } from "../../domain/benefits/catalog";
import { evaluateBenefit } from "../../domain/eligibility/evaluate";
import type { Profile } from "../../domain/types";
import { ResultCard } from "./ResultCard";

const profile: Profile = {
  studentStatus: "enrolled",
  age: 23,
  citizenship: "KR",
  incomeBracket: 4,
  gradeScore: 88,
  housing: "separateRent",
  ownsHome: false,
  participatingRegion: true
};

describe("혜택 결과 카드", () => {
  test("판정, 근거, 공식 안내 링크를 함께 표시한다", () => {
    const benefit = BENEFITS.find((item) => item.id === "k-pass");
    if (!benefit) throw new Error("K-패스 fixture가 없습니다.");
    const result = evaluateBenefit(benefit, profile, new Date("2026-12-06T12:00:00+09:00"));
    render(<ResultCard result={result} />);

    expect(screen.getByRole("heading", { name: "K-패스" })).toBeInTheDocument();
    expect(screen.getByText("지원 가능")).toBeInTheDocument();
    expect(screen.getByText("만 19세 이상 조건 충족")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "공식 안내 보기" })).toHaveAttribute("href", result.officialUrl);
  });
});
