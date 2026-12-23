import type { HourlySample } from "./conditions";

export type StopForecast = {
  sample: HourlySample | null;
  sunrise: string | null;
  sunset: string | null;
  unavailable: boolean;
};

type OpenMeteoResponse = {
  hourly?: {
    time: string[];
    temperature_2m: (number | null)[];
    precipitation_probability?: (number | null)[];
    precipitation?: (number | null)[];
    weathercode?: (number | null)[];
    snowfall?: (number | null)[];
    rain?: (number | null)[];
  };
  daily?: {
    time: string[];
    sunrise?: string[];
    sunset?: string[];
  };
};

function closestHourIndex(times: string[], target: Date): number {
  let best = 0;
  let bestDiff = Infinity;
  const t = target.getTime();
  for (let i = 0; i < times.length; i++) {
    const d = Math.abs(new Date(times[i]).getTime() - t);
    if (d < bestDiff) {
      bestDiff = d;
      best = i;
    }
  }
  return best;
}

/**
 * Fetch hourly forecast for a stop's arrival ETA via Open-Meteo (no API key).
 * Returns unavailable rather than inventing weather.
 */
export async function fetchStopForecast(
  lat: number,
  lng: number,
  arrival: Date,
  opts: { signal?: AbortSignal; timeoutMs?: number } = {},
): Promise<StopForecast> {
  const timeoutMs = opts.timeoutMs ?? 5_000;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  const onAbort = () => controller.abort();
  opts.signal?.addEventListener("abort", onAbort);

  const params = new URLSearchParams({
    latitude: String(lat),
    longitude: String(lng),
    hourly:
      "temperature_2m,precipitation_probability,precipitation,weathercode,snowfall,rain",
    temperature_unit: "fahrenheit",
    timezone: "auto",
    forecast_days: "3",
    daily: "sunrise,sunset",
  });

  try {
    const res = await fetch(
      `https://api.open-meteo.com/v1/forecast?${params}`,
      { signal: controller.signal, cache: "no-store" },
    );
    if (!res.ok) {
      return { sample: null, sunrise: null, sunset: null, unavailable: true };
    }
    const data = (await res.json()) as OpenMeteoResponse;
    const hourly = data.hourly;
    if (!hourly?.time?.length || !hourly.temperature_2m?.length) {
      return { sample: null, sunrise: null, sunset: null, unavailable: true };
    }

    const idx = closestHourIndex(hourly.time, arrival);
    const temp = hourly.temperature_2m[idx];
    if (temp == null || !Number.isFinite(temp)) {
      return { sample: null, sunrise: null, sunset: null, unavailable: true };
    }

    const sample: HourlySample = {
      timeIso: hourly.time[idx],
      tempF: temp,
      precipMm: hourly.precipitation?.[idx] ?? 0,
      precipProb: hourly.precipitation_probability?.[idx] ?? 0,
      weatherCode: hourly.weathercode?.[idx] ?? undefined,
      snowfallCm: hourly.snowfall?.[idx] ?? 0,
      rainMm: hourly.rain?.[idx] ?? 0,
    };

    // Pick daily sunrise/sunset for the arrival local day.
    let sunrise: string | null = null;
    let sunset: string | null = null;
    const dayKey = hourly.time[idx].slice(0, 10);
    const daily = data.daily;
    if (daily?.time?.length) {
      const di = daily.time.findIndex((d) => d === dayKey);
      if (di >= 0) {
        sunrise = daily.sunrise?.[di] ?? null;
        sunset = daily.sunset?.[di] ?? null;
      }
    }

    return { sample, sunrise, sunset, unavailable: false };
  } catch {
    return { sample: null, sunrise: null, sunset: null, unavailable: true };
  } finally {
    clearTimeout(timer);
    opts.signal?.removeEventListener("abort", onAbort);
  }
}
