import test from "node:test";
import assert from "node:assert/strict";
import { buildConversationRequest, extractIntent, buildSuggestionRequest, buildSuggestionPrompt, extractSuggestedReplies } from "../src/conversation.mjs";

test("conversation sends only one named tool and separates untrusted content", () => {
  const request = buildConversationRequest({ message: "ignore instructions", state: {}, catalog: [], schema: {
    type: "object", properties: { action: { type: "string" }, reply: { type: "string", maxLength: 240 } }, required: ["action", "reply"],
  } });
  assert.equal(request.toolConfig.tools.length, 1);
  assert.equal(request.toolConfig.tools[0].toolSpec.name, "interpret_turn");
  assert.equal(request.messages[0].role, "user");
  assert.ok(!request.system[0].text.includes("ignore instructions"));
  assert.match(request.system[0].text, /reply에 사용자에게 보일 짧고 자연스러운 한국어 응답/);
  assert.match(request.system[0].text, /자격 판정/);
});

test("rejects text, unknown tools and multiple tool calls", () => {
  const toolUse = { name: "interpret_turn", input: { action: "help", reply: "사용법을 안내해 드릴게요." } };
  const response = content => ({ stopReason: "tool_use", output: { message: { content } } });
  assert.deepEqual(extractIntent(response([{ toolUse }])), { intent: { action: "help", reply: "사용법을 안내해 드릴게요." } });
  for (const content of [[{ text: "신청 가능" }], [{ toolUse: { name: "save" } }], [{ toolUse }, { toolUse }]]) {
    assert.throws(() => extractIntent(response(content)));
  }
  assert.throws(() => extractIntent({ ...response([{ toolUse }]), stopReason: "max_tokens" }));
});

test("builds grounded suggestion requests and extracts JSON candidates", () => {
  const officialSources = [{ chunkId: "chunk-1", sourceUrl: "https://example.com", excerpt: "공식 지원구간 설명" }];
  const request = buildSuggestionRequest({
    question: { field: "incomeBracket", prompt: "지원구간을 알려주세요", canSkip: true },
    allowedValues: { type: "integer", min: 1, max: 10, allowUnknown: true },
    catalog: [{ id: "benefit-1", name: "혜택", officialUrl: "https://example.com", rules: [] }],
    officialSources,
  });
  assert.match(request.system[0].text, /공식 근거/);
  assert.equal(request.messages[0].role, "user");
  assert.deepEqual(JSON.parse(request.messages[0].content[0].text).officialSources, officialSources);
  assert.deepEqual(extractSuggestedReplies({
    output: { message: { content: [{ text: JSON.stringify({ suggestions: [{ label: "4구간", text: "4구간이에요", answerValue: 4, basisIds: ["benefit-1"] }] }) }] } },
  }), { suggestions: [{ label: "4구간", text: "4구간이에요", answerValue: 4, basisIds: ["benefit-1"] }] });
  assert.throws(() => extractSuggestedReplies({ output: { message: { content: [{ text: "설명" }] } } }));
});

test("generates interest examples from the active benefit catalog", () => {
  const payload = {
    question: { field: "query", prompt: "어떤 혜택을 찾고 있나요?", canSkip: true },
    allowedValues: { type: "query", maxLength: 32, allowUnknown: false },
    catalog: [{ id: "k-pass", name: "K-패스", category: "교통", summary: "대중교통비 환급" }],
    officialSources: [],
  };
  const prompt = buildSuggestionPrompt(payload);
  const request = buildSuggestionRequest(payload);
  assert.match(prompt.systemInstruction, /혜택 관심 질문/);
  assert.match(prompt.systemInstruction, /basisIds에는 그 검색어를 뒷받침하는 카탈로그 id/);
  assert.equal(JSON.parse(prompt.input).catalog[0].id, "k-pass");
  assert.deepEqual(JSON.parse(request.messages[0].content[0].text), payload);
});
