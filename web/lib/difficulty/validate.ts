/**
 * Lightweight runtime check that mock responses match the contract shape.
 * Full AJV validation runs in contracts/difficulty CI; this keeps the API honest in-process.
 */

import type { DifficultyResult, DifficultyStars } from "./index";

const STAR_SET = new Set([1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5]);

export function assertValidDifficultyResponse(value: DifficultyResult): DifficultyResult {
  if (typeof value.mapping_version !== "string" || value.mapping_version.length === 0) {
    throw new Error("invalid difficulty response: mapping_version");
  }
  if (value.reason === "ok") {
    if (value.stars === null || !STAR_SET.has(value.stars)) {
      throw new Error("invalid difficulty response: stars must be a 0.5 step when reason=ok");
    }
  } else if (value.reason === "out_of_coverage" || value.reason === "model_unavailable") {
    if (value.stars !== null) {
      throw new Error("invalid difficulty response: stars must be null when reason is non-ok");
    }
  } else {
    throw new Error("invalid difficulty response: reason");
  }
  // Reject accidental per-segment star fields if someone spreads extras.
  if ("segments" in (value as object)) {
    throw new Error("invalid difficulty response: per-segment stars are not allowed");
  }
  return value;
}

export function isDifficultyStars(n: number): n is DifficultyStars {
  return STAR_SET.has(n);
}
