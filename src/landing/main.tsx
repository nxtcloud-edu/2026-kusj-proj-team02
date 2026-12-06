import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "../../assets/styles.css";
import { LandingPage } from "./LandingPage";

const root = document.getElementById("root");
if (!root) throw new Error("React 루트 요소를 찾을 수 없습니다.");

createRoot(root).render(
  <StrictMode>
    <LandingPage />
  </StrictMode>
);
