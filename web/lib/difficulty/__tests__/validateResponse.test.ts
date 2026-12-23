import { describe, expect, it } from "vitest";
import { assertValidDifficultyResponse } from "../validateResponse";

const baseOk = {
  stars: 3.5,
  reason: "ok" as const,
  probability: 0.2,
  coverage_fraction: 1,
  thresholds_version: "stars-v1-provisional",
  model_version: "live-1",
};

const stretch = {
  start_distance_m: 0,
  end_distance_m: 1000,
  start_distance_mi: 0,
  end_distance_mi: 0.62,
  length_mi: 0.62,
  states: ["MA"],
  recorded_crashes: 2,
  peak_crashes_per_km: 1.5,
  severity: 0.4,
  geometry: [
    [-71.1, 42.3],
    [-71.09, 42.31],
  ] as [number, number][],
};

describe("assertValidDifficultyResponse", () => {
  it("accepts ok responses without factors or crash_history", () => {
    expect(assertValidDifficultyResponse(baseOk)).toEqual(baseOk);
  });

  it("accepts optional factors (1–2 non-empty strings)", () => {
    const withFactors = { ...baseOk, factors: ["wet pavement", "night"] };
    expect(assertValidDifficultyResponse(withFactors)).toEqual(withFactors);
  });

  it("rejects empty or oversized factors", () => {
    expect(() => assertValidDifficultyResponse({ ...baseOk, factors: [] })).toThrow(
      /invalid difficulty response/,
    );
    expect(() =>
      assertValidDifficultyResponse({ ...baseOk, factors: ["a", "b", "c"] }),
    ).toThrow(/invalid difficulty response/);
  });

  it("accepts crash_history ok with stretches", () => {
    const body = {
      ...baseOk,
      crash_history: {
        status: "ok",
        index_version: "ne-crash-v1",
        coverage: "full",
        uncovered_states: [],
        outside_new_england: false,
        stretches_found: 1,
        stretches: [stretch],
      },
    };
    expect(assertValidDifficultyResponse(body)).toEqual(body);
  });

  it("accepts crash_history ok with zero stretches", () => {
    const body = {
      ...baseOk,
      crash_history: {
        status: "ok",
        index_version: "ne-crash-v1",
        coverage: "partial",
        uncovered_states: ["NY"],
        outside_new_england: true,
        stretches_found: 0,
        stretches: [],
      },
    };
    expect(assertValidDifficultyResponse(body)).toEqual(body);
  });

  it("accepts crash_history unavailable without stretches", () => {
    const body = { ...baseOk, crash_history: { status: "unavailable" } };
    expect(assertValidDifficultyResponse(body)).toEqual(body);
  });

  it("rejects crash_history unavailable with stretches present", () => {
    expect(() =>
      assertValidDifficultyResponse({
        ...baseOk,
        crash_history: { status: "unavailable", stretches: [] },
      }),
    ).toThrow(/invalid difficulty response/);
  });

  it("allows crash_history on out_of_coverage and model_unavailable", () => {
    const ooc = {
      stars: null,
      reason: "out_of_coverage" as const,
      probability: null,
      coverage_fraction: 0.12,
      thresholds_version: "t",
      model_version: "m",
      crash_history: { status: "unavailable" as const },
    };
    expect(assertValidDifficultyResponse(ooc)).toEqual(ooc);

    const unavailable = {
      stars: null,
      reason: "model_unavailable" as const,
      probability: null,
      coverage_fraction: 1,
      thresholds_version: "t",
      model_version: "m",
      crash_history: {
        status: "ok" as const,
        index_version: "ne-crash-v1",
        coverage: "full" as const,
        uncovered_states: [] as string[],
        outside_new_england: false,
        stretches_found: 0,
        stretches: [],
      },
    };
    expect(assertValidDifficultyResponse(unavailable)).toEqual(unavailable);
  });

  it("rejects factors on non-ok reasons", () => {
    expect(() =>
      assertValidDifficultyResponse({
        stars: null,
        reason: "out_of_coverage",
        probability: null,
        coverage_fraction: 0.12,
        thresholds_version: "t",
        model_version: "m",
        factors: ["wet"],
      }),
    ).toThrow(/invalid difficulty response/);
  });
});
