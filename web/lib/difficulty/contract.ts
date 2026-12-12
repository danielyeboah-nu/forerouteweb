/**
 * Web-facing difficulty contract types.
 * Generated shapes live in ./generated; this file adds the response union
 * quicktype collapses from oneOf, and re-exports request/error helpers.
 */

export type {
  ClientWeather,
  DifficultyError,
  DifficultyRequest,
  LngLat,
  PrecipitationType,
  Reason,
  RoadType,
  RouteSource,
  Segment,
} from "./generated";

export { DifficultyErrorCode, Reason as DifficultyReasonEnum } from "./generated";

export type DifficultyStars = 1 | 1.5 | 2 | 2.5 | 3 | 3.5 | 4 | 4.5 | 5;

export type DifficultyReason = "ok" | "out_of_coverage" | "model_unavailable";

export type DifficultyResponse =
  | {
      stars: DifficultyStars;
      reason: "ok";
      probability: number;
      coverage_fraction: number;
      thresholds_version: string;
      model_version: string;
    }
  | {
      stars: null;
      reason: "out_of_coverage" | "model_unavailable";
      probability: number | null;
      coverage_fraction: number;
      thresholds_version: string;
      model_version: string;
    };

/** Owner decision: rate only when >= 80% of route length is in coverage. */
export const COVERAGE_THRESHOLD = 0.8;
