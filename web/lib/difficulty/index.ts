/**
 * Runtime scoring / star-mapping entry (skeleton).
 * Real feature assembly + model call land in FR-10 / FR-11.
 * Until then, POST /api/difficulty serves deterministic fixtures only.
 */

export type DifficultyReason = "ok" | "out_of_coverage" | "model_unavailable";

export type DifficultyStars = 1 | 1.5 | 2 | 2.5 | 3 | 3.5 | 4 | 4.5 | 5;

export interface DifficultyResult {
  stars: DifficultyStars | null;
  reason: DifficultyReason;
  mapping_version: string;
}

export const MAPPING_VERSION = "stars-v1-provisional";

/** Placeholder — live scoring is not wired in this merge. */
export function scoreDifficultyNotImplemented(): never {
  throw new Error(
    "web/lib/difficulty scoring is a skeleton; use the mock POST /api/difficulty fixtures"
  );
}
