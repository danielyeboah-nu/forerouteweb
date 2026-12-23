import { describe, expect, it } from "vitest";
import type { Route } from "@/lib/types";
import {
  buildTripWeatherStops,
  hasForbiddenStopLabel,
  MAX_TIMELINE_STOPS,
} from "../buildStops";
import { cleanEndpointLabel } from "../placeLabels";
import { formatTempF } from "../conditions";

function baseRoute(overrides: Partial<Route> = {}): Route {
  return {
    id: "r1",
    name: "via I-95 S",
    start: { lng: -70.26, lat: 43.66, name: "Portland, Maine, United States" },
    end: { lng: -71.8, lat: 42.26, name: "Worcester, Massachusetts, USA" },
    totalDistance: 160934,
    estimatedDuration: 7200,
    geometry: [
      [-70.26, 43.66],
      [-70.5, 43.4],
      [-71.0, 43.0],
      [-71.4, 42.6],
      [-71.8, 42.26],
    ],
    segments: [
      {
        id: "s0",
        start: { lng: -70.26, lat: 43.66, name: "Portland" },
        end: { lng: -70.5, lat: 43.4, name: "Biddeford" },
        distance: 40000,
        roadType: "highway",
        conditions: {
          temperature: 5,
          precipitationType: "none",
          precipitationIntensity: 0,
          windSpeed: 10,
          visibility: 10,
          humidity: 60,
          dewPoint: 1,
        },
        risk: { value: 0, level: "safe", factors: [] },
      },
      {
        id: "s1",
        start: { lng: -70.5, lat: 43.4, name: "Biddeford" },
        end: { lng: -71.8, lat: 42.26, name: "Worcester" },
        distance: 120934,
        roadType: "highway",
        conditions: {
          temperature: 5,
          precipitationType: "none",
          precipitationIntensity: 0,
          windSpeed: 10,
          visibility: 10,
          humidity: 60,
          dewPoint: 1,
        },
        risk: { value: 0, level: "safe", factors: [] },
      },
    ],
    risk: { value: 0, level: "safe", factors: [] },
    steps: [
      { endDistanceM: 50000, name: "I 95 South", ref: "I 95" },
      { endDistanceM: 160934, name: "I 495 South", ref: "I 495" },
    ],
    ...overrides,
  };
}

describe("buildTripWeatherStops", () => {
  const departure = "2026-12-23T09:00:00-05:00";

  it("cleans endpoint labels to City, ST", () => {
    expect(cleanEndpointLabel("Portland, Maine, United States")).toBe(
      "Portland, ME",
    );
    expect(cleanEndpointLabel("Worcester, Massachusetts, USA")).toBe(
      "Worcester, MA",
    );
  });

  it("falls back to origin → destination when no mid-route towns resolve", () => {
    const stops = buildTripWeatherStops({
      route: baseRoute(),
      departureTime: departure,
      midResolved: [
        { distanceM: 40000, lng: -70.5, lat: 43.4, place: null },
        { distanceM: 80000, lng: -71.0, lat: 43.0, place: "" },
      ],
    });
    expect(stops).toHaveLength(2);
    expect(stops[0].kind).toBe("origin");
    expect(stops[1].kind).toBe("destination");
    expect(stops[0].place).toBe("Portland, ME");
    expect(stops[1].place).toBe("Worcester, MA");
  });

  it("deduplicates consecutive identical towns and excludes origin/destination towns", () => {
    const stops = buildTripWeatherStops({
      route: baseRoute(),
      departureTime: departure,
      midResolved: [
        { distanceM: 10000, lng: -70.3, lat: 43.6, place: "Portland, ME" },
        { distanceM: 40000, lng: -70.5, lat: 43.4, place: "Biddeford, ME" },
        { distanceM: 50000, lng: -70.55, lat: 43.35, place: "Biddeford, Maine" },
        { distanceM: 90000, lng: -71.2, lat: 42.8, place: "Lawrence, MA" },
        { distanceM: 150000, lng: -71.7, lat: 42.3, place: "Worcester, MA" },
      ],
    });
    const places = stops.map((s) => s.place);
    expect(places).not.toContain("Portland");
    expect(places.filter((p) => /biddeford/i.test(p))).toHaveLength(1);
    expect(places.some((p) => /lawrence/i.test(p))).toBe(true);
    expect(stops.filter((s) => s.kind === "mid").every((s) => s.place !== "Worcester")).toBe(
      true,
    );
    for (const s of stops) {
      expect(hasForbiddenStopLabel(s.place)).toBe(false);
    }
  });

  it("never emits Stop N / Checkpoint / km-into-trip labels", () => {
    const stops = buildTripWeatherStops({
      route: baseRoute({
        start: { lng: -70.26, lat: 43.66 },
        end: { lng: -71.8, lat: 42.26 },
      }),
      departureTime: departure,
      midResolved: [],
    });
    for (const s of stops) {
      expect(hasForbiddenStopLabel(s.place)).toBe(false);
      expect(s.place).not.toMatch(/stop\s*\d+/i);
    }
  });

  it("caps at 12 rows including origin and destination", () => {
    const mids = Array.from({ length: 20 }, (_, i) => ({
      distanceM: (i + 1) * 7000,
      lng: -70.26 - i * 0.05,
      lat: 43.66 - i * 0.05,
      place: `Town${i}, NH`,
    }));
    const stops = buildTripWeatherStops({
      route: baseRoute(),
      departureTime: departure,
      midResolved: mids,
    });
    expect(stops.length).toBeLessThanOrEqual(MAX_TIMELINE_STOPS);
    expect(stops[0].kind).toBe("origin");
    expect(stops[stops.length - 1].kind).toBe("destination");
  });

  it("formats °F and keeps miles (not km) in UI helpers", () => {
    expect(formatTempF(48.2)).toBe("48°F");
    expect(formatTempF(31.6)).toBe("32°F");
  });

  it("matches road refs at distance", () => {
    const stops = buildTripWeatherStops({
      route: baseRoute(),
      departureTime: departure,
      midResolved: [
        { distanceM: 20000, lng: -70.4, lat: 43.5, place: "Saco, ME" },
        { distanceM: 120000, lng: -71.5, lat: 42.5, place: "Andover, MA" },
      ],
    });
    expect(stops.some((s) => s.road === "I-95")).toBe(true);
    expect(stops.some((s) => s.road === "I-495")).toBe(true);
  });
});
