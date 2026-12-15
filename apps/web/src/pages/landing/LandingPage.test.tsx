import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";
import { LandingPage } from "./LandingPage";

describe("돈드림 소개 화면", () => {
  test("핵심 가치와 체험 진입 링크를 제공한다", () => {
    render(<LandingPage />);
    expect(screen.getByRole("heading", { name: /나에게 맞는 혜택/ })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /혜택 찾기/ })).toHaveAttribute("href", "/app/");
    fireEvent.click(screen.getByRole("button", {name: "교통비 혜택"}));
    expect(screen.getByText(/K-패스 카드를/)).toBeInTheDocument();
    expect(screen.getByText(/게스트 답변은 서버에 저장하지 않아요/)).toBeInTheDocument();
  });
});
