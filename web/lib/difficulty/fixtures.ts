import type { DifficultyResponse, DifficultyStars } from "./contract";
import { COVERAGE_THRESHOLD } from "./contract";
import { MODEL_VERSION, THRESHOLDS_VERSION } from "./index";

/** Documented mock fixture ids for QA / iOS. */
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

type ResponseFixtureId = Exclude<FixtureId, "slow" | "error">;

function ok(stars: DifficultyStars, probability: number, coverage = 1.0): DifficultyResponse {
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
): DifficultyResponse {
  return {
    stars: null,
    reason,
    probability,
    coverage_fraction: coverage,
    thresholds_version: THRESHOLDS_VERSION,
    model_version: MODEL_VERSION,
  };
}

/** higher_stars_safer: 5★ safest (low risk) → 1★ riskiest (high risk). */
const RESPONSE_FIXTURES: Record<ResponseFixtureId, DifficultyResponse> = {
  "stars-1": ok(1, 0.65),
  "stars-1.5": ok(1.5, 0.5),
  "stars-2": ok(2, 0.4),
  "stars-2.5": ok(2.5, 0.31),
  "stars-3": ok(3, 0.25),
  "stars-3.5": ok(3.5, 0.2),
  "stars-4": ok(4, 0.15),
  "stars-4.5": ok(4.5, 0.1),
  "stars-5": ok(5, 0.05),
  "out-of-coverage": unavailable("out_of_coverage", 0.12),
  "model-unavailable": unavailable("model_unavailable", 1.0),
  "coverage-0.80": ok(3, 0.25, COVERAGE_THRESHOLD),
  "coverage-0.79": unavailable("out_of_coverage", 0.79),
};

export function isFixtureId(value: string): value is FixtureId {
  return (FIXTURE_IDS as readonly string[]).includes(value);
}

export function resolveFixture(id: ResponseFixtureId): DifficultyResponse {
  return RESPONSE_FIXTURES[id];
}

/** Default when no fixture_id is sent — stable so local demos still work. */
export function defaultMockResult(): DifficultyResponse {
  return ok(3, 0.25);
}

export function isResponseFixtureId(value: string): value is ResponseFixtureId {
  return value !== "slow" && value !== "error" && isFixtureId(value);
}
