import { describe, expect, it } from "vitest";
import { easiestDriveIds } from "../easiestDrive";
import type { DifficultyDisplayState } from "@/lib/difficulty";

describe("easiestDriveIds", () => {
  it("marks every tied highest-rated route under higher_stars_safer when max > min", () => {
    const ratings = new Map<string, DifficultyDisplayState>([
      ["a", { kind: "rated", stars: 4 }],
      ["b", { kind: "rated", stars: 2.5 }],
      ["c", { kind: "rated", stars: 4 }],
      ["d", { kind: "notEnoughData", hint: "outsideCoverage" }],
    ]);
    expect([...easiestDriveIds(ratings)].sort()).toEqual(["a", "c"]);
  });

  it("marks partial top ties (e.g. [4.5, 4.5, 3.0])", () => {
    const ratings = new Map<string, DifficultyDisplayState>([
      ["a", { kind: "rated", stars: 4.5 }],
      ["b", { kind: "rated", stars: 4.5 }],
      ["c", { kind: "rated", stars: 3 }],
    ]);
    expect([...easiestDriveIds(ratings)].sort()).toEqual(["a", "b"]);
  });

  it("suppresses all-equal ties (e.g. [1, 1, 1] or [4, 4])", () => {
    expect(
      easiestDriveIds(
        new Map([
          ["a", { kind: "rated", stars: 1 }],
          ["b", { kind: "rated", stars: 1 }],
          ["c", { kind: "rated", stars: 1 }],
        ]),
      ).size,
    ).toBe(0);

    expect(
      easiestDriveIds(
        new Map([
          ["a", { kind: "rated", stars: 4 }],
          ["b", { kind: "rated", stars: 4 }],
        ]),
      ).size,
    ).toBe(0);
  });

  it("requires at least two rated routes", () => {
    const ratings = new Map<string, DifficultyDisplayState>([
      ["a", { kind: "rated", stars: 5 }],
      ["b", { kind: "loading" }],
    ]);
    expect(easiestDriveIds(ratings).size).toBe(0);
  });

  it("ignores loading and notEnoughData when picking the max", () => {
    const ratings = new Map<string, DifficultyDisplayState>([
      ["a", { kind: "rated", stars: 3 }],
      ["b", { kind: "rated", stars: 3.5 }],
      ["c", { kind: "loading" }],
    ]);
    expect([...easiestDriveIds(ratings)]).toEqual(["b"]);
  });
});
