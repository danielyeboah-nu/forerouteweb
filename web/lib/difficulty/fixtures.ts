import type { DifficultyResult, DifficultyStars } from "./index";
import { MAPPING_VERSION } from "./index";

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
  "slow",
  "error",
] as const;

export type FixtureId = (typeof FIXTURE_IDS)[number];

const STAR_LEVELS: DifficultyStars[] = [1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5];

function ok(stars: DifficultyStars): DifficultyResult {
  return { stars, reason: "ok", mapping_version: MAPPING_VERSION };
}

const FIXTURES: Record<Exclude<FixtureId, "slow" | "error">, DifficultyResult> = {
  "stars-1": ok(1),
  "stars-1.5": ok(1.5),
  "stars-2": ok(2),
  "stars-2.5": ok(2.5),
  "stars-3": ok(3),
  "stars-3.5": ok(3.5),
  "stars-4": ok(4),
  "stars-4.5": ok(4.5),
  "stars-5": ok(5),
  "out-of-coverage": {
    stars: null,
    reason: "out_of_coverage",
    mapping_version: MAPPING_VERSION,
  },
  "model-unavailable": {
    stars: null,
    reason: "model_unavailable",
    mapping_version: MAPPING_VERSION,
  },
};

export function isFixtureId(value: string): value is FixtureId {
  return (FIXTURE_IDS as readonly string[]).includes(value);
}

export function resolveFixture(id: FixtureId): DifficultyResult {
  if (id === "slow") {
    // Same body as a mid rating; the route handler adds the delay.
    return ok(3);
  }
  if (id === "error") {
    throw new Error("fixture:error");
  }
  return FIXTURES[id];
}

/** Default when no fixture_id is sent — stable so local demos still work. */
export function defaultMockResult(): DifficultyResult {
  return ok(STAR_LEVELS[4]); // 3.0
}

export { STAR_LEVELS };
