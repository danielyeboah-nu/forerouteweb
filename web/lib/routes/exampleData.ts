import type {
  CrashHistory,
  DifficultyDisplayState,
  DifficultyResponse,
} from "@/lib/difficulty";
import { mapDifficultyToDisplayState } from "@/lib/difficulty";
import type { Route, RoutesResponse, WeatherCondition } from "@/lib/types";

const CLEAR_WEATHER: WeatherCondition = {
  temperature: 8.9,
  precipitationType: "rain",
  precipitationIntensity: 0.8,
  windSpeed: 12,
  visibility: 8,
  humidity: 78,
  dewPoint: 5,
};

function rated(
  stars: 1 | 1.5 | 2 | 2.5 | 3 | 3.5 | 4 | 4.5 | 5,
  extras: {
    factors?: string[];
    crash_history?: CrashHistory;
  } = {},
): DifficultyDisplayState {
  const response: DifficultyResponse = {
    stars,
    reason: "ok",
    probability: 0.25,
    coverage_fraction: 1,
    thresholds_version: "stars-v1-provisional",
    model_version: "mock-1",
    ...extras,
  };
  return mapDifficultyToDisplayState({ status: "ok", response });
}

function outsideCoverage(): DifficultyDisplayState {
  return mapDifficultyToDisplayState({
    status: "ok",
    response: {
      stars: null,
      reason: "out_of_coverage",
      probability: null,
      coverage_fraction: 0.12,
      thresholds_version: "stars-v1-provisional",
      model_version: "mock-1",
    },
  });
}

function emptyRisk() {
  return { value: 0, level: "safe" as const, factors: [] };
}

