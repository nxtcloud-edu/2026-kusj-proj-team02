const config = window.CAMPUS_FIT_CONFIG || {};

export async function requestAiExplanation(payload) {
  if (!config.apiBaseUrl) return null;
  const token = sessionStorage.getItem("campusFitAccessToken");
  const response = await fetch(`${config.apiBaseUrl.replace(/\/$/, "")}/api/ai/explain`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {})
    },
    body: JSON.stringify(payload)
  });
  if (!response.ok) throw new Error(`AI 설명 요청 실패 (${response.status})`);
  return response.json();
}

export async function requestRecommendations(profile, query = "") {
  if (!config.apiBaseUrl) return null;
  const response = await fetch(`${config.apiBaseUrl.replace(/\/$/, "")}/api/recommend`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ profile, query })
  });
  if (!response.ok) throw new Error(`추천 API 요청 실패 (${response.status})`);
  return response.json();
}
