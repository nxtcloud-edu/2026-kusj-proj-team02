import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";
import { LandingPage } from "./LandingPage";

describe("돈드림 소개 화면", () => {
  test("핵심 가치와 체험 진입 링크를 제공한다", () => {
    render(<LandingPage />);
    expect(screen.getByRole("heading", { name: /놓치던 혜택을/ })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /3분 진단 시작하기/ })).toHaveAttribute("href", "/app/");
    expect(screen.getByText("입력 정보 미저장")).toBeInTheDocument();
  });
});
