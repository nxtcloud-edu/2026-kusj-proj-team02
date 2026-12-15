import type {
  AiExplanationResponse,
  ChatRequest,
  Scholarship,
  OfficialCard,
  ChatTurn,
  EducationOption,
  EvaluatedBenefit,
  Profile
} from "../../domain/types";

export class ApiError extends Error {
  constructor(public status: number) { super(`API 요청 실패 (${status})`); }
}

function configuredApiBaseUrl(): string | null {
  const configured = window.CAMPUS_FIT_CONFIG?.apiBaseUrl?.trim();
  if (configured) return configured.replace(/\/$/, "");
  return import.meta.env.DEV ? "" : null;
}

async function postJson<T>(path: string, payload: unknown, signal?: AbortSignal, report?:(stage:string)=>void): Promise<T | null> {
  const apiBaseUrl = configuredApiBaseUrl();
  if (apiBaseUrl === null) return null;
  const response = await fetch(`${apiBaseUrl}${path}`, {
    method: "POST",
    signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(20000)]) : AbortSignal.timeout(20000),
    headers: {
      ...(report ? { Accept:"application/x-ndjson" } : {}),
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });

  if (!response.ok) throw new ApiError(response.status);
  if (report && response.headers?.get("content-type")?.includes("application/x-ndjson") && response.body) {
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let pending = "";
    try {
      while (true) {
        const chunk = await reader.read();
        if (chunk.done) break;
        const lines = (pending + chunk.value).split("\n");
        pending = lines.pop() ?? "";
        for (const line of lines) {
          if (!line.trim()) continue;
          const event = JSON.parse(line);
          if (event.error) throw new ApiError(event.error);
          if (event.stage) report(event.stage);
          if (event.turn) return event.turn as T;
        }
      }
      throw new Error("incomplete chat response");
    } finally { reader.releaseLock(); }
  }
  return response.json() as Promise<T>;
}

async function getJson<T>(path: string): Promise<T | null> {
  const apiBaseUrl = configuredApiBaseUrl();
  if (apiBaseUrl === null) return null;
  const response = await fetch(`${apiBaseUrl}${path}`, {
    signal: AbortSignal.timeout(8000),
    headers: { "Accept": "application/json" }
  });
  if (!response.ok) throw new ApiError(response.status);
  return response.json() as Promise<T>;
}

export function requestChat(request: ChatRequest, signal?: AbortSignal, report?:(stage:string)=>void): Promise<ChatTurn | null> {
  return postJson<ChatTurn>("/api/chat", request, signal, report);
}

export async function requestMajors(query: string): Promise<EducationOption[] | null> {
  const response = await getJson<{ results: EducationOption[] }>(
    `/api/education/majors?q=${encodeURIComponent(query)}`
  );
  return response?.results ?? null;
}

export function requestAiExplanation(payload: {
  profile: Profile;
  query: string;
  regionScope: ChatRequest['state']['regionScope'];
  results: Array<Pick<EvaluatedBenefit, "id">>;
}): Promise<AiExplanationResponse | null> {
  return postJson<AiExplanationResponse>("/api/ai/explain", payload);
}

export function requestOfficial(topic: string, scope: string) {
  return getJson<{status: 'ok' | 'empty' | 'unavailable'; results: OfficialCard[]}>(
    '/api/official?' + new URLSearchParams({topic, scope}).toString()
  );
}

export function watchScholarships(ids: string[], tags: string[]) {
  return postJson<{items: Scholarship[]}>('/api/scholarships/updates', {ids, tags});
}
