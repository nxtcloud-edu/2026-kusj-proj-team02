import rawBenefits from "./benefits.json";
import type { Benefit } from "../types";

export const BENEFITS = Object.freeze(rawBenefits as Benefit[]);
