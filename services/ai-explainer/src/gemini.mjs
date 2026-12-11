import { buildPrompt } from "./core.mjs";
import { buildConversationPrompt, buildSuggestionPrompt } from "./conversation.mjs";
import {
  AI_PROVIDER_TIMEOUT_MS,
  EXPLANATION_MAX_OUTPUT_TOKENS,
  INTERPRET_MAX_OUTPUT_TOKENS,
  SUGGESTION_MAX_OUTPUT_TOKENS,
} from "./limits.mjs";

export const GEMINI_INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions";
export const DEFAULT_GEMINI_MODEL_ID = "gemini-3.8-flash";

const INTERPRET_TOOL_NAME = "interpret_turn";

function schemaVariants(schema, rootSchema) {
  if (!schema || typeof schema !== "object") return [];
  if (typeof schema.$ref === "string" && schema.$ref.startsWith("#/")) {
    const target = schema.$ref.slice(2).split("/").map(part => part.replaceAll("~1", "/").replaceAll("~0", "~"))
      .reduce((value, part) => value?.[part], rootSchema);
    return schemaVariants(target, rootSchema);
  }
  const union = schema.anyOf || schema.oneOf;
  if (Array.isArray(union)) return union.flatMap(item => schemaVariants(item, rootSchema));
  if (Array.isArray(schema.allOf)) return schema.allOf.flatMap(item => schemaVariants(item, rootSchema));
  if (schema.type === "null") return [];
  return [schema];
}

function objectProperties(schema, rootSchema) {
  return schemaVariants(schema, rootSchema).find(item => item.type === "object" && item.properties)?.properties || {};
}

function simpleGeminiScalar(schema, rootSchema, fieldName) {
  const variants = schemaVariants(schema, rootSchema);
  const descriptions = variants.map(item => item.description).filter(Boolean);
  const allLiteralConstrained = variants.length > 0 && variants.every(item => Array.isArray(item.enum) || Object.hasOwn(item, "const"));
  let enumValues = allLiteralConstrained
    ? variants.flatMap(item => item.enum || [item.const]).map(value => String(value))
    : undefined;

  if (["ownsHome", "participatingRegion"].includes(fieldName)
      && variants.some(item => item.type === "boolean")
      && variants.some(item => item.const === "unknown")) {
    enumValues = ["true", "false", "unknown"];
  }

  const numeric = ["age", "incomeBracket", "gradeScore"].includes(fieldName);
  const bounds = variants.map(item => {
    if (Number.isFinite(item.minimum) || Number.isFinite(item.maximum)) {
      return `${item.minimum ?? ""}~${item.maximum ?? ""}`;
    }
    return null;
  }).filter(Boolean);
  const description = [
    ...descriptions,
    numeric ? `숫자는 JSON 문자열로 반환하세요${bounds.length ? ` (${[...new Set(bounds)].join(", ")})` : ""}. 서버가 정수로 변환하고 범위를 검증합니다.` : "",
    numeric && fieldName !== "age" ? "모름/건너뛰기는 문자열 unknown으로 반환할 수 있습니다." : "",
    ["ownsHome", "participatingRegion"].includes(fieldName) ? "문자열 true, false, unknown 중 하나로 반환하세요." : "",
    fieldName === "age" ? "알 수 없는 나이는 이 필드에서 생략하세요." : "",
  ].filter(Boolean).join(" ");

  return { type: "string", ...(enumValues ? { enum: [...new Set(enumValues)] } : {}), ...(description ? { description } : {}) };
}

export function buildGeminiIntentSchema(sourceSchema) {
  if (!sourceSchema?.properties?.action) throw new Error("invalid intent schema");
  const properties = {};
  const profileProperties = objectProperties(sourceSchema.properties.profile, sourceSchema);
  const filterProperties = objectProperties(sourceSchema.properties.filters, sourceSchema);

  for (const [name, schema] of Object.entries(sourceSchema.properties)) {
    if (name === "profile") {
      properties.profile = {
        type: "object",
        properties: Object.fromEntries(Object.entries(profileProperties).map(([field, value]) => [
          field, simpleGeminiScalar(value, sourceSchema, field),
        ])),
      };
    } else if (name === "quotes") {
      properties.quotes = {
        type: "object",
        properties: Object.fromEntries(Object.keys(profileProperties).map(field => [field, { type: "string" }])),
      };
    } else if (name === "filters") {
      properties.filters = {
        type: "object",
        properties: Object.fromEntries(Object.entries(filterProperties).map(([field, value]) => [
          field, simpleGeminiScalar(value, sourceSchema, field),
        ])),
      };
    } else {
      properties[name] = simpleGeminiScalar(schema, sourceSchema, name);
    }
  }

  return {
    type: "object",
    properties,
    required: sourceSchema.required || [],
  };
}

