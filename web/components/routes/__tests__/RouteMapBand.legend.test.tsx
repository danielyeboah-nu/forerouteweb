import { afterEach, describe, expect, it } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import {
  CrashStretchMapLegend,
  crashLegendVisible,
} from "../CrashStretchMapLegend";
import type { CrashHistoryStretch } from "@/lib/difficulty";
import { crashHighlightColors } from "@/lib/routes/crashMapColors";
import { COLOR, STRINGS } from "@/lib/ui/tokens";

afterEach(() => cleanup());

const stretch: CrashHistoryStretch = {
  start_distance_m: 0,
  end_distance_m: 1609,
  start_distance_mi: 0,
  end_distance_mi: 1,
  length_mi: 1,
  states: ["MA"],
  recorded_crashes: 3,
  peak_crashes_per_km: 1,
  severity: 0.4,
  geometry: [
    [-71.12, 42.4],
    [-71.1, 42.39],
  ],
};

describe("CrashStretchMapLegend + casing (CS-3)", () => {
  it("shows the Crashy stretch legend when stretch geometry is present", () => {
    expect(crashLegendVisible([])).toBe(false);
    expect(crashLegendVisible([{ ...stretch, geometry: [] }])).toBe(false);
    expect(crashLegendVisible([stretch])).toBe(true);

    render(<CrashStretchMapLegend stretches={[stretch]} />);
    const legend = screen.getByTestId("crashy-stretch-legend");
    expect(legend.textContent).toContain(STRINGS["crashyStretches.legend"]);
    expect(STRINGS["crashyStretches.legend"]).toBe("Crashy stretch");
  });

  it("hides the legend when there are no stretch highlights", () => {
    const { container } = render(<CrashStretchMapLegend stretches={[]} />);
    expect(container.querySelector("[data-testid='crashy-stretch-legend']")).toBeNull();
  });

  it("pairs amber core with navy brand.pin.stroke casing", () => {
    expect(crashHighlightColors("light")).toEqual({
      core: COLOR.light["brand.pin"],
      casing: COLOR.light["brand.pin.stroke"],
    });
    expect(crashHighlightColors("dark")).toEqual({
      core: COLOR.dark["brand.pin"],
      casing: COLOR.dark["brand.pin.stroke"],
    });
    expect(crashHighlightColors("dark").casing).toBe("#08141d");
  });
});
