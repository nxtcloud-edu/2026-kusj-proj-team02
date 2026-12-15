import test from "node:test";
import assert from "node:assert/strict";
import {
  DEFAULT_AI_PROVIDER,
  invokeSelectedProvider,
  resolveAIProvider,
  runTask,
} from "../src/index.mjs";
import {
  buildGeminiRequest,
  buildGeminiIntentSchema,
  DEFAULT_GEMINI_MODEL_ID,
  normalizeGeminiResponse,
} from "../src/gemini.mjs";

const conversationPayload = {
  message: "재학생이고 만 23세예요",
  state: { profile: {}, query: "", sort: "recommended", filters: {} },
  question: null,
  catalog: [],
  schema: { type: "object", properties: { action: { type: "string" }, reply: { type: "string", maxLength: 240 } },
    required: ["action", "reply"] },
};

const suggestionPayload = {
  question: { field: "incomeBracket", prompt: "지원구간을 알려주세요", canSkip: true },
  allowedValues: { type: "integer", min: 1, max: 10, allowUnknown: true },
  catalog: [],
};

const explanationPayload = {
  results: [{
    id: "k-pass", name: "K-패스", status: "eligible", periodState: "open",
    reasons: [{ tone: "pass", text: "조건 충족" }], officialUrl: "https://example.com",
  }],
  evidence: [],
};

const typedIntentSchema = {
  type: "object",
  $defs: {
    DraftProfile: {
      type: "object",
      properties: {
        age: { anyOf: [{ type: "integer", minimum: 14, maximum: 100 }, { type: "null" }] },
        incomeBracket: { anyOf: [
          { type: "integer", minimum: 1, maximum: 10 },
          { type: "string", const: "unknown" },
          { type: "null" },
        ] },
        ownsHome: { anyOf: [{ type: "boolean" }, { type: "string", const: "unknown" }, { type: "null" }] },
        studentStatus: { anyOf: [{ type: "string", enum: ["enrolled", "new"] }, { type: "null" }] },
      },
    },
    ResultFilters: {
      type: "object",
      properties: {
        status: { anyOf: [{ type: "string", enum: ["eligible", "needs_review"] }, { type: "null" }] },
        category: { anyOf: [{ type: "string", maxLength: 100 }, { type: "null" }] },
      },
    },
  },
  properties: {
    action: { type: "string", enum: ["recommend", "help"] },
    reply: { type: "string", maxLength: 240 },
    profile: { anyOf: [{ $ref: "#/$defs/DraftProfile" }, { type: "null" }] },
    quotes: { type: "object", maxProperties: 8, additionalProperties: { type: "string" } },
    filters: { anyOf: [{ $ref: "#/$defs/ResultFilters" }, { type: "null" }] },
    query: { anyOf: [{ type: "string", maxLength: 300 }, { type: "null" }] },
  },
  required: ["action", "reply"],
};

test("selects Gemini by default and rejects unknown providers", () => {
  assert.equal(DEFAULT_AI_PROVIDER, "gemini");
  assert.equal(resolveAIProvider({}), "gemini");
  assert.equal(resolveAIProvider({ AI_PROVIDER: "bedrock" }), "bedrock");
  assert.throws(() => resolveAIProvider({ AI_PROVIDER: "auto" }), /AI_PROVIDER must be gemini or bedrock/);
});

test("builds stateless Gemini requests for the three existing Lambda tasks", () => {
  const interpret = buildGeminiRequest("interpret", conversationPayload);
  const suggest = buildGeminiRequest("suggest_answers", suggestionPayload, "model-override");
  const explain = buildGeminiRequest("explain", explanationPayload);

  assert.equal(interpret.model, DEFAULT_GEMINI_MODEL_ID);
  assert.equal(interpret.store, false);
  assert.equal(interpret.tools.length, 1);
  assert.equal(interpret.tools[0].name, "interpret_turn");
  assert.equal(interpret.tools[0].parameters.properties.reply.type, "string");
  assert.ok(interpret.tools[0].parameters.required.includes("reply"));
  assert.deepEqual(interpret.generation_config.tool_choice, {
    allowed_tools: { mode: "any", tools: ["interpret_turn"] },
  });
  assert.equal(interpret.input, JSON.stringify({
    message: conversationPayload.message,
    state: conversationPayload.state,
    question: conversationPayload.question,
    catalog: conversationPayload.catalog,
  }));
  assert.equal(suggest.model, "model-override");
  assert.equal(suggest.store, false);
  assert.equal(suggest.tools, undefined);
  assert.match(suggest.system_instruction, /공식 근거/);
  assert.equal(explain.store, false);
  assert.match(explain.input, /공식 원문 검색 상태/);
  assert.throws(() => buildGeminiRequest("unexpected", {}), /unsupported AI task/);
});

