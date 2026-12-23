import type { CrashHistoryStretch } from "@/lib/difficulty";
import { STRINGS } from "@/lib/ui/tokens";
import { townOnly } from "@/lib/tripWeather/placeLabels";
import {
  roadAtDistance,
  type RouteStep,
} from "@/lib/tripWeather/roadAtDistance";

const LOCATION = STRINGS["crashyStretches.location"] as {
  near: string;
  through: string;
  between: string;
  townOnly: string;
};

export type TimelineTown = {
  distanceM: number;
  town: string;
};

function townNearDistance(
  towns: readonly TimelineTown[],
  distanceM: number,
): string | null {
  if (towns.length === 0) return null;
  let best = towns[0];
  let bestDiff = Math.abs(best.distanceM - distanceM);
  for (const t of towns) {
    const d = Math.abs(t.distanceM - distanceM);
    if (d < bestDiff) {
      best = t;
      bestDiff = d;
    }
  }
  return best.town || null;
}

function townsSpanning(
  towns: readonly TimelineTown[],
  startM: number,
  endM: number,
): string[] {
  const mid = (startM + endM) / 2;
  const nearStart = townNearDistance(towns, startM);
  const nearEnd = townNearDistance(towns, endM);
  const nearMid = townNearDistance(towns, mid);
  const out: string[] = [];
  for (const t of [nearStart, nearMid, nearEnd]) {
    if (t && !out.includes(t)) out.push(t);
  }
  return out;
}

/**
 * Client-side road/town label for a crashy stretch.
 * Never returns "Segment {n}" or severity/percent copy.
 */
export function labelCrashyStretch(
  stretch: CrashHistoryStretch,
  opts: {
    steps?: RouteStep[];
    routeName?: string;
    towns?: TimelineTown[];
  } = {},
): string {
  const towns = opts.towns ?? [];
  const midM = (stretch.start_distance_m + stretch.end_distance_m) / 2;
  const road = roadAtDistance(opts.steps, midM, opts.routeName);
  const spanning = townsSpanning(
    towns,
    stretch.start_distance_m,
    stretch.end_distance_m,
  );
  const lengthMi = stretch.length_mi;

  if (road && spanning.length >= 2) {
    // Long enough to treat as through when ≥ ~1.5 mi and same corridor town pair.
    if (lengthMi >= 1.5 && spanning[0] === spanning[spanning.length - 1]) {
      return LOCATION.through
        .replace("{road}", road)
        .replace("{town}", spanning[0]);
    }
    if (spanning.length >= 2 && spanning[0] !== spanning[spanning.length - 1]) {
      return LOCATION.between
        .replace("{road}", road)
        .replace("{townA}", spanning[0])
        .replace("{townB}", spanning[spanning.length - 1]);
    }
    return LOCATION.near.replace("{road}", road).replace("{town}", spanning[0]);
  }

  if (road && spanning.length === 1) {
    if (lengthMi >= 1.5) {
      return LOCATION.through
        .replace("{road}", road)
        .replace("{town}", spanning[0]);
    }
    return LOCATION.near.replace("{road}", road).replace("{town}", spanning[0]);
  }

  if (!road && spanning.length >= 1) {
    return LOCATION.townOnly.replace("{town}", spanning[0]);
  }

  // Road known but no resolved town — prefer the road over a bare distance.
  if (road) return road;

  // Fallback: "{n} mi into the trip"
  const n = stretch.start_distance_mi.toFixed(
    stretch.start_distance_mi >= 10 ? 0 : 1,
  );
  return `${n} mi into the trip`;
}

export function extentLine(stretch: CrashHistoryStretch): string {
  const length = stretch.length_mi.toFixed(stretch.length_mi >= 10 ? 0 : 1);
  const distance = stretch.start_distance_mi.toFixed(
    stretch.start_distance_mi >= 10 ? 0 : 1,
  );
  return STRINGS["crashyStretches.extent"]
    .replace("{length}", length)
    .replace("{distance}", distance);
}

export function townsFromTimelinePlaces(
  stops: Array<{ distanceM: number; place: string; kind: string }>,
): TimelineTown[] {
  return stops
    .filter((s) => s.kind !== "origin" && s.kind !== "destination" ? true : true)
    .map((s) => ({ distanceM: s.distanceM, town: townOnly(s.place) }))
    .filter((t) => t.town.length > 0);
}
