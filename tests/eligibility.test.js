import test from "node:test";
import assert from "node:assert/strict";
import { BENEFITS } from "../src/data/benefits.js";
import { evaluateBenefit, evaluateBenefits, periodState } from "../src/eligibility.js";

const today = new Date("2026-12-06T12:00:00+09:00");
const profile = { citizenship: "KR", studentStatus: "enrolled", age: 23, incomeBracket: 4, gradeScore: 88, housing: "separateRent", ownsHome: false, participatingRegion: true };

test("demo profile makes K-pass eligible", () => {
  const benefit = BENEFITS.find(({ id }) => id === "k-pass");
  assert.equal(evaluateBenefit(benefit, profile, today).status, "eligible");
});

test("unknown inputs become needs_review instead of an AI guess", () => {
  const benefit = BENEFITS.find(({ id }) => id === "k-pass");
  assert.equal(evaluateBenefit(benefit, { age: 23, participatingRegion: "unknown" }, today).status, "needs_review");
});

test("failed hard condition becomes ineligible", () => {
  const benefit = BENEFITS.find(({ id }) => id === "k-pass");
  assert.equal(evaluateBenefit(benefit, { age: 18, participatingRegion: true }, today).status, "ineligible");
});

test("closed application period is ineligible even when rules pass", () => {
  const benefit = BENEFITS.find(({ id }) => id === "youth-rent-2026");
  const result = evaluateBenefit(benefit, profile, today);
  assert.equal(result.periodState, "closed");
  assert.equal(result.status, "ineligible");
});

test("result order is eligible, review, then ineligible", () => {
  const results = evaluateBenefits(BENEFITS, profile, today);
  const weights = results.map(({ status }) => ({ eligible: 0, needs_review: 1, ineligible: 2 })[status]);
  assert.deepEqual(weights, [...weights].sort());
});

test("always-open benefit has open period", () => {
  assert.equal(periodState({ type: "always" }, today), "open");
});
