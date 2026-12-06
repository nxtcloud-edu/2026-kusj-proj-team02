import test from "node:test";
import assert from "node:assert/strict";
import { buildPrompt, extractText, validatePayload } from "../src/core.mjs";

const payload = { profile: { age: 23 }, results: [{ name: "K-패스", status: "eligible", reasons: [{ text: "만 19세 이상 조건 충족" }], sourceNote: "월 이용 조건 확인", officialUrl: "https://example.com" }] };

test("prompt preserves rule-engine status and evidence", () => {
  const prompt = buildPrompt(payload);
  assert.match(prompt, /상태: 지원 가능/);
  assert.match(prompt, /만 19세 이상 조건 충족/);
  assert.match(prompt, /상태를 바꾸거나/);
});

test("payload rejects empty results", () => {
  assert.throws(() => validatePayload({ results: [] }), /1-10/);
});

test("extracts first text response", () => {
  assert.equal(extractText({ output: { message: { content: [{ text: " 설명 " }] } } }), "설명");
});
