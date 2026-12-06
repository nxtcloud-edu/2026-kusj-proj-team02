import rawBenefits from "./catalog.json";
import type { Benefit } from "../types";

export const BENEFITS = Object.freeze(rawBenefits as Benefit[]);
