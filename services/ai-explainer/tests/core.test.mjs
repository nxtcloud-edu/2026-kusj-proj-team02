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

test("prompt distinguishes an empty official search from a search outage", () => {
  assert.match(buildPrompt({ ...payload, searchStatus: "empty" }), /공식 원문 검색 상태: 일치 근거 없음/);
  assert.match(buildPrompt({ ...payload, searchStatus: "unavailable" }), /공식 원문 검색 상태: 검색 불가/);
});

test("extracts first text response", () => {
  assert.equal(extractText({ output: { message: { content: [{ text: " 설명 " }] } } }), "설명");
});

test("model cannot reopen a closed program or replace a blocking reason", async () => {
  const { renderExplanation } = await import("../src/core.mjs");
  const row = { ...payload.results[0], status: "ineligible", periodState: "closed",
    reasons: [{ tone: "pass", text: "나이 충족" }, { tone: "fail", text: "접수 기간 종료" }] };
  for (const text of ["[0]", "[1]", "지금 신청 가능", "{}", "[-1]"]) {
    assert.equal(renderExplanation({ results: [row] }, text),
      "K-패스 · 지원 어려움 · 접수 종료\n접수 기간 종료\n공식 안내 https://example.com");
  }
});