test("flattens the API intent schema for Gemini and restores server-native value types", () => {
  const schema = buildGeminiIntentSchema(typedIntentSchema);
  const serialized = JSON.stringify(schema);
  assert.doesNotMatch(serialized, /\$ref|\$defs|anyOf|additionalProperties/);
  assert.deepEqual(schema.required, ["action", "reply"]);
  assert.deepEqual(schema.properties.profile.properties.studentStatus.enum, ["enrolled", "new"]);
  assert.deepEqual(schema.properties.profile.properties.ownsHome.enum, ["true", "false", "unknown"]);
  assert.match(schema.properties.profile.properties.age.description, /14~100/);
  assert.deepEqual(Object.keys(schema.properties.quotes.properties), ["age", "incomeBracket", "ownsHome", "studentStatus", "majorId", "majorTrack", "additionalMajor", "yearLevel"]);

  const response = normalizeGeminiResponse({
    status: "requires_action",
    steps: [{ type: "function_call", name: "interpret_turn", arguments: {
      action: "recommend", reply: "조건을 확인하고 혜택을 찾아볼게요.",
      profile: { age: "23", incomeBracket: "4", ownsHome: "false", studentStatus: "enrolled" },
      quotes: { age: "만 23세", incomeBracket: "4구간", ownsHome: "자가가 아니에요" },
    } }],
  });
  assert.deepEqual(response.output.message.content[0].toolUse.input.profile, {
    age: 23, incomeBracket: 4, ownsHome: false, studentStatus: "enrolled",
  });
  assert.equal(response.output.message.content[0].toolUse.input.reply, "조건을 확인하고 혜택을 찾아볼게요.");
});

test("normalizes Gemini steps into the existing validated response contract", () => {
  const toolResponse = normalizeGeminiResponse({
    status: "requires_action",
    steps: [
      { type: "thought", summary: "ignored" },
      { type: "function_call", name: "interpret_turn", arguments: { action: "help", reply: "사용법을 안내해 드릴게요." } },
    ],
  });
  assert.equal(toolResponse.stopReason, "tool_use");
  assert.deepEqual(toolResponse.output.message.content, [
    { toolUse: { name: "interpret_turn", input: { action: "help", reply: "사용법을 안내해 드릴게요." } } },
  ]);

  const textResponse = normalizeGeminiResponse({
    status: "completed",
    steps: [{ type: "model_output", content: [{ type: "text", text: "설명" }] }],
  });
  assert.equal(textResponse.stopReason, "end_turn");
  assert.equal(textResponse.output.message.content[0].text, "설명");
  assert.throws(() => normalizeGeminiResponse({ status: "failed", steps: [] }), /invalid Gemini interaction response/);
});

test("default Gemini selection makes one Gemini request and never calls Bedrock", async () => {
  let fetchCalls = 0;
  let bedrockCalls = 0;
  const result = await runTask("interpret", conversationPayload, {
    env: { GEMINI_API_KEY: "server-key" },
    fetchImpl: async (url, options) => {
      fetchCalls += 1;
      assert.equal(url, "https://generativelanguage.googleapis.com/v1beta/interactions");
      assert.equal(options.headers["x-goog-api-key"], "server-key");
      assert.equal(options.signal.aborted, false);
      return {
        ok: true,
        json: async () => ({
          status: "requires_action",
          steps: [{ type: "function_call", name: "interpret_turn", arguments: { action: "help" } }],
        }),
      };
    },
    bedrockInvoker: async () => { bedrockCalls += 1; throw new Error("must not call Bedrock"); },
  });

  assert.deepEqual(result, { intent: { action: "help" } });
  assert.equal(fetchCalls, 1);
  assert.equal(bedrockCalls, 0);
});

