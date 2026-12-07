/**
 * Runtime scoring / star-mapping entry (skeleton).
 * Real feature assembly + model call land in FR-10 / FR-11.
 * Until then, POST /api/difficulty serves deterministic fixtures only.
 */

export type DifficultyReason = "ok" | "out_of_coverage" | "model_unavailable";

export type DifficultyStars = 1 | 1.5 | 2 | 2.5 | 3 | 3.5 | 4 | 4.5 | 5;

/** Owner decision: rate only when >= 80% of route length is in coverage. */
export const COVERAGE_THRESHOLD = 0.8;

export interface DifficultyResult {
  stars: DifficultyStars | null;
  reason: DifficultyReason;
  /** Route-level model probability (debug). Null when the model did not run. */
  probability: number | null;
  /** Always present, including model_unavailable / out_of_coverage. */
  coverage_fraction: number;
  /** Star-threshold artifact version; also the mapping version. */
  thresholds_version: string;
  model_version: string;
}

export const THRESHOLDS_VERSION = "stars-v1-provisional";
export const MODEL_VERSION = "mock-1";

/** Placeholder — live scoring is not wired in this merge. */
export function scoreDifficultyNotImplemented(): never {
  throw new Error(
    "web/lib/difficulty scoring is a skeleton; use the mock POST /api/difficulty fixtures"
  );
}
