import { describe, expect, it, vi } from "vitest";
import {
  DifficultyContractError,
  mapDifficultyToDisplayState,
} from "../displayState";
import type { DifficultyResponse } from "../contract";
import { STAR_LEVELS } from "@/lib/ui/tokens";

function ok(stars: (typeof STAR_LEVELS)[number]): DifficultyResponse {
  return {
    stars,
    reason: "ok",
    probability: 0.2,
    coverage_fraction: 1,
    thresholds_version: "t",
    model_version: "m",
  };
}

describe("mapDifficultyToDisplayState", () => {
  it("maps all 9 half-star levels as rated without rounding", () => {
    for (const stars of STAR_LEVELS) {
      const state = mapDifficultyToDisplayState({
        status: "ok",
        response: ok(stars),
      });
      expect(state).toEqual({ kind: "rated", stars });
    }
  });

  it("follows higher_stars_safer: 5 is safest, 1 is riskiest", () => {
    const five = mapDifficultyToDisplayState({ status: "ok", response: ok(5) });
    const one = mapDifficultyToDisplayState({ status: "ok", response: ok(1) });
    expect(five).toEqual({ kind: "rated", stars: 5 });
    expect(one).toEqual({ kind: "rated", stars: 1 });
    expect(STAR_LEVELS[0]).toBe(1);
    expect(STAR_LEVELS[STAR_LEVELS.length - 1]).toBe(5);
  });

  it("maps out_of_coverage to notEnoughData(outsideCoverage)", () => {
    const state = mapDifficultyToDisplayState({
      status: "ok",
      response: {
        stars: null,
        reason: "out_of_coverage",
        probability: null,
        coverage_fraction: 0.12,
        thresholds_version: "t",
        model_version: "m",
      },
    });
    expect(state).toEqual({ kind: "notEnoughData", hint: "outsideCoverage" });
  });

  it("maps model_unavailable to notEnoughData(tryAgain)", () => {
    const state = mapDifficultyToDisplayState({
      status: "ok",
      response: {
        stars: null,
        reason: "model_unavailable",
        probability: null,
        coverage_fraction: 1,
        thresholds_version: "t",
        model_version: "m",
      },
    });
    expect(state).toEqual({ kind: "notEnoughData", hint: "tryAgain" });
  });

  it("never rounds invalid stars; falls back to tryAgain", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    for (const bad of [0, 0.5, 2.25, 3.7, 5.5, 6, NaN]) {
      const state = mapDifficultyToDisplayState({
        status: "ok",
        response: {
          stars: bad as never,
          reason: "ok",
          probability: 0.2,
          coverage_fraction: 1,
          thresholds_version: "t",
          model_version: "m",
        },
      });
      expect(state).toEqual({ kind: "notEnoughData", hint: "tryAgain" });
    }
    spy.mockRestore();
  });

  it("maps network and timeout failures to tryAgain", () => {
    expect(
      mapDifficultyToDisplayState({
        status: "failure",
        failure: { type: "network" },
      }),
    ).toEqual({ kind: "notEnoughData", hint: "tryAgain" });
    expect(
      mapDifficultyToDisplayState({
        status: "failure",
        failure: { type: "timeout" },
      }),
    ).toEqual({ kind: "notEnoughData", hint: "tryAgain" });
  });

  it("throws DifficultyContractError on 4xx", () => {
    expect(() =>
      mapDifficultyToDisplayState({
        status: "failure",
        failure: { type: "http", status: 400, body: { error: "invalid_request" } },
      }),
    ).toThrow(DifficultyContractError);
  });

  it("returns loading while in flight", () => {
    expect(mapDifficultyToDisplayState({ status: "loading" })).toEqual({
      kind: "loading",
    });
  });
});