test("Bedrock selection makes one Bedrock request and never calls Gemini", async () => {
  let fetchCalls = 0;
  let bedrockCalls = 0;
  const result = await runTask("interpret", conversationPayload, {
    env: { AI_PROVIDER: "bedrock", BEDROCK_MODEL_ID: "bedrock-test-model", AWS_REGION: "us-east-1" },
    fetchImpl: async () => { fetchCalls += 1; throw new Error("must not call Gemini"); },
    bedrockInvoker: async ({ request, region, signal }) => {
      bedrockCalls += 1;
      assert.equal(request.modelId, "bedrock-test-model");
      assert.equal(region, "us-east-1");
      assert.equal(signal.aborted, false);
      return { stopReason: "tool_use", output: { message: { content: [
        { toolUse: { name: "interpret_turn", input: { action: "help" } } },
      ] } } };
    },
  });

  assert.deepEqual(result, { intent: { action: "help" } });
  assert.equal(fetchCalls, 0);
  assert.equal(bedrockCalls, 1);
});

test("missing Gemini credentials or provider failure does not trigger Bedrock fallback", async () => {
  let bedrockCalls = 0;
  await assert.rejects(
    invokeSelectedProvider("interpret", conversationPayload, {
      env: { AI_PROVIDER: "gemini", BEDROCK_MODEL_ID: "configured-but-not-selected" },
      bedrockInvoker: async () => { bedrockCalls += 1; },
    }),
    /GEMINI_API_KEY is required for Gemini/,
  );
  await assert.rejects(
    invokeSelectedProvider("interpret", conversationPayload, {
      env: { AI_PROVIDER: "gemini", GEMINI_API_KEY: "server-key", BEDROCK_MODEL_ID: "configured-but-not-selected" },
      fetchImpl: async () => ({ ok: false }),
      bedrockInvoker: async () => { bedrockCalls += 1; },
    }),
    /Gemini request failed/,
  );
  assert.equal(bedrockCalls, 0);
});

test("compose_answer uses the selected provider and returns structured paragraphs", async () => {
  const payload = {context:{request:"지금 가능해?", history:[{user:"근로",assistant:"국가근로"}], records:[]}};
  const output = {paragraphs:[{text:"어떤 공고인가요?",sourceIds:[]}],suggestions:[]};
  const text = JSON.stringify(output);
  const result = await runTask("compose_answer",payload,{
    env:{GEMINI_API_KEY:"test"},
    fetchImpl: async (_,options)=>{
      const body=JSON.parse(options.body);
      assert.equal(body.store,false);
      assert.deepEqual(JSON.parse(body.input),payload.context);
      assert.ok(body.response_format.schema.properties.paragraphs);
      return {ok:true,json:async()=>({status:"completed",steps:[{type:"model_output",content:[{type:"text",text}]}]})};
    }
  });
  assert.deepEqual(result,output);
  const other=await runTask("compose_answer",payload,{
    env:{AI_PROVIDER:"bedrock",BEDROCK_MODEL_ID:"mock",AWS_REGION:"us-east-1"},
    bedrockInvoker:async ({request})=>{
      assert.deepEqual(JSON.parse(request.messages[0].content[0].text),payload.context);
      return {output:{message:{content:[{text}]}}};
    }
  });
  assert.deepEqual(other,output);
});

test("Gemini retries temporary unavailability once within the same deadline", async () => {
  const signals = [];
  const options = {
    env: { AI_PROVIDER: "gemini", GEMINI_API_KEY: "test-key" },
    fetchImpl: async (_, {signal}) => {
      signals.push(signal);
      return signals.length === 1
        ? new Response(null, {status:503, headers:{"Retry-After":"0"}})
        : Response.json({status:"completed",steps:[]});
    }
  };
  await invokeSelectedProvider("interpret", conversationPayload, options);
  assert.equal(signals.length, 2);
  assert.equal(signals[0], signals[1]);
  for (const status of [401,429,503]) {
    let calls = 0;
    await assert.rejects(invokeSelectedProvider("interpret", conversationPayload, {
      ...options, fetchImpl: async () => {
        calls++;
        return new Response(null, {status,headers:{"Retry-After":"60"}});
      }
    }), /Gemini request failed/);
    assert.equal(calls,1);
  }
});

test("two transient failures share one budget and can recover", async () => {
  const signals=[];
  await invokeSelectedProvider("interpret",conversationPayload,{
    env:{AI_PROVIDER:"gemini",GEMINI_API_KEY:"test-key"},
    fetchImpl:async (_,options)=>{
      signals.push(options.signal);
      return signals.length<3 ? new Response(null,{status:503,headers:{"Retry-After":"0"}})
        : Response.json({status:"completed",steps:[]});
    }
  });
  assert.equal(signals.length,3);
  assert.equal(new Set(signals).size,1);
});
