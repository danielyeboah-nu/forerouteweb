import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { TripWeatherTimeline } from "../TripWeatherTimeline";
import type { Route } from "@/lib/types";
import { STRINGS } from "@/lib/ui/tokens";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

function shortRoute(): Route {
  return {
    id: "r1",
    name: "via I-93 S",
    start: { lng: -71.122, lat: 42.396, name: "Davis Square, MA" },
    end: { lng: -71.043, lat: 42.352, name: "Seaport, MA" },
    totalDistance: 11748,
    estimatedDuration: 24 * 60,
    geometry: [
      [-71.122, 42.396],
      [-71.09, 42.38],
      [-71.043, 42.352],
    ],
    segments: [
      {
        id: "s0",
        start: { lng: -71.122, lat: 42.396, name: "Davis Square" },
        end: { lng: -71.043, lat: 42.352, name: "Seaport" },
        distance: 11748,
        roadType: "highway",
        conditions: {
          temperature: 8,
          precipitationType: "none",
          precipitationIntensity: 0,
          windSpeed: 10,
          visibility: 10,
          humidity: 50,
          dewPoint: 2,
        },
        risk: { value: 0, level: "safe", factors: [] },
      },
    ],
    risk: { value: 0, level: "safe", factors: [] },
  };
}

describe("TripWeatherTimeline whole-route weather failure (TW-4)", () => {
  it("keeps stops, times, and towns when every forecast fails", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 503,
      }),
    );

    render(
      <TripWeatherTimeline
        route={shortRoute()}
        departureTime="2026-12-23T17:40:00-05:00"
      />,
    );

    await waitFor(() => {
      expect(
        screen.getByText(STRINGS["tripWeather.unavailable.route"]),
      ).toBeTruthy();
    });

    expect(screen.getByText("Davis Square, MA")).toBeTruthy();
    expect(screen.getByText("Seaport, MA")).toBeTruthy();
    // Clock times still present (tabular arrival labels).
    const times = document.querySelectorAll(".fr-trip-weather__time");
    expect(times.length).toBeGreaterThanOrEqual(2);
    for (const el of times) {
      expect(el.textContent?.trim().length).toBeGreaterThan(0);
    }
    // Timeline list remains; weather was not swapped for a lone error panel.
    expect(document.querySelector(".fr-trip-weather__list")).toBeTruthy();
  });
});
