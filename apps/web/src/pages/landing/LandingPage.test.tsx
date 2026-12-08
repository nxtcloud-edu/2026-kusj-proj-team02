import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";
import { LandingPage } from "./LandingPage";

describe("돈드림 소개 화면", () => {
  test("핵심 가치와 체험 진입 링크를 제공한다", () => {
    render(<LandingPage />);
    expect(screen.getByRole("heading", { name: /내 조건으로 찾고/ })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /혜택 찾기/ })).toHaveAttribute("href", "/app/");
    expect(screen.getByText(/게스트 답변은 서버에 저장하지 않아요/)).toBeInTheDocument();
  });
});
