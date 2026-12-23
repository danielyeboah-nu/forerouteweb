import { describe, expect, it } from "vitest";
import {
  DIFFICULTY_FACTOR_CODES,
  formatDifficultyFactors,
  maxFactorLabelLength,
} from "../factors";
import { STRINGS } from "@/lib/ui/tokens";

describe("formatDifficultyFactors", () => {
  it("formats one factor", () => {
    expect(formatDifficultyFactors(["rain"])).toBe("Wet roads and rain");
  });

  it("formats two factors with lowercase second", () => {
    expect(formatDifficultyFactors(["rain", "rush_hour"])).toBe(
      "Wet roads and rain, rush-hour traffic",
    );
  });

  it("drops unknown codes and keeps known ones", () => {
    expect(formatDifficultyFactors(["nope", "clear_dry"])).toBe("Clear dry roads");
    expect(formatDifficultyFactors(["nope", "also_nope"])).toBeNull();
  });

  it("hides when factors are absent or empty", () => {
    expect(formatDifficultyFactors(undefined)).toBeNull();
    expect(formatDifficultyFactors(null)).toBeNull();
    expect(formatDifficultyFactors([])).toBeNull();
  });

  it("capitalizes the first factor and lowercases the second", () => {
    expect(formatDifficultyFactors(["night_driving", "divided_highway"])).toBe(
      "Driving after dark, mostly highway driving",
    );
  });

  it("keeps every approved factor label ≤ 32 characters", () => {
    expect(maxFactorLabelLength()).toBeLessThanOrEqual(32);
    for (const code of DIFFICULTY_FACTOR_CODES) {
      const label = (STRINGS["difficulty.factor"] as Record<string, string>)[code];
      expect(label.length).toBeLessThanOrEqual(32);
    }
  });

  it("uses at most two factors", () => {
    expect(
      formatDifficultyFactors(["rain", "rush_hour", "night_driving"]),
    ).toBe("Wet roads and rain, rush-hour traffic");
  });

  it("ignores inherited prototype keys like __proto__ and constructor", () => {
    expect(
      formatDifficultyFactors(["__proto__", "constructor", "rain"]),
    ).toBe("Wet roads and rain");
  });
});
