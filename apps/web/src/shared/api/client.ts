import type {
  AiExplanationResponse,
  Evidence,
  EvaluatedBenefit,
  Profile,
  RecommendResponse
} from "../../domain/types";

const config = window.CAMPUS_FIT_CONFIG ?? {};

function authorizationHeaders(): Record<string, string> {
  const token = sessionStorage.getItem("campusFitAccessToken");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function postJson<T>(path: string, payload: unknown): Promise<T | null> {
  if (!config.apiBaseUrl) return null;
  const response = await fetch(`${config.apiBaseUrl.replace(/\/$/, "")}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authorizationHeaders()
    },
    body: JSON.stringify(payload)
  });

  if (!response.ok) throw new Error(`API 요청 실패 (${response.status})`);
  return response.json() as Promise<T>;
}

export function requestRecommendations(profile: Profile, query = ""): Promise<RecommendResponse | null> {
  return postJson<RecommendResponse>("/api/recommend", { profile, query });
}

export function requestAiExplanation(payload: {
  profile: Profile;
  results: Array<Pick<EvaluatedBenefit, "id" | "name" | "status" | "reasons" | "sourceNote" | "officialUrl">>;
  evidence: Evidence[];
}): Promise<AiExplanationResponse | null> {
  return postJson<AiExplanationResponse>("/api/ai/explain", payload);
}