/** Davis Square → Seaport (MA) — four time-ordered routes with half-stars. */
export function exampleBostonDrive(): {
  response: RoutesResponse;
  ratings: Record<string, DifficultyDisplayState>;
  departureTime: string;
  weatherLabel: string;
} {
  const departureTime = "2026-12-23T17:40:00-05:00";
  const start = { lng: -71.122, lat: 42.396, name: "Davis Square" };
  const end = { lng: -71.043, lat: 42.352, name: "Seaport" };

  const routes: Route[] = [
    {
      id: "ex-i93",
      name: "via I-93 S",
      start,
      end,
      totalDistance: 11748,
      estimatedDuration: 24 * 60,
      geometry: [
        [-71.122, 42.396],
        [-71.09, 42.38],
        [-71.06, 42.36],
        [-71.043, 42.352],
      ],
      steps: [
        { endDistanceM: 966, name: "Highland Avenue", ref: undefined },
        { endDistanceM: 3058, name: "Interstate 93 South", ref: "I 93" },
        { endDistanceM: 11748, name: "Interstate 93 South", ref: "I 93" },
      ],
      segments: [
        {
          id: "ex-i93-s0",
          start,
          end: { lng: -71.09, lat: 42.38, name: "Highland Ave" },
          distance: 966,
          roadType: "arterial",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
        {
          id: "ex-i93-s1",
          start: { lng: -71.09, lat: 42.38, name: "Highland Ave" },
          end: { lng: -71.07, lat: 42.37, name: "McGrath Hwy" },
          distance: 2092,
          roadType: "highway",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
        {
          id: "ex-i93-s2",
          start: { lng: -71.07, lat: 42.37, name: "McGrath Hwy" },
          end,
          distance: 8690,
          roadType: "highway",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
      ],
      risk: emptyRisk(),
    },
    {
      id: "ex-storrow",
      name: "via Storrow Dr",
      start,
      end,
      totalDistance: 10943,
      estimatedDuration: 27 * 60,
      geometry: [
        [-71.122, 42.396],
        [-71.1, 42.385],
        [-71.08, 42.37],
        [-71.065, 42.36],
        [-71.05, 42.355],
        [-71.043, 42.352],
      ],
      segments: [
        {
          id: "ex-st-s0",
          start,
          end: { lng: -71.1, lat: 42.385, name: "Highland Ave" },
          distance: 966,
          roadType: "arterial",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
        {
          id: "ex-st-s1",
          start: { lng: -71.1, lat: 42.385, name: "Highland Ave" },
          end: { lng: -71.08, lat: 42.37, name: "McGrath Hwy" },
          distance: 2092,
          roadType: "arterial",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
        {
          id: "ex-st-s2",
          start: { lng: -71.08, lat: 42.37, name: "McGrath Hwy" },
          end: { lng: -71.065, lat: 42.36, name: "Storrow Dr" },
          distance: 3862,
          roadType: "arterial",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
        {
          id: "ex-st-s3",
          start: { lng: -71.065, lat: 42.36, name: "Storrow Dr" },
          end: { lng: -71.055, lat: 42.358, name: "Leverett Circle" },
          distance: 644,
          roadType: "arterial",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
        {
          id: "ex-st-s4",
          start: { lng: -71.055, lat: 42.358, name: "Leverett Circle" },
          end: { lng: -71.048, lat: 42.354, name: "Atlantic Ave" },
          distance: 1931,
          roadType: "arterial",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
        {
          id: "ex-st-s5",
          start: { lng: -71.048, lat: 42.354, name: "Atlantic Ave" },
          end,
          distance: 1448,
          roadType: "arterial",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
      ],
      risk: emptyRisk(),
    },
    {
      id: "ex-massave",
      name: "via Mass Ave",
      start,
      end,
      totalDistance: 10139,
      estimatedDuration: 33 * 60,
      geometry: [
        [-71.122, 42.396],
        [-71.1, 42.37],
        [-71.07, 42.355],
        [-71.043, 42.352],
      ],
      segments: [
        {
          id: "ex-ma-s0",
          start,
          end: { lng: -71.1, lat: 42.37, name: "Mass Ave" },
          distance: 4000,
          roadType: "arterial",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
        {
          id: "ex-ma-s1",
          start: { lng: -71.1, lat: 42.37, name: "Mass Ave" },
          end,
          distance: 6139,
          roadType: "arterial",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
      ],
      risk: emptyRisk(),
    },
    {
      id: "ex-mcgrath",
      name: "via McGrath Hwy",
      start,
      end,
      totalDistance: 11104,
      estimatedDuration: 35 * 60,
      geometry: [
        [-71.122, 42.396],
        [-71.095, 42.375],
        [-71.06, 42.36],
        [-71.043, 42.352],
      ],
      segments: [
        {
          id: "ex-mg-s0",
          start,
          end: { lng: -71.095, lat: 42.375, name: "McGrath Hwy" },
          distance: 4500,
          roadType: "highway",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
        {
          id: "ex-mg-s1",
          start: { lng: -71.095, lat: 42.375, name: "McGrath Hwy" },
          end,
          distance: 6604,
          roadType: "highway",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
      ],
      risk: emptyRisk(),
    },
  ];

  const i93Crash = {
    status: "ok" as const,
    index_version: "ne-crash-v1",
    coverage: "full" as const,
    uncovered_states: [] as string[],
    outside_new_england: false,
    stretches_found: 2,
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
          [-71.09, 42.38] as [number, number],
          [-71.07, 42.37] as [number, number],
        ],
      },
      {
        start_distance_m: 7000,
        end_distance_m: 8500,
        start_distance_mi: 4.3,
        end_distance_mi: 5.3,
        length_mi: 0.9,
        states: ["MA"],
        recorded_crashes: 5,
        peak_crashes_per_km: 1.4,
        severity: 0.4,
        geometry: [
          [-71.06, 42.36] as [number, number],
          [-71.05, 42.355] as [number, number],
        ],
      },
    ],
  };

  // higher_stars_safer: Storrow (4★) is easiest; I-93 2.5; Mass Ave 1.5; McGrath 3.
  return {
    departureTime,
    weatherLabel: "Light rain · 48°F",
    response: {
      routes,
      source: { mapbox: "mock", weather: "mock", mlflow: "off" },
    },
    ratings: {
      "ex-i93": rated(2.5, {
        factors: ["rain", "rush_hour"],
        crash_history: i93Crash,
      }),
      "ex-storrow": rated(4, { factors: ["busy_arterials"] }),
      "ex-massave": rated(1.5, { factors: ["heavy_rain", "night_driving"] }),
      "ex-mcgrath": rated(3, { factors: ["divided_highway"] }),
    },
  };
}

/** Pittsfield → Great Barrington with one NY leg outside NE coverage. */
export function exampleOutsideCoverage(): {
  response: RoutesResponse;
  ratings: Record<string, DifficultyDisplayState>;
  departureTime: string;
  weatherLabel: string;
} {
  const departureTime = "2026-12-23T14:00:00-05:00";
  const start = { lng: -73.254, lat: 42.45, name: "Pittsfield" };
  const end = { lng: -73.362, lat: 42.196, name: "Great Barrington" };

  const routes: Route[] = [
    {
      id: "ex-us7",
      name: "via US-7 S",
      start,
      end,
      totalDistance: 34440,
      estimatedDuration: 36 * 60,
      geometry: [
        [-73.254, 42.45],
        [-73.3, 42.32],
        [-73.362, 42.196],
      ],
      segments: [
        {
          id: "ex-us7-s0",
          start,
          end,
          distance: 34440,
          roadType: "arterial",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
      ],
      risk: emptyRisk(),
    },
    {
      id: "ex-ma41",
      name: "via MA-41 S",
      start,
      end,
      totalDistance: 36372,
      estimatedDuration: 41 * 60,
      geometry: [
        [-73.254, 42.45],
        [-73.28, 42.3],
        [-73.362, 42.196],
      ],
      segments: [
        {
          id: "ex-ma41-s0",
          start,
          end,
          distance: 36372,
          roadType: "arterial",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
      ],
      risk: emptyRisk(),
    },
    {
      id: "ex-ny22",
      name: "via NY-22 S",
      start,
      end,
      totalDistance: 54400,
      estimatedDuration: 52 * 60,
      geometry: [
        [-73.254, 42.45],
        [-73.45, 42.35],
        [-73.4, 42.25],
        [-73.362, 42.196],
      ],
      segments: [
        {
          id: "ex-ny22-s0",
          start,
          end,
          distance: 54400,
          roadType: "arterial",
          conditions: CLEAR_WEATHER,
          risk: emptyRisk(),
        },
      ],
      risk: emptyRisk(),
    },
  ];

  return {
    departureTime,
    weatherLabel: "Partly cloudy · 42°F",
    response: {
      routes,
      source: { mapbox: "mock", weather: "mock", mlflow: "off" },
    },
    ratings: {
      "ex-us7": rated(4.5),
      "ex-ma41": rated(3.0),
      "ex-ny22": outsideCoverage(),
    },
  };
}
