import { buildPrompt, extractText, renderExplanation, validatePayload } from "./core.mjs";
import { buildConversationRequest, extractIntent, buildSuggestionRequest, extractSuggestedReplies } from "./conversation.mjs";
import {
  BEDROCK_TIMEOUT_MS,
  EXPLANATION_MAX_OUTPUT_TOKENS,
} from "./limits.mjs";

const METRIC_NAMESPACE = "Dondream/AI";
const METRIC_DIMENSIONS = ["Operation", "Outcome"];
const ALLOWED_OPERATIONS = new Set(["interpret", "suggest_answers", "explain"]);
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
    ? Math.min(BEDROCK_TIMEOUT_MS, payload.timeoutMs) : BEDROCK_TIMEOUT_MS;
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
    operation = payload?.task === "interpret" || payload?.task === "suggest_answers" ? payload.task : "explain";
    const { BedrockRuntimeClient, ConverseCommand } = await import("@aws-sdk/client-bedrock-runtime");
    const client = new BedrockRuntimeClient(buildBedrockClientConfig(process.env.AWS_REGION));
    const response = await client.send(new ConverseCommand(
      buildBedrockRequest(operation, payload, process.env.BEDROCK_MODEL_ID),
    ), { abortSignal: AbortSignal.timeout(requestTimeout(payload)) });
    const result = operation === "interpret" ? extractIntent(response)
      : operation === "suggest_answers" ? extractSuggestedReplies(response)
        : { explanation: renderExplanation(payload, extractText(response)), model: process.env.BEDROCK_MODEL_ID };
    outcome = "success";
    return result;
  } catch (error) {
    // Never log request contents, user conditions, model output, or provider details.
    console.error(JSON.stringify({ name: error?.name || "Error" }));
    throw new Error("AI provider unavailable");
  } finally {
    emitMetric(operation, outcome, Date.now() - startedAt);
  }
}
