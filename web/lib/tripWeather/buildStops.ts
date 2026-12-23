import type { Route } from "@/lib/types";
import {
  formatArrivalTime,
  formatDepartureClock,
} from "@/lib/ui/distance";
import {
  cleanEndpointLabel,
  stateAbbrevFromLabel,
  townOnly,
} from "./placeLabels";
import {
  roadAtDistance,
  stepsFromRouteSegments,
  type RouteStep,
} from "./roadAtDistance";

export const MAX_TIMELINE_STOPS = 12;

export type TimelineStopKind = "origin" | "mid" | "destination";

export type TimelineStop = {
  kind: TimelineStopKind;
  /** Visible place label — never "Stop N" / "Checkpoint". */
  place: string;
  road: string | null;
  distanceM: number;
  /** Seconds from departure. */
  etaOffsetSec: number;
  arrivalLabel: string;
  lng: number;
  lat: number;
};

export type MidRouteCandidate = {
  distanceM: number;
  lng: number;
  lat: number;
  /** Resolved town label, or null/empty to omit. */
  place: string | null;
};

function pointAtFraction(
  geometry: [number, number][],
  fraction: number,
): [number, number] {
  if (geometry.length === 0) return [0, 0];
  if (geometry.length === 1 || fraction <= 0) return geometry[0];
  if (fraction >= 1) return geometry[geometry.length - 1];

  // Approximate by index for UI sampling (Mapbox overview is dense enough).
  const idx = Math.min(
    geometry.length - 1,
    Math.max(0, Math.round(fraction * (geometry.length - 1))),
  );
  return geometry[idx];
}

/**
 * Candidate mid-route sample points evenly along the polyline.
 * Caller reverse-geocodes and fills `place`; unnamed points are omitted later.
 */
export function midRouteSamplePoints(
  route: Route,
  maxMid = MAX_TIMELINE_STOPS - 2,
): Array<{ distanceM: number; lng: number; lat: number }> {
  const total = Math.max(1, route.totalDistance);
  const count = Math.min(maxMid, Math.max(0, Math.floor(route.segments.length)));
  // Prefer ~every 15–25 mi, capped so origin+dest+mids ≤ 12.
  const spacingM = 20 * 1609.344;
  const bySpacing = Math.max(0, Math.floor(total / spacingM) - 1);
  const n = Math.min(maxMid, Math.max(count > 0 ? Math.min(count, 4) : 0, bySpacing));
  if (n <= 0 || route.geometry.length < 3) return [];

  const out: Array<{ distanceM: number; lng: number; lat: number }> = [];
  for (let i = 1; i <= n; i++) {
    const frac = i / (n + 1);
    const [lng, lat] = pointAtFraction(route.geometry, frac);
    out.push({ distanceM: total * frac, lng, lat });
  }
  return out;
}

function etaOffset(route: Route, distanceM: number): number {
  const total = Math.max(1, route.totalDistance);
  return (distanceM / total) * route.estimatedDuration;
}

/**
 * Build the final timeline rows from origin, resolved mid-route towns, and destination.
 * - Zero "Stop N" / "Checkpoint" / "{n} km into the trip" labels
 * - Deduplicate consecutive identical towns
 * - Never repeat origin/destination town as a mid stop
 * - Cap at 12 rows; fall back to origin → destination when no mids resolve
 */
export function buildTripWeatherStops(input: {
  route: Route;
  departureTime: string;
  midResolved?: MidRouteCandidate[];
  steps?: RouteStep[];
}): TimelineStop[] {
  const { route, departureTime, midResolved = [], steps } = input;
  const stepList =
    steps && steps.length > 0
      ? steps
      : route.steps && route.steps.length > 0
        ? route.steps
        : stepsFromRouteSegments(route);

  const originRaw = route.start.name ?? "";
  const destRaw = route.end.name ?? "";
  const originPlace = cleanEndpointLabel(originRaw) || "Origin";
  const destPlace = cleanEndpointLabel(destRaw) || "Destination";
  const originTown = townOnly(originPlace).toLowerCase();
  const destTown = townOnly(destPlace).toLowerCase();
  const originState = stateAbbrevFromLabel(originPlace);

  const origin: TimelineStop = {
    kind: "origin",
    place: originPlace,
    road: roadAtDistance(stepList, 0, route.name),
    distanceM: 0,
    etaOffsetSec: 0,
    arrivalLabel: formatDepartureClock(departureTime),
    lng: route.start.lng,
    lat: route.start.lat,
  };

  const destination: TimelineStop = {
    kind: "destination",
    place: destPlace,
    road: roadAtDistance(stepList, route.totalDistance, route.name),
    distanceM: route.totalDistance,
    etaOffsetSec: route.estimatedDuration,
    arrivalLabel: formatArrivalTime(departureTime, route.estimatedDuration),
    lng: route.end.lng,
    lat: route.end.lat,
  };

  const mids: TimelineStop[] = [];
  let lastTown = originTown;

  for (const mid of midResolved) {
    if (!mid.place || !mid.place.trim()) continue;

    let place = cleanEndpointLabel(mid.place);
    if (!place) continue;

    const town = townOnly(place).toLowerCase();
    if (!town) continue;
    if (town === originTown || town === destTown) continue;
    if (town === lastTown) continue;

    // State abbrev only when different from origin state.
    const midState = stateAbbrevFromLabel(place);
    if (midState && originState && midState === originState) {
      place = townOnly(place);
    } else if (!midState) {
      place = townOnly(place);
    }

    const offset = etaOffset(route, mid.distanceM);
    mids.push({
      kind: "mid",
      place,
      road: roadAtDistance(stepList, mid.distanceM, route.name),
      distanceM: mid.distanceM,
      etaOffsetSec: offset,
      arrivalLabel: formatArrivalTime(departureTime, offset),
      lng: mid.lng,
      lat: mid.lat,
    });
    lastTown = town;

    // Leave room for destination (origin already counted).
    if (1 + mids.length + 1 >= MAX_TIMELINE_STOPS) break;
  }

  const stops = [origin, ...mids, destination];
  // Hard cap — drop excess mids from the end before destination.
  if (stops.length > MAX_TIMELINE_STOPS) {
    const keepMids = MAX_TIMELINE_STOPS - 2;
    return [origin, ...mids.slice(0, keepMids), destination];
  }
  return stops;
}

/** Guard used in tests: no placeholder stop numbering. */
export function hasForbiddenStopLabel(place: string): boolean {
  return (
    /^stop\s*\d+/i.test(place) ||
    /^checkpoint\b/i.test(place) ||
    /\d+\s*km\s+into\s+the\s+trip/i.test(place)
  );
}
