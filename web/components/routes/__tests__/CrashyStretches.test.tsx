import { afterEach, describe, expect, it } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import { CrashyStretches } from "../CrashyStretches";
import type { CrashHistory } from "@/lib/difficulty";
import type { Route } from "@/lib/types";

afterEach(() => cleanup());

function bostonRoute(): Route {
  return {
    id: "ex-i93",
    name: "via I-93 S",
    start: { lng: -71.122, lat: 42.396, name: "Davis Square" },
    end: { lng: -71.043, lat: 42.352, name: "Seaport" },
    totalDistance: 11748,
    estimatedDuration: 1440,
    geometry: [
      [-71.122, 42.396],
      [-71.09, 42.38],
      [-71.06, 42.36],
      [-71.043, 42.352],
    ],
    steps: [
      { endDistanceM: 966, name: "Highland Avenue" },
      { endDistanceM: 3058, name: "Interstate 93 South", ref: "I 93" },
      { endDistanceM: 11748, name: "Interstate 93 South", ref: "I 93" },
    ],
    segments: [],
    risk: { value: 0, level: "safe", factors: [] },
  };
}

const historyWithStretches: CrashHistory = {
  status: "ok",
  index_version: "ne-crash-v1",
  coverage: "full",
  uncovered_states: [],
  outside_new_england: false,
  stretches_found: 1,
  stretches: [
    {
      start_distance_m: 2000,
      end_distance_m: 3600,
      start_distance_mi: 1.2,
      end_distance_mi: 2.2,
      length_mi: 1.0,
      states: ["MA"],
      recorded_crashes: 9,
      peak_crashes_per_km: 2.1,
      severity: 0.55,
      geometry: [
        [-71.09, 42.38],
        [-71.07, 42.37],
      ],
    },
  ],
};

describe("CrashyStretches town labels", () => {
  it("renders road near/through town when timeline towns are provided", () => {
    render(
      <CrashyStretches
        crashHistory={historyWithStretches}
        route={bostonRoute()}
        timelineTowns={[{ distanceM: 2800, town: "Somerville" }]}
      />,
    );
    // length_mi 1.0 < 1.5 → near (title is town-labeled, not a bare distance fallback)
    const title = screen.getByText("I-93 near Somerville");
    expect(title).toBeTruthy();
    expect(title.className).toContain("fr-crashy__item-title");
    expect(title.textContent).not.toMatch(/^\d+(\.\d+)? mi into the trip$/);
  });

  it("renders through when stretch is long enough", () => {
    const long: CrashHistory = {
      ...historyWithStretches,
      stretches: [
        {
          ...historyWithStretches.stretches[0],
          length_mi: 2.0,
        },
      ],
    };
    render(
      <CrashyStretches
        crashHistory={long}
        route={bostonRoute()}
        timelineTowns={[{ distanceM: 2800, town: "Somerville" }]}
      />,
    );
    expect(screen.getByText("I-93 through Somerville")).toBeTruthy();
  });
});
