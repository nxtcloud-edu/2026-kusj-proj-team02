import { BENEFITS } from "./data/benefits.js";
import { evaluateBenefits } from "./eligibility.js";
import { requestAiExplanation, requestRecommendations } from "./api.js";
import { beginLogin, finishLoginFromCallback, isLoggedIn, logout } from "./auth.js";

const form = document.querySelector("#profile-form");
const resultsSection = document.querySelector("#results");
const resultsList = document.querySelector("#results-list");
const emptyState = document.querySelector("#empty-state");
let latestProfile = null;
let latestResults = [];
let latestEvidence = [];
let currentFilter = "all";

const authButton = document.querySelector("#auth-button");
try { await finishLoginFromCallback(); } catch (error) { console.warn(error); }
if (isLoggedIn()) authButton.textContent = "로그아웃";
authButton.addEventListener("click", async () => {
  if (isLoggedIn()) return logout();
  if (!await beginLogin()) alert("로컬 시연에서는 게스트 모드로 이용합니다. 배포 후 Cognito 로그인이 활성화됩니다.");
});

const STATUS = {
  eligible: { label: "지원 가능", icon: "✓", className: "eligible" },
  needs_review: { label: "확인 필요", icon: "?", className: "review" },
  ineligible: { label: "지원 어려움", icon: "×", className: "ineligible" }
};

function parseProfile(data) {
  const numberOrUnknown = (value) => value === "" || value === "unknown" ? "unknown" : Number(value);
  const booleanOrUnknown = (value) => value === "true" ? true : value === "false" ? false : "unknown";
  return {
    studentStatus: data.get("studentStatus"),
    age: numberOrUnknown(data.get("age")),
    citizenship: data.get("citizenship"),
    incomeBracket: numberOrUnknown(data.get("incomeBracket")),
    gradeScore: numberOrUnknown(data.get("gradeScore")),
    housing: data.get("housing") || "unknown",
    ownsHome: booleanOrUnknown(data.get("ownsHome")),
    participatingRegion: booleanOrUnknown(data.get("participatingRegion"))
  };
}

