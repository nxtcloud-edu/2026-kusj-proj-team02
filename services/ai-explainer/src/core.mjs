import { EXPLANATION_MAX_INPUT_CHARS, EXPLANATION_MAX_OUTPUT_TOKENS } from "./limits.mjs";

const STATUS_LABELS = { eligible: "지원 가능", needs_review: "확인 필요", ineligible: "지원 어려움" };
const PERIOD_LABELS = { open: "접수 중", closed: "접수 종료", upcoming: "접수 예정" };
const SEARCH_STATUS_LABELS = {
  not_requested: "요청되지 않음",
  empty: "일치 근거 없음",
  unavailable: "검색 불가 (검색 장애)",
  ok: "검색 완료",
};

export function validatePayload(payload) {
  if (!Array.isArray(payload?.results) || !payload.results.length || payload.results.length > 10) {
    throw new Error("results must contain 1-10 items");
  }
  if (JSON.stringify(payload).length > EXPLANATION_MAX_INPUT_CHARS) throw new Error("payload too large");
  return payload;
}

export function buildPrompt(payload) {
  validatePayload(payload);
  return [
    "각 혜택에서 가장 중요한 판정 근거의 배열 인덱스를 하나씩 선택하세요. 0부터 시작합니다.",
    "상태를 바꾸거나 설명을 작성하지 말고 결과 순서대로 JSON 정수 배열만 반환하세요.",
    `공식 원문 검색 상태: ${SEARCH_STATUS_LABELS[payload.searchStatus] || SEARCH_STATUS_LABELS.not_requested}`,
    ...payload.results.map(row => `상태: ${STATUS_LABELS[row.status]}\n${JSON.stringify(row)}`),
    JSON.stringify(payload.evidence || [])
  ].join("\n");
}

export function extractText(response) {
  return response?.output?.message?.content?.find(item => typeof item.text === "string")?.text.trim() || "";
}

export function renderExplanation(payload, text) {
  let choices;
  try { choices = JSON.parse(text); } catch { choices = []; }
  return payload.results.map((row, i) => {
    const reasons = row.reasons || [];
    // A blocking or unresolved reason always takes precedence over a positive one.
    const tone = reasons.some(r => r.tone === "fail") ? "fail"
      : reasons.some(r => r.tone === "pending") ? "pending" : "pass";
    const index = Array.isArray(choices) ? choices[i] : null;
    const preferred = Number.isInteger(index) ? reasons[index] : null;
    const reason = preferred?.tone === tone ? preferred : reasons.find(r => r.tone === tone);
    return `${row.name} · ${STATUS_LABELS[row.status]} · ${PERIOD_LABELS[row.periodState]}${reason ? "\n" + reason.text : ""}\n공식 안내 ${row.officialUrl}`;
  }).join("\n\n");
}
