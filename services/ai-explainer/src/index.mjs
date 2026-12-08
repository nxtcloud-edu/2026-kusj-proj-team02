import { buildPrompt, extractText, renderExplanation, validatePayload } from "./core.mjs";
import { buildConversationRequest, extractIntent } from "./conversation.mjs";

export async function handler(event) {
  try {
    const payload = typeof event === "string" ? JSON.parse(event) : event;
    const { BedrockRuntimeClient, ConverseCommand } = await import("@aws-sdk/client-bedrock-runtime");
    const client = new BedrockRuntimeClient({ region: process.env.AWS_REGION || "ap-northeast-2", maxAttempts: 1 });
    if (payload?.task === "interpret") {
      const response = await client.send(new ConverseCommand({
        modelId: process.env.BEDROCK_MODEL_ID, ...buildConversationRequest(payload),
      }), { abortSignal: AbortSignal.timeout(15000) });
      return extractIntent(response);
    }
    validatePayload(payload);
    const response = await client.send(new ConverseCommand({
      modelId: process.env.BEDROCK_MODEL_ID,
      system: [{ text: "당신은 한국의 대학생 지원제도 결과를 설명하는 도우미입니다. 제공된 근거 밖의 사실을 추정하지 마세요." }],
      messages: [{ role: "user", content: [{ text: buildPrompt(payload) }] }],
      inferenceConfig: { maxTokens: 500, temperature: 0.1, topP: 0.8 }
    }), { abortSignal: AbortSignal.timeout(15000) });
    return { explanation: renderExplanation(payload, extractText(response)), model: process.env.BEDROCK_MODEL_ID };
  } catch (error) {
    console.error(JSON.stringify({ name: error.name }));
    throw new Error("AI provider unavailable");
  }
}