function escapeHtml(value) {
  return String(value).replace(/[&<>'"]/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;" }[char]));
}

function renderResultCard(result) {
  const meta = STATUS[result.status];
  const reasons = result.reasons.map((reason) => `<li class="reason-${reason.tone}"><span>${reason.tone === "pass" ? "✓" : reason.tone === "fail" ? "×" : "!"}</span>${escapeHtml(reason.text)}</li>`).join("");
  const documents = result.documents.map((item) => `<li>${escapeHtml(item)}</li>`).join("");
  return `
    <article class="result-card result-${meta.className}" data-status="${result.status}">
      <div class="result-card-top">
        <div class="result-title-wrap"><span class="result-category">${escapeHtml(result.category)}</span><h3>${escapeHtml(result.name)}</h3><p>${escapeHtml(result.provider)}</p></div>
        <span class="pill pill-${meta.className}"><b>${meta.icon}</b>${meta.label}</span>
      </div>
      <p class="result-description">${escapeHtml(result.summary)}</p>
      <div class="result-highlight"><span>지원 내용</span><strong>${escapeHtml(result.benefit)}</strong></div>
      <div class="result-columns">
        <div><h4>판정 근거</h4><ul class="reason-list">${reasons}</ul></div>
        <div><h4>필요 서류</h4><ul class="document-list">${documents}</ul></div>
      </div>
      <div class="result-meta"><span><b>신청 기간</b>${escapeHtml(result.period.label)}</span><span><b>기준일</b>${escapeHtml(result.verifiedAt)}</span></div>
      <p class="source-note">${escapeHtml(result.sourceNote)}</p>
      <div class="result-actions"><a class="button button-secondary button-small" href="${result.officialUrl}" target="_blank" rel="noopener">공식 안내 보기</a><a class="button button-primary button-small" href="${result.applyUrl}" target="_blank" rel="noopener">신청 경로 열기 <span aria-hidden="true">↗</span></a></div>
    </article>`;
}

function updateCounts() {
  const counts = latestResults.reduce((acc, item) => ({ ...acc, [item.status]: acc[item.status] + 1 }), { eligible: 0, needs_review: 0, ineligible: 0 });
  document.querySelector("#count-all").textContent = latestResults.length;
  document.querySelector("#count-eligible").textContent = counts.eligible;
  document.querySelector("#count-review").textContent = counts.needs_review;
  document.querySelector("#count-ineligible").textContent = counts.ineligible;
  document.querySelector("#result-summary").textContent = `지원 가능 ${counts.eligible}개, 추가 확인 ${counts.needs_review}개를 찾았습니다.`;
}

function renderResults() {
  const filtered = currentFilter === "all" ? latestResults : latestResults.filter((item) => item.status === currentFilter);
  resultsList.innerHTML = filtered.map(renderResultCard).join("");
  emptyState.hidden = filtered.length > 0;
  updateCounts();
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  latestProfile = parseProfile(new FormData(form));
  const query = new FormData(form).get("query")?.trim() || "";
  latestResults = evaluateBenefits(BENEFITS, latestProfile, new Date("2026-12-06T12:00:00+09:00"));
  try {
    const remote = await requestRecommendations(latestProfile, query);
    if (remote?.results?.length) {
      latestResults = remote.results;
      latestEvidence = remote.evidence || [];
    }
  } catch (error) {
    console.warn("API를 사용할 수 없어 내장 데모 데이터로 판정합니다.", error);
  }
  resultsSection.hidden = false;
  currentFilter = "all";
  document.querySelectorAll(".result-tabs button").forEach((button) => button.classList.toggle("active", button.dataset.filter === "all"));
  renderResults();
  resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
});

document.querySelector("#demo-button").addEventListener("click", () => {
  const set = (name, value) => {
    const item = form.elements.namedItem(name);
    if (item instanceof RadioNodeList) item.value = value;
    else item.value = value;
  };
  set("studentStatus", "enrolled"); set("age", "23"); set("citizenship", "KR");
  set("incomeBracket", "4"); set("gradeScore", "88"); set("housing", "separateRent");
  set("ownsHome", "false"); set("participatingRegion", "true");
  set("query", "통학 교통비와 생활비 부담을 줄이고 싶어요");
  form.requestSubmit();
});

document.querySelector("#reset-button").addEventListener("click", () => {
  form.reset(); resultsSection.hidden = true; latestProfile = null; latestResults = []; latestEvidence = [];
  window.scrollTo({ top: 0, behavior: "smooth" });
});

document.querySelectorAll(".result-tabs button").forEach((button) => button.addEventListener("click", () => {
  currentFilter = button.dataset.filter;
  document.querySelectorAll(".result-tabs button").forEach((item) => item.classList.toggle("active", item === button));
  renderResults();
}));

document.querySelector("#ai-button").addEventListener("click", async (event) => {
  const panel = document.querySelector("#ai-explanation");
  const text = document.querySelector("#ai-explanation-text");
  const label = document.querySelector("#ai-mode-label");
  event.currentTarget.disabled = true;
  event.currentTarget.textContent = "설명 생성 중…";
  try {
    const payload = { profile: latestProfile, results: latestResults.map(({ id, name, status, reasons, sourceNote, officialUrl }) => ({ id, name, status, reasons, sourceNote, officialUrl })), evidence: latestEvidence.slice(0, 6) };
    const remote = await requestAiExplanation(payload);
    if (remote?.explanation) {
      text.textContent = remote.explanation;
      label.textContent = "Lambda + Amazon Bedrock";
    } else {
      const top = latestResults.filter((item) => item.status !== "ineligible").slice(0, 2).map((item) => item.name).join(", ");
      text.textContent = `${top || "현재 조건의 혜택"}을 우선 확인해보세요. ‘확인 필요’ 항목은 입력 정보가 부족하거나 기관의 별도 심사가 필요한 경우입니다. 신청 전 각 카드의 공식 안내에서 최신 조건과 기간을 다시 확인해야 합니다.`;
      label.textContent = "오프라인 시연용 설명";
    }
    panel.hidden = false;
  } catch (error) {
    panel.hidden = false; label.textContent = "연결 오류";
    text.textContent = "AI 설명 서버에 연결하지 못했습니다. 규칙 판정 결과와 공식 출처는 그대로 확인할 수 있습니다.";
  } finally {
    event.currentTarget.disabled = false;
    event.currentTarget.textContent = "AI로 결과 쉽게 설명";
  }
});
