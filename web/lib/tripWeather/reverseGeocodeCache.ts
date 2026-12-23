type CacheEntry = { place: string | null; at: number };

const cache = new Map<string, CacheEntry>();
const CACHE_TTL_MS = 30 * 60_000;

/** Round coordinates for cache keys (~110 m). */
export function roundCoordKey(lng: number, lat: number): string {
  return `${lng.toFixed(3)},${lat.toFixed(3)}`;
}

/**
 * Reverse-geocode a mid-route point to a locality/town name.
 * 3s timeout; cached by rounded coordinate. Returns null when unnamed / failed.
 */
export async function reverseGeocodeTown(
  lng: number,
  lat: number,
  token: string | undefined,
  opts: { signal?: AbortSignal; timeoutMs?: number } = {},
): Promise<string | null> {
  const key = roundCoordKey(lng, lat);
  const hit = cache.get(key);
  if (hit && Date.now() - hit.at < CACHE_TTL_MS) return hit.place;

  if (!token) {
    cache.set(key, { place: null, at: Date.now() });
    return null;
  }

  const timeoutMs = opts.timeoutMs ?? 3_000;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  const onAbort = () => controller.abort();
  opts.signal?.addEventListener("abort", onAbort);

  try {
    const url =
      `https://api.mapbox.com/geocoding/v5/mapbox.places/${lng},${lat}.json` +
      `?limit=1&types=place,locality&access_token=${encodeURIComponent(token)}`;
    const res = await fetch(url, { signal: controller.signal, cache: "force-cache" });
    if (!res.ok) {
      cache.set(key, { place: null, at: Date.now() });
      return null;
    }
    const data = (await res.json()) as {
      features: Array<{
        text?: string;
        place_name?: string;
        context?: Array<{ id: string; short_code?: string; text?: string }>;
      }>;
    };
    const f = data.features[0];
    if (!f?.text) {
      cache.set(key, { place: null, at: Date.now() });
      return null;
    }

    let state: string | null = null;
    for (const c of f.context ?? []) {
      if (c.id.startsWith("region")) {
        const sc = c.short_code?.replace(/^US-/i, "") ?? null;
        state = sc && sc.length === 2 ? sc.toUpperCase() : null;
        break;
      }
    }
    const place = state ? `${f.text}, ${state}` : f.text;
    cache.set(key, { place, at: Date.now() });
    return place;
  } catch {
    cache.set(key, { place: null, at: Date.now() });
    return null;
  } finally {
    clearTimeout(timer);
    opts.signal?.removeEventListener("abort", onAbort);
  }
}

/** Test helper. */
export function clearReverseGeocodeCache(): void {
  cache.clear();
}
