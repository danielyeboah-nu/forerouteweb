import { DISTANCE } from "./tokens";

const METERS_PER_MILE = 1609.344;

/** Format metres as mi / ft per contracts/ui/tokens.json → distance. */
export function formatDistance(meters: number): string {
  const miles = meters / METERS_PER_MILE;
  if (miles < 0.1) {
    const feet = Math.round((miles * 5280) / DISTANCE.feetRoundTo) * DISTANCE.feetRoundTo;
    return DISTANCE.visibleFeet.replace("{value}", String(feet));
  }
  return DISTANCE.visibleMiles.replace(
    "{value}",
    miles.toFixed(DISTANCE.milesDecimals),
  );
}

export function formatDistanceA11y(meters: number): string {
  const miles = meters / METERS_PER_MILE;
  if (miles < 0.1) {
    const feet = Math.round((miles * 5280) / DISTANCE.feetRoundTo) * DISTANCE.feetRoundTo;
    return DISTANCE.a11yFeet.replace("{value}", String(feet));
  }
  return DISTANCE.a11yMiles.replace(
    "{value}",
    miles.toFixed(DISTANCE.milesDecimals),
  );
}

export function formatDurationMinutes(seconds: number): string {
  const mins = Math.max(1, Math.round(seconds / 60));
  return `${mins} min`;
}

export function formatArrivalTime(departureIso: string, durationSeconds: number): string {
  const arrival = new Date(new Date(departureIso).getTime() + durationSeconds * 1000);
  return arrival.toLocaleTimeString("en-US", {
    hour: "numeric",
    minute: "2-digit",
  });
}

export function formatDepartureClock(departureIso: string): string {
  return new Date(departureIso).toLocaleTimeString("en-US", {
    hour: "numeric",
    minute: "2-digit",
  });
}
