import type { LngLat } from "@/lib/types";

/** Known places for offline / no-token mock geocoding. Unknown names → null. */
export const MOCK_PLACE_LOOKUP: Record<string, LngLat> = {
  boston: { lng: -71.0589, lat: 42.3601, name: "Boston, MA" },
  "davis square": {
    lng: -71.122,
    lat: 42.396,
    name: "Davis Square, Somerville, MA",
  },
  seaport: { lng: -71.043, lat: 42.352, name: "Seaport, Boston, MA" },
  portland: { lng: -70.2558, lat: 43.6591, name: "Portland, ME" },
  "portland me": { lng: -70.2558, lat: 43.6591, name: "Portland, ME" },
  hartford: { lng: -72.6851, lat: 41.7658, name: "Hartford, CT" },
  providence: { lng: -71.4128, lat: 41.824, name: "Providence, RI" },
  burlington: { lng: -73.2121, lat: 44.4759, name: "Burlington, VT" },
  pittsfield: { lng: -73.254, lat: 42.45, name: "Pittsfield, MA" },
  "great barrington": {
    lng: -73.362,
    lat: 42.196,
    name: "Great Barrington, MA",
  },
  manchester: { lng: -71.4548, lat: 42.9956, name: "Manchester, NH" },
  "new york": { lng: -74.006, lat: 40.7128, name: "New York, NY" },
  nyc: { lng: -74.006, lat: 40.7128, name: "New York, NY" },
};

/** Resolve a place name from the mock table. Never invents Boston for unknowns. */
export function resolveMockPlace(query: string): LngLat | null {
  const key = query.toLowerCase().trim();
  if (!key) return null;
  return MOCK_PLACE_LOOKUP[key] ?? null;
}
