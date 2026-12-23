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

export {
  Coverage as CrashHistoryCoverage,
  DifficultyErrorCode,
  Reason as DifficultyReasonEnum,
  Status as CrashHistoryStatus,
} from "./generated";

export type DifficultyStars = 1 | 1.5 | 2 | 2.5 | 3 | 3.5 | 4 | 4.5 | 5;

export type DifficultyReason = "ok" | "out_of_coverage" | "model_unavailable";

export type CrashHistoryStretch = {
  start_distance_m: number;
  end_distance_m: number;
  start_distance_mi: number;
  end_distance_mi: number;
  length_mi: number;
  states: string[];
  recorded_crashes: number;
  peak_crashes_per_km: number;
  severity: number;
  /** WGS84 [lng, lat] pairs; at least two points. */
  geometry: [number, number][];
  label?: string;
};

export type CrashHistoryOk = {
  status: "ok";
  index_version: string;
  coverage: "full" | "partial";
  uncovered_states: string[];
  outside_new_england: boolean;
  stretches_found: number;
  stretches: CrashHistoryStretch[];
};

export type CrashHistoryUnavailable = {
  status: "unavailable";
};

/** Discriminated crash-history payload (Ajv oneOf; stretches forbidden when unavailable). */
export type CrashHistory = CrashHistoryOk | CrashHistoryUnavailable;

export type DifficultyResponse =
  | {
      stars: DifficultyStars;
      reason: "ok";
      probability: number;
      coverage_fraction: number;
      thresholds_version: string;
      model_version: string;
      /** Optional 1–2 factor labels; omitted when reason != ok. */
      factors?: string[];
      crash_history?: CrashHistory;
    }
  | {
      stars: null;
      reason: "out_of_coverage" | "model_unavailable";
      probability: number | null;
      coverage_fraction: number;
      thresholds_version: string;
      model_version: string;
      crash_history?: CrashHistory;
    };

/** Owner decision: rate only when >= 80% of route length is in coverage. */
export const COVERAGE_THRESHOLD = 0.8;