function normalizeGeminiIntent(intent) {
  if (!intent || typeof intent !== "object" || Array.isArray(intent)) return intent;
  const profile = intent.profile;
  if (!profile || typeof profile !== "object" || Array.isArray(profile)) return intent;
  const normalizedProfile = { ...profile };
  for (const field of ["age", "incomeBracket", "gradeScore"]) {
    if (typeof normalizedProfile[field] === "string" && /^\d+$/.test(normalizedProfile[field])) {
      normalizedProfile[field] = Number(normalizedProfile[field]);
    }
  }
  for (const field of ["ownsHome", "participatingRegion"]) {
    if (normalizedProfile[field] === "true") normalizedProfile[field] = true;
    if (normalizedProfile[field] === "false") normalizedProfile[field] = false;
  }
  return { ...intent, profile: normalizedProfile };
}

export function buildGeminiRequest(task, payload, modelId = DEFAULT_GEMINI_MODEL_ID) {
  if (task === "interpret") {
    const prompt = buildConversationPrompt(payload);
    return {
      model: modelId,
      store: false,
      system_instruction: prompt.systemInstruction,
      input: prompt.input,
      tools: [{
        type: "function",
        name: INTERPRET_TOOL_NAME,
        description: "허용된 대화 의도와 사용자가 명시한 조건만 제안합니다. 실행은 서버가 검증합니다.",
        parameters: buildGeminiIntentSchema(prompt.schema),
      }],
      generation_config: {
        max_output_tokens: INTERPRET_MAX_OUTPUT_TOKENS,
        temperature: 0,
        tool_choice: { allowed_tools: { mode: "any", tools: [INTERPRET_TOOL_NAME] } },
      },
    };
  }

  if (task === "suggest_answers") {
    const prompt = buildSuggestionPrompt(payload);
    return {
      model: modelId,
      store: false,
      system_instruction: prompt.systemInstruction,
      input: prompt.input,
      generation_config: { max_output_tokens: SUGGESTION_MAX_OUTPUT_TOKENS, temperature: 0.2 },
    };
  }

  if (task === "explain") {
    return {
      model: modelId,
      store: false,
      system_instruction: "당신은 한국의 대학생 지원제도 결과를 설명하는 도우미입니다. 제공된 근거 밖의 사실을 추정하지 마세요.",
      input: buildPrompt(payload),
      generation_config: { max_output_tokens: EXPLANATION_MAX_OUTPUT_TOKENS, temperature: 0.1, top_p: 0.8 },
    };
  }

  throw new Error("unsupported AI task");
}

export function normalizeGeminiResponse(response) {
  if (!response || !["completed", "requires_action"].includes(response.status) || !Array.isArray(response.steps)) {
    throw new Error("invalid Gemini interaction response");
  }

  const content = [];
  for (const step of response.steps) {
    if (step?.type === "function_call") {
      content.push({ toolUse: { name: step.name, input: normalizeGeminiIntent(step.arguments) } });
    }
    if (step?.type === "model_output" && Array.isArray(step.content)) {
      for (const item of step.content) {
        if (item?.type === "text" && typeof item.text === "string") content.push({ text: item.text });
      }
    }
  }

  return {
    stopReason: response.status === "requires_action" ? "tool_use" : "end_turn",
    output: { message: { content } },
  };
}

export async function invokeGemini(request, apiKey, { fetchImpl = globalThis.fetch, timeoutMs = AI_PROVIDER_TIMEOUT_MS } = {}) {
  if (typeof apiKey !== "string" || !apiKey.trim()) throw new Error("Gemini API key is not configured");
  if (typeof fetchImpl !== "function") throw new Error("fetch is unavailable");

  const response = await fetchImpl(GEMINI_INTERACTIONS_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json", "x-goog-api-key": apiKey },
    body: JSON.stringify(request),
    signal: AbortSignal.timeout(timeoutMs),
  });
  if (!response.ok) throw new Error("Gemini request failed");
  return response.json();
}
