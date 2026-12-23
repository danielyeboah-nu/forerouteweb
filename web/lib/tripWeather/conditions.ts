import { STRINGS } from "@/lib/ui/tokens";

export type PrecipKind =
  | "none"
  | "lightRain"
  | "rain"
  | "heavyRain"
  | "lightSnow"
  | "snow"
  | "freezingRain"
  | "sleet";

export type SurfaceKind = "dry" | "wet" | "slushy" | "snowy" | "icy";

export type HourlySample = {
  timeIso: string;
  tempF: number;
  /** mm liquid water equivalent in the hour. */
  precipMm: number;
  precipProb: number;
  /** WMO weather code when available. */
  weatherCode?: number;
  snowfallCm?: number;
  rainMm?: number;
};

const PRECIP = STRINGS["tripWeather.precip"] as Record<string, string>;
const SURFACE = STRINGS["tripWeather.surface"] as Record<string, string>;

export function derivePrecip(sample: HourlySample): {
  kind: PrecipKind;
  label: string;
} {
  const code = sample.weatherCode ?? 0;
  const snow = sample.snowfallCm ?? 0;
  const rain = sample.rainMm ?? sample.precipMm;
  const mm = sample.precipMm;

  let kind: PrecipKind = "none";

  // Freezing rain / ice pellets (WMO 56–57, 66–67, 71–77 handled as snow)
  if (code === 66 || code === 67 || code === 56 || code === 57) {
    kind = "freezingRain";
  } else if (code === 71 || code === 73 || code === 75 || code === 77 || snow > 0) {
    kind = snow < 0.5 && mm > 0 ? "lightSnow" : snow >= 1.5 || mm >= 2 ? "snow" : "lightSnow";
    if (snow <= 0 && mm <= 0 && code >= 71 && code < 80) kind = "lightSnow";
  } else if (code === 85 || code === 86) {
    kind = "snow";
  } else if (code === 51 || code === 53 || code === 55 || (rain > 0 && rain < 0.5)) {
    kind = "lightRain";
  } else if (code === 61 || code === 63 || code === 80 || code === 81) {
    kind = rain >= 4 || mm >= 4 ? "heavyRain" : "rain";
  } else if (code === 65 || code === 82) {
    kind = "heavyRain";
  } else if (mm > 0) {
    if (mm < 0.5) kind = "lightRain";
    else if (mm >= 4) kind = "heavyRain";
    else kind = "rain";
  } else {
    kind = "none";
  }

  // Sleet-ish mixed: treat WMO 68–69 / drizzle+snow edge as sleet
  if (code === 68 || code === 69) kind = "sleet";

  let label = PRECIP[kind] ?? PRECIP.none;
  if (sample.precipProb > 0 && kind !== "none") {
    label = `${label} ${PRECIP.chance.replace("{chance}", String(Math.round(sample.precipProb)))}`;
  }
  return { kind, label };
}

export function deriveSurface(
  precip: PrecipKind,
  tempF: number,
): { kind: SurfaceKind; label: string } {
  let kind: SurfaceKind = "dry";
  if (precip === "none") {
    kind = "dry";
  } else if (precip === "freezingRain") {
    kind = "icy";
  } else if (precip === "sleet") {
    kind = tempF <= 34 ? "icy" : "slushy";
  } else if (precip === "snow" || precip === "lightSnow") {
    kind = tempF <= 28 ? "snowy" : "slushy";
  } else {
    // rain family
    kind = tempF <= 32 ? "icy" : "wet";
  }
  return { kind, label: SURFACE[kind] ?? SURFACE.dry };
}

export function isAfterDark(
  arrival: Date,
  sunriseIso: string | null | undefined,
  sunsetIso: string | null | undefined,
): boolean {
  if (!sunriseIso || !sunsetIso) return false;
  const rise = new Date(sunriseIso).getTime();
  const set = new Date(sunsetIso).getTime();
  const t = arrival.getTime();
  if (!Number.isFinite(rise) || !Number.isFinite(set)) return false;
  return t < rise || t >= set;
}

export function formatTempF(tempF: number): string {
  return `${Math.round(tempF)}°F`;
}
