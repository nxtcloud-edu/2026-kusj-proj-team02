const STATUS_LABELS = Object.freeze({ eligible: "지원 가능", needs_review: "확인 필요", ineligible: "지원 어려움" });

export function validatePayload(payload) {
  if (!payload || typeof payload !== "object") throw new Error("payload must be an object");
  if (!Array.isArray(payload.results) || payload.results.length === 0 || payload.results.length > 10) throw new Error("results must contain 1-10 items");
  const serialized = JSON.stringify(payload);
  if (serialized.length > 20_000) throw new Error("payload too large");
  return payload;
}

export function buildPrompt(payload) {
  validatePayload(payload);
  const evidence = payload.results.map((result, index) => {
    const reasons = (result.reasons || []).map((reason) => `- ${reason.text}`).join("\n");
    return `[${index + 1}] ${result.name}\n상태: ${STATUS_LABELS[result.status] || result.status}\n근거:\n${reasons}\n주의: ${result.sourceNote || "없음"}\n공식 URL: ${result.officialUrl}`;
  }).join("\n\n");
  const retrieved = (payload.evidence || []).map((item, index) => `[검색 근거 ${index + 1}] ${item.title}\n${item.excerpt}\n출처: ${item.sourceUrl}`).join("\n\n");
  return `아래 규칙 엔진 결과와 공식 원문 검색 근거만 사용해 대학생에게 이해하기 쉬운 한국어 설명을 작성하세요.\n\n[규칙 판정]\n${evidence}\n\n[공식 원문 벡터 검색]\n${retrieved || "검색 근거 없음"}\n\n요구사항:\n1. 첫 문장에서 우선 확인할 혜택을 요약합니다.\n2. 각 상태를 바꾸거나 새로운 자격 조건을 만들어내지 않습니다.\n3. '확인 필요'는 어떤 정보를 공식 기관에서 확인해야 하는지 설명합니다.\n4. 신청 기간이 끝난 항목을 신청 가능하다고 표현하지 않습니다.\n5. 450자 이내의 평문으로 답하고 마지막에 공식 URL 확인을 권합니다.`;
}

export function extractText(response) {
  const content = response?.output?.message?.content;
  const text = Array.isArray(content) ? content.find((item) => typeof item.text === "string")?.text : "";
  if (!text) throw new Error("model returned no text");
  return text.trim();
}
