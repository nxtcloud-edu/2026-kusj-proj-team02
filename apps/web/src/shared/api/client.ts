import type {
  AiExplanationResponse,
  ChatRequest,
  ChatTurn,
  EvaluatedBenefit,
  Profile
} from "../../domain/types";

export class ApiError extends Error {
  constructor(public status: number) { super(`API 요청 실패 (${status})`); }
}


function authorizationHeaders(): Record<string, string> {
  const token = sessionStorage.getItem("campusFitAccessToken");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function postJson<T>(path: string, payload: unknown): Promise<T | null> {
  const config = window.CAMPUS_FIT_CONFIG ?? {};
  if (!config.apiBaseUrl) return null;
  const response = await fetch(`${config.apiBaseUrl.replace(/\/$/, "")}${path}`, {
    method: "POST",
    signal: AbortSignal.timeout(20000),
    headers: {
      "Content-Type": "application/json",
      ...authorizationHeaders()
    },
    body: JSON.stringify(payload)
  });

  if (!response.ok) throw new ApiError(response.status);
  return response.json() as Promise<T>;
}

export function requestChat(request: ChatRequest): Promise<ChatTurn | null> {
  return postJson<ChatTurn>("/api/chat", request);
}

export function requestAiExplanation(payload: {
  profile: Profile;
  query: string;
  results: Array<Pick<EvaluatedBenefit, "id">>;
}): Promise<AiExplanationResponse | null> {
  return postJson<AiExplanationResponse>("/api/ai/explain", payload);
}
