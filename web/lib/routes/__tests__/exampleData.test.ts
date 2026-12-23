import { describe, expect, it } from "vitest";
import {
  exampleBostonDrive,
  exampleOutsideCoverage,
} from "../exampleData";
import { easiestDriveIds } from "../easiestDrive";

describe("New England example data", () => {
  it("keeps Davis→Seaport routes time-ordered with highest stars as easiest", () => {
    const pack = exampleBostonDrive();
    const durations = pack.response.routes.map((r) => r.estimatedDuration);
    expect(durations).toEqual([...durations].sort((a, b) => a - b));

    const ratings = new Map(Object.entries(pack.ratings));
    const easiest = easiestDriveIds(ratings);
    expect(easiest.has("ex-storrow")).toBe(true);
    expect(pack.ratings["ex-storrow"]).toMatchObject({
      kind: "rated",
      stars: 4,
    });
  });

  it("marks NY-22 as outside coverage for the Berkshires example", () => {
    const pack = exampleOutsideCoverage();
    expect(pack.ratings["ex-ny22"]).toEqual({
      kind: "notEnoughData",
      hint: "outsideCoverage",
    });
    expect(pack.ratings["ex-us7"]).toMatchObject({ kind: "rated", stars: 4.5 });
  });
});
