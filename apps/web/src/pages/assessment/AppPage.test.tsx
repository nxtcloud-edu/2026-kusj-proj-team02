import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, test } from "vitest";
import { AppPage } from "./AppPage";

describe("돈드림 React 체험 흐름", () => {
  beforeEach(() => {
    window.CAMPUS_FIT_CONFIG = {};
    sessionStorage.clear();
  });

  test("예시 입력에서 결과 생성과 상태 필터까지 동작한다", async () => {
    render(<AppPage />);
    fireEvent.click(screen.getByRole("button", { name: "예시 입력" }));

    expect(await screen.findByRole("heading", { name: "조건에 따른 탐색 결과" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "K-패스" })).toBeInTheDocument();
    expect(screen.getByText("현재는 오프라인 시연 데이터로 판정했습니다.")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /지원 어려움/ }));
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "2026 청년월세 지원사업" })).toBeInTheDocument();
      expect(screen.queryByRole("heading", { name: "K-패스" })).not.toBeInTheDocument();
    });
  });
});
