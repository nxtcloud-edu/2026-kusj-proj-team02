import test from "node:test";
import assert from "node:assert/strict";
import { buildBedrockRequest, buildBedrockClientConfig, buildMetricEvent } from "../src/index.mjs";
import {
  AI_PROVIDER_TIMEOUT_MS,
  CONVERSATION_MAX_INPUT_CHARS,
  EXPLANATION_MAX_INPUT_CHARS,
  EXPLANATION_MAX_OUTPUT_TOKENS,
  INTERPRET_MAX_OUTPUT_TOKENS,
  SUGGESTION_MAX_INPUT_CHARS,
  SUGGESTION_MAX_OUTPUT_TOKENS,
} from "../src/limits.mjs";

const conversationPayload = {
  task: "interpret",
  message: "재학생이고 만 23세예요",
  state: { profile: {}, query: "", sort: "recommended", filters: {} },
  question: null,
  catalog: [],
  schema: { type: "object" },
};

const explanationPayload = {
  profile: { age: 23 },
  results: [{
    id: "k-pass",
    name: "K-패스",
    status: "eligible",
    periodState: "open",
    reasons: [{ tone: "pass", text: "조건 충족" }],
    officialUrl: "https://example.com",
  }],
  evidence: [],
};

const suggestionPayload = {
  question: { field: "incomeBracket", prompt: "지원구간을 알려주세요", canSkip: true },
  allowedValues: { type: "integer", min: 1, max: 10, allowUnknown: true },
  catalog: [{ id: "benefit-1", name: "혜택", officialUrl: "https://example.com", rules: [] }],
};

test("keeps model input, output, and timeout budgets explicit", () => {
  const interpret = buildBedrockRequest("interpret", conversationPayload, "test-model");
  const explain = buildBedrockRequest("explain", explanationPayload, "test-model");
  const suggest = buildBedrockRequest("suggest_answers", suggestionPayload, "test-model");

  assert.equal(interpret.inferenceConfig.maxTokens, INTERPRET_MAX_OUTPUT_TOKENS);
  assert.equal(explain.inferenceConfig.maxTokens, EXPLANATION_MAX_OUTPUT_TOKENS);
  assert.equal(suggest.inferenceConfig.maxTokens, SUGGESTION_MAX_OUTPUT_TOKENS);
  assert.equal(AI_PROVIDER_TIMEOUT_MS, 15_000);
  assert.equal(CONVERSATION_MAX_INPUT_CHARS, 30_000);
  assert.equal(EXPLANATION_MAX_INPUT_CHARS, 20_000);
  assert.equal(SUGGESTION_MAX_INPUT_CHARS, 30_000);
  assert.deepEqual(buildBedrockClientConfig(), { region: "us-east-1", maxAttempts: 1 });
  assert.deepEqual(buildBedrockClientConfig("us-east-1"), { region: "us-east-1", maxAttempts: 1 });
});

test("rejects requests beyond the operation-specific input budgets", () => {
  assert.throws(
    () => buildBedrockRequest("interpret", {
      ...conversationPayload,
      catalog: [{ id: "x".repeat(CONVERSATION_MAX_INPUT_CHARS) }],
    }, "test-model"),
    /invalid conversation payload/,
  );
  assert.throws(
    () => buildBedrockRequest("explain", {
      ...explanationPayload,
      evidence: [{ excerpt: "x".repeat(EXPLANATION_MAX_INPUT_CHARS) }],
    }, "test-model"),
    /payload too large/,
  );
});

test("emits only bounded operational dimensions and no request payload", () => {
  const event = buildMetricEvent({
    operation: "not-a-task",
    outcome: "not-a-result",
    durationMs: -10,
    timestamp: 123,
  });

  assert.equal(event._aws.Timestamp, 123);
  assert.equal(event.Operation, "unknown");
  assert.equal(event.Outcome, "error");
  assert.equal(event.InvocationCount, 1);
  assert.equal(event.LatencyMs, 0);
  assert.equal(JSON.stringify(event).includes("재학생"), false);
  assert.deepEqual(event._aws.CloudWatchMetrics[0].Metrics.map(metric => metric.Name), ["InvocationCount", "LatencyMs"]);
});

test('propagates a shorter server request budget to model cancellation', async () => {
  const { requestTimeout } = await import('../src/index.mjs');
  assert.equal(requestTimeout({ timeoutMs: 1800 }), 1800);
  assert.equal(requestTimeout({ timeoutMs: 999999 }), AI_PROVIDER_TIMEOUT_MS);
  assert.equal(requestTimeout({ timeoutMs: -1 }), AI_PROVIDER_TIMEOUT_MS);
});
