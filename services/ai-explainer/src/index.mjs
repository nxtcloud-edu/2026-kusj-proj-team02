import { composeBedrock } from "./compose-answer.mjs";
import { buildPrompt, extractText, renderExplanation, validatePayload } from "./core.mjs";
import { buildConversationRequest, extractIntent, buildSuggestionRequest, extractSuggestedReplies } from "./conversation.mjs";
import { buildGeminiRequest, invokeGemini, normalizeGeminiResponse, DEFAULT_GEMINI_MODEL_ID } from "./gemini.mjs";
import {
  AI_PROVIDER_TIMEOUT_MS,
  EXPLANATION_MAX_OUTPUT_TOKENS,
} from "./limits.mjs";

export const DEFAULT_AI_PROVIDER = "gemini";
const METRIC_NAMESPACE = "Dondream/AI";
const METRIC_DIMENSIONS = ["Operation", "Outcome"];
const ALLOWED_OPERATIONS = new Set(["interpret", "suggest_answers", "explain", "compose_answer"]);
const ALLOWED_OUTCOMES = new Set(["success", "error"]);

function boundedDuration(value) {
  return Number.isFinite(value) ? Math.max(0, Math.round(value)) : 0;
}

export function buildMetricEvent({ operation, outcome, durationMs, timestamp = Date.now() }) {
  const safeOperation = ALLOWED_OPERATIONS.has(operation) ? operation : "unknown";
  const safeOutcome = ALLOWED_OUTCOMES.has(outcome) ? outcome : "error";
  return {
    _aws: {
      Timestamp: timestamp,
      CloudWatchMetrics: [{
        Namespace: METRIC_NAMESPACE,
        Dimensions: [METRIC_DIMENSIONS],
        Metrics: [
          { Name: "InvocationCount", Unit: "Count" },
          { Name: "LatencyMs", Unit: "Milliseconds" },
        ],
      }],
    },
    Operation: safeOperation,
    Outcome: safeOutcome,
    InvocationCount: 1,
    LatencyMs: boundedDuration(durationMs),
  };
}

export function buildBedrockRequest(task, payload, modelId) {
  if (task === "compose_answer") return {modelId,...composeBedrock(payload)};
  if (task === "interpret") {
    return { modelId, ...buildConversationRequest(payload) };
  }
  if (task === "suggest_answers") {
    return { modelId, ...buildSuggestionRequest(payload) };
  }
  validatePayload(payload);
  return {
    modelId,
    system: [{ text: "당신은 한국의 대학생 지원제도 결과를 설명하는 도우미입니다. 제공된 근거 밖의 사실을 추정하지 마세요." }],
    messages: [{ role: "user", content: [{ text: buildPrompt(payload) }] }],
    inferenceConfig: { maxTokens: EXPLANATION_MAX_OUTPUT_TOKENS, temperature: 0.1, topP: 0.8 },
  };
}

export function buildBedrockClientConfig(region) {
  return { region: region || "us-east-1", maxAttempts: 1 };
}

export function requestTimeout(payload) {
  return Number.isInteger(payload?.timeoutMs) && payload.timeoutMs > 0
    ? Math.min(AI_PROVIDER_TIMEOUT_MS, payload.timeoutMs) : AI_PROVIDER_TIMEOUT_MS;
}

export function resolveAIProvider(env = process.env) {
  const provider = env.AI_PROVIDER ?? DEFAULT_AI_PROVIDER;
  if (provider !== "gemini" && provider !== "bedrock") {
    throw new Error("AI_PROVIDER must be gemini or bedrock");
  }
  return provider;
}

export async function invokeSelectedProvider(task, payload, {
  env = process.env,
  fetchImpl = globalThis.fetch,
  bedrockInvoker,
} = {}) {
  const provider = resolveAIProvider(env);
  const timeoutMs = requestTimeout(payload);

  if (provider === "gemini") {
    const apiKey = env.GEMINI_API_KEY;
    if (typeof apiKey !== "string" || !apiKey.trim()) throw new Error("GEMINI_API_KEY is required for Gemini");
    const modelId = env.GEMINI_MODEL_ID?.trim() || DEFAULT_GEMINI_MODEL_ID;
    const response = await invokeGemini(buildGeminiRequest(task, payload, modelId), apiKey, { fetchImpl, timeoutMs });
    return { provider, modelId, response: normalizeGeminiResponse(response) };
  }

  const modelId = env.BEDROCK_MODEL_ID?.trim();
  if (!modelId) throw new Error("BEDROCK_MODEL_ID is required for Bedrock");
  const request = buildBedrockRequest(task, payload, modelId);
  const region = env.AWS_REGION;
  const signal = AbortSignal.timeout(timeoutMs);
  let response;
  if (bedrockInvoker) {
    response = await bedrockInvoker({ request, region, signal });
  } else {
    const { BedrockRuntimeClient, ConverseCommand } = await import("@aws-sdk/client-bedrock-runtime");
    const client = new BedrockRuntimeClient(buildBedrockClientConfig(region));
    response = await client.send(new ConverseCommand(request), { abortSignal: signal });
  }
  return { provider, modelId, response };
}

export async function runTask(task, payload, options) {
  const { response, modelId } = await invokeSelectedProvider(task, payload, options);
  if (task === "compose_answer") return JSON.parse(extractText(response));
  if (task === "interpret") return extractIntent(response);
  if (task === "suggest_answers") return extractSuggestedReplies(response);
  return { explanation: renderExplanation(payload, extractText(response)), model: modelId };
}

function emitMetric(operation, outcome, durationMs) {
  console.log(JSON.stringify(buildMetricEvent({ operation, outcome, durationMs })));
}

export async function handler(event) {
  const startedAt = Date.now();
  let operation = "unknown";
  let outcome = "error";
  try {
    const payload = typeof event === "string" ? JSON.parse(event) : event;
    operation = ALLOWED_OPERATIONS.has(payload?.task) ? payload.task : "explain";
    const result = await runTask(operation, payload);
    outcome = "success";
    return result;
  } catch (error) {
    // Never log request contents, user conditions, model output, or provider details.
    console.error(JSON.stringify({ name: error?.name || "Error" }));
    if (error?.name === "GeminiHTTP429") return { failure:"rate_limit", retryAfter: error.retryAfter || 60 };
    if (error?.name === "GeminiHTTP503") return { failure:"unavailable" };
    throw new Error("AI provider unavailable");
  } finally {
    emitMetric(operation, outcome, Date.now() - startedAt);
  }
}
