import type { DifficultyResult, DifficultyStars } from "./index";
import { COVERAGE_THRESHOLD, MODEL_VERSION, THRESHOLDS_VERSION } from "./index";

/** Documented mock fixture ids for QA / iOS (RM-6). */
export const FIXTURE_IDS = [
  "stars-1",
  "stars-1.5",
  "stars-2",
  "stars-2.5",
  "stars-3",
  "stars-3.5",
  "stars-4",
  "stars-4.5",
  "stars-5",
  "out-of-coverage",
  "model-unavailable",
  "coverage-0.80",
  "coverage-0.79",
  "slow",
  "error",
] as const;

export type FixtureId = (typeof FIXTURE_IDS)[number];

function ok(stars: DifficultyStars, probability: number, coverage = 1.0): DifficultyResult {
  return {
    stars,
    reason: "ok",
    probability,
    coverage_fraction: coverage,
    thresholds_version: THRESHOLDS_VERSION,
    model_version: MODEL_VERSION,
  };
}

function unavailable(
  reason: "out_of_coverage" | "model_unavailable",
  coverage: number,
  probability: number | null = null
): DifficultyResult {
  return {
    stars: null,
    reason,
    probability,
    coverage_fraction: coverage,
    thresholds_version: THRESHOLDS_VERSION,
    model_version: MODEL_VERSION,
  };
}

const FIXTURES: Record<Exclude<FixtureId, "slow" | "error">, DifficultyResult> = {
  "stars-1": ok(1, 0.05),
  "stars-1.5": ok(1.5, 0.1),
  "stars-2": ok(2, 0.15),
  "stars-2.5": ok(2.5, 0.2),
  "stars-3": ok(3, 0.25),
  "stars-3.5": ok(3.5, 0.31),
  "stars-4": ok(4, 0.4),
  "stars-4.5": ok(4.5, 0.5),
  "stars-5": ok(5, 0.65),
  "out-of-coverage": unavailable("out_of_coverage", 0.12),
  "model-unavailable": unavailable("model_unavailable", 1.0),
  // Coverage boundary fixtures (owner decision: threshold = 0.8).
  "coverage-0.80": ok(3, 0.25, COVERAGE_THRESHOLD),
  "coverage-0.79": unavailable("out_of_coverage", 0.79),
};

export function isFixtureId(value: string): value is FixtureId {
  return (FIXTURE_IDS as readonly string[]).includes(value);
}

export function resolveFixture(id: FixtureId): DifficultyResult {
  if (id === "slow") {
    return ok(3, 0.25);
  }
  if (id === "error") {
    throw new Error("fixture:error");
  }
  return FIXTURES[id];
}

/** Default when no fixture_id is sent — stable so local demos still work. */
export function defaultMockResult(): DifficultyResult {
  return ok(3, 0.25);
}

export { FIXTURES };
