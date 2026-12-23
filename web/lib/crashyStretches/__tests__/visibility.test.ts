import { describe, expect, it } from "vitest";
import type { CrashHistoryStretch } from "@/lib/difficulty";
import { crashyVisibility } from "../visibility";
import { labelCrashyStretch } from "../labels";

const stretch = (partial: Partial<CrashHistoryStretch> = {}): CrashHistoryStretch => ({
  start_distance_m: 1609,
  end_distance_m: 3218,
  start_distance_mi: 1,
  end_distance_mi: 2,
  length_mi: 1,
  states: ["MA"],
  recorded_crashes: 4,
  peak_crashes_per_km: 1,
  severity: 0.4,
  geometry: [
    [-71.1, 42.3],
    [-71.09, 42.29],
  ],
  ...partial,
});

describe("crashyVisibility", () => {
  it("shows list when covered with stretches", () => {
    const v = crashyVisibility({
      status: "ok",
      index_version: "ne-crash-v1",
      coverage: "full",
      uncovered_states: [],
      outside_new_england: false,
      stretches_found: 1,
      stretches: [stretch()],
    });
    expect(v.mode).toBe("list");
    if (v.mode === "list") {
      expect(v.showNhNote).toBe(false);
      expect(v.showOutsideNeNote).toBe(false);
    }
  });

  it("hides when covered with zero stretches and no uncovered states", () => {
    expect(
      crashyVisibility({
        status: "ok",
        index_version: "ne-crash-v1",
        coverage: "full",
        uncovered_states: [],
        outside_new_england: false,
        stretches_found: 0,
        stretches: [],
      }).mode,
    ).toBe("hidden");
  });

  it("shows NH note only when NH uncovered and zero stretches", () => {
    const v = crashyVisibility({
      status: "ok",
      index_version: "ne-crash-v1",
      coverage: "partial",
      uncovered_states: ["NH"],
      outside_new_england: false,
      stretches_found: 0,
      stretches: [],
    });
    expect(v.mode).toBe("nhNoteOnly");
  });

  it("shows list + NH note when stretches exist and NH uncovered", () => {
    const v = crashyVisibility({
      status: "ok",
      index_version: "ne-crash-v1",
      coverage: "partial",
      uncovered_states: ["NH"],
      outside_new_england: false,
      stretches_found: 1,
      stretches: [stretch({ states: ["MA"] })],
    });
    expect(v.mode).toBe("list");
    if (v.mode === "list") expect(v.showNhNote).toBe(true);
  });

  it("hides wholly outside New England with no stretches", () => {
    expect(
      crashyVisibility({
        status: "ok",
        index_version: "ne-crash-v1",
        coverage: "partial",
        uncovered_states: [],
        outside_new_england: true,
        stretches_found: 0,
        stretches: [],
      }).mode,
    ).toBe("hidden");
  });

  it("shows outside-NE note when stretches are shown and outside_new_england", () => {
    const v = crashyVisibility({
      status: "ok",
      index_version: "ne-crash-v1",
      coverage: "partial",
      uncovered_states: [],
      outside_new_england: true,
      stretches_found: 1,
      stretches: [stretch()],
    });
    expect(v.mode).toBe("list");
    if (v.mode === "list") expect(v.showOutsideNeNote).toBe(true);
  });

  it("hides when unavailable, absent, or loading", () => {
    expect(crashyVisibility({ status: "unavailable" }).mode).toBe("hidden");
    expect(crashyVisibility(undefined).mode).toBe("hidden");
    expect(crashyVisibility(null).mode).toBe("hidden");
    expect(
      crashyVisibility(
        {
          status: "ok",
          index_version: "ne-crash-v1",
          coverage: "full",
          uncovered_states: [],
          outside_new_england: false,
          stretches_found: 1,
          stretches: [stretch()],
        },
        { loading: true },
      ).mode,
    ).toBe("hidden");
  });
});

describe("labelCrashyStretch", () => {
  it("matches road + town as near/through", () => {
    const near = labelCrashyStretch(stretch({ length_mi: 0.6 }), {
      steps: [{ endDistanceM: 5000, name: "I 93", ref: "I 93" }],
      towns: [{ distanceM: 2000, town: "Somerville" }],
    });
    expect(near).toBe("I-93 near Somerville");

    const through = labelCrashyStretch(stretch({ length_mi: 2 }), {
      steps: [{ endDistanceM: 5000, name: "I 93", ref: "I 93" }],
      towns: [{ distanceM: 2000, town: "Somerville" }],
    });
    expect(through).toBe("I-93 through Somerville");
  });

  it("uses town-only, road-only, and distance fallbacks", () => {
    expect(
      labelCrashyStretch(stretch(), {
        towns: [{ distanceM: 2000, town: "Cambridge" }],
      }),
    ).toBe("Near Cambridge");

    expect(
      labelCrashyStretch(stretch(), {
        steps: [{ endDistanceM: 5000, name: "I 93", ref: "I 93" }],
      }),
    ).toBe("I-93");

    expect(labelCrashyStretch(stretch({ start_distance_mi: 3.2 }), {})).toBe(
      "3.2 mi into the trip",
    );
  });

  it("never returns Segment N", () => {
    const label = labelCrashyStretch(stretch(), {});
    expect(label).not.toMatch(/segment\s*\d+/i);
  });
});
