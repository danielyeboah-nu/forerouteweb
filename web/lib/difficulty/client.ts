import type { DifficultyRequest, DifficultyResponse } from "./contract";
import { RouteSource } from "./generated";
import {
  DifficultyContractError,
  mapDifficultyToDisplayState,
  type DifficultyDisplayState,
} from "./displayState";
import type { Route } from "@/lib/types";

const DEFAULT_TIMEOUT_MS = 8_000;

export function departureTimeWithOffset(date = new Date()): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  const offsetMin = -date.getTimezoneOffset();
  const sign = offsetMin >= 0 ? "+" : "-";
  const abs = Math.abs(offsetMin);
  const hh = pad(Math.floor(abs / 60));
  const mm = pad(abs % 60);
  return (
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}` +
    `T${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}` +
    `${sign}${hh}:${mm}`
  );
}

export function difficultyRequestForRoute(
  route: Route,
  departureTime: string,
  fixtureId?: string,
): DifficultyRequest {
  const body: DifficultyRequest = {
    departure_time: departureTime,
    source: RouteSource.Mapbox,
    origin: { lng: route.start.lng, lat: route.start.lat },
    destination: { lng: route.end.lng, lat: route.end.lat },
    segments:
      route.geometry.length >= 2
        ? [
            {
              polyline: route.geometry.map(([lng, lat]) => [lng, lat]),
              distance_m: route.totalDistance,
            },
          ]
        : route.segments.map((s) => ({
            start: { lng: s.start.lng, lat: s.start.lat },
            end: { lng: s.end.lng, lat: s.end.lat },
            distance_m: s.distance,
          })),
  };
  if (fixtureId) body.fixture_id = fixtureId;
  return body;
}

export async function fetchDifficultyDisplayState(
  request: DifficultyRequest,
  opts: { signal?: AbortSignal; timeoutMs?: number } = {},
): Promise<DifficultyDisplayState> {
  const timeoutMs = opts.timeoutMs ?? DEFAULT_TIMEOUT_MS;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  const onAbort = () => controller.abort();
  opts.signal?.addEventListener("abort", onAbort);

  try {
    const res = await fetch("/api/difficulty", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
      signal: controller.signal,
    });

    let json: unknown = null;
    try {
      json = await res.json();
    } catch {
      json = null;
    }

    if (res.ok) {
      return mapDifficultyToDisplayState({
        status: "ok",
        response: json as DifficultyResponse,
      });
    }

    try {
      return mapDifficultyToDisplayState({
        status: "failure",
        failure: { type: "http", status: res.status, body: json },
      });
    } catch (err) {
      if (err instanceof DifficultyContractError) {
        return { kind: "notEnoughData", hint: "tryAgain" };
      }
      throw err;
    }
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      return mapDifficultyToDisplayState({
        status: "failure",
        failure: { type: "timeout" },
      });
    }
    return mapDifficultyToDisplayState({
      status: "failure",
      failure: { type: "network" },
    });
  } finally {
    clearTimeout(timer);
    opts.signal?.removeEventListener("abort", onAbort);
  }
}
