/**
 * Lightweight runtime check that mock responses match the contract shape.
 * Full AJV validation runs in contracts/difficulty CI.
 */

import type { DifficultyResult, DifficultyStars } from "./index";
import { COVERAGE_THRESHOLD } from "./index";

const STAR_SET = new Set([1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5]);

export function assertValidDifficultyResponse(value: DifficultyResult): DifficultyResult {
  if (typeof value.thresholds_version !== "string" || value.thresholds_version.length === 0) {
    throw new Error("invalid difficulty response: thresholds_version");
  }
  if (typeof value.model_version !== "string" || value.model_version.length === 0) {
    throw new Error("invalid difficulty response: model_version");
  }
  if (
    typeof value.coverage_fraction !== "number" ||
    value.coverage_fraction < 0 ||
    value.coverage_fraction > 1
  ) {
    throw new Error("invalid difficulty response: coverage_fraction");
  }

  if (value.reason === "ok") {
    if (value.stars === null || !STAR_SET.has(value.stars)) {
      throw new Error("invalid difficulty response: stars must be a 0.5 step when reason=ok");
    }
    if (value.coverage_fraction < COVERAGE_THRESHOLD) {
      throw new Error(
        `invalid difficulty response: coverage_fraction must be >= ${COVERAGE_THRESHOLD} when reason=ok`
      );
    }
    if (typeof value.probability !== "number" || value.probability < 0 || value.probability > 1) {
      throw new Error("invalid difficulty response: probability");
    }
  } else if (value.reason === "out_of_coverage") {
    if (value.stars !== null) {
      throw new Error("invalid difficulty response: stars must be null when reason is non-ok");
    }
    if (value.coverage_fraction >= COVERAGE_THRESHOLD) {
      throw new Error(
        `invalid difficulty response: coverage_fraction must be < ${COVERAGE_THRESHOLD} when reason=out_of_coverage`
      );
    }
  } else if (value.reason === "model_unavailable") {
    if (value.stars !== null) {
      throw new Error("invalid difficulty response: stars must be null when reason is non-ok");
    }
  } else {
    throw new Error("invalid difficulty response: reason");
  }

  if ("segments" in (value as object)) {
    throw new Error("invalid difficulty response: per-segment stars are not allowed");
  }
  return value;
}

export function isDifficultyStars(n: number): n is DifficultyStars {
  return STAR_SET.has(n);
}
