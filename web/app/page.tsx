"use client";

import { useCallback, useMemo, useRef, useState } from "react";
import { ThemeBrandLogo } from "@/components/ThemeBrandLogo";
import { SearchForm, type SearchPayload } from "@/components/SearchForm";
import { DriveStackBand } from "@/components/routes/DriveStackBand";
import { RouteStopStrip } from "@/components/routes/RouteStopStrip";
import { RoutesLoadError } from "@/components/routes/RoutesLoadError";
import {
  DifficultyLegendLink,
  DifficultyScaleLine,
} from "@/components/routes/DifficultyLegend";
import type { DifficultyDisplayState } from "@/lib/difficulty";
import {
  departureTimeWithOffset,
  difficultyRequestForRoute,
  fetchDifficultyDisplayState,
} from "@/lib/difficulty/client";
import {
  exampleBostonDrive,
  exampleOutsideCoverage,
} from "@/lib/routes/exampleData";
import type { RoutesResponse } from "@/lib/types";
import { formatDepartureClock } from "@/lib/ui/distance";
import { STRINGS } from "@/lib/ui/tokens";

type ExampleMode = "boston" | "outside" | null;

export default function HomePage() {
  const [data, setData] = useState<RoutesResponse | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [routeError, setRouteError] = useState(false);
  const [lastPayload, setLastPayload] = useState<SearchPayload | null>(null);
  const [departureTime, setDepartureTime] = useState(() => departureTimeWithOffset());
  const [weatherLabel, setWeatherLabel] = useState<string | null>(null);
  const [ratings, setRatings] = useState<Map<string, DifficultyDisplayState>>(
    () => new Map(),
  );
  const [exampleMode, setExampleMode] = useState<ExampleMode>(null);
  const abortRef = useRef<AbortController | null>(null);

  const loadDifficulty = useCallback(
    async (routes: RoutesResponse["routes"], dep: string) => {
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      setRatings(
        new Map(routes.map((r) => [r.id, { kind: "loading" as const }])),
      );

      const next = new Map<string, DifficultyDisplayState>();
      await Promise.all(
        routes.map(async (route) => {
          const state = await fetchDifficultyDisplayState(
            difficultyRequestForRoute(route, dep),
            { signal: controller.signal },
          );
          if (!controller.signal.aborted) next.set(route.id, state);
        }),
      );
      if (!controller.signal.aborted) setRatings(new Map(next));
    },
    [],
  );

  async function search(payload: SearchPayload) {
    setLoading(true);
    setRouteError(false);
    setSelectedId(null);
    setExampleMode(null);
    setLastPayload(payload);
    const dep = departureTimeWithOffset();
    setDepartureTime(dep);
    setWeatherLabel(null);
    try {
      const res = await fetch("/api/routes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        setRouteError(true);
        setData(null);
        return;
      }
      const result = (await res.json()) as RoutesResponse;
      setData(result);
      setSelectedId(result.routes[0]?.id ?? null);
      const first = result.routes[0];
      if (first?.segments[0]) {
        const c = first.segments[0].conditions;
        const precip =
          c.precipitationType === "none"
            ? "Clear"
            : c.precipitationType.charAt(0).toUpperCase() +
              c.precipitationType.slice(1);
        const f = Math.round((c.temperature * 9) / 5 + 32);
        setWeatherLabel(`${precip} · ${f}°F`);
      }
      await loadDifficulty(result.routes, dep);
    } catch {
      setRouteError(true);
      setData(null);
    } finally {
      setLoading(false);
    }
  }

  function loadExample(mode: "boston" | "outside") {
    const pack =
      mode === "boston" ? exampleBostonDrive() : exampleOutsideCoverage();
    setRouteError(false);
    setExampleMode(mode);
    setLoading(false);
    setData(pack.response);
    setDepartureTime(pack.departureTime);
    setWeatherLabel(pack.weatherLabel);
    setSelectedId(pack.response.routes[0]?.id ?? null);
    setRatings(new Map(Object.entries(pack.ratings)));
  }

  function cycleExample() {
    if (exampleMode === "boston") loadExample("outside");
    else loadExample("boston");
  }

  const selected = data?.routes.find((r) => r.id === selectedId) ?? null;
  const originName = selected?.start.name ?? lastPayload?.from ?? "Origin";
  const destName = selected?.end.name ?? lastPayload?.to ?? "Destination";

  const ratingMap = useMemo(() => ratings, [ratings]);

  return (
    <main className="fr-shell">
      <header className="fr-header">
        <ThemeBrandLogo height={28} priority />
        <SearchForm onSubmit={search} loading={loading} />
        <button
          type="button"
          className="fr-link-btn fr-header__example"
          onClick={cycleExample}
        >
          Example data
        </button>
      </header>

      {routeError ? (
        <RoutesLoadError
          onRetry={() => {
            if (lastPayload) void search(lastPayload);
          }}
        />
      ) : null}

      {data && !routeError ? (
        <>
          <div className="fr-trip">
            <div>
              <h1 className="fr-trip__title">
                {originName} → {destName}
              </h1>
              <p className="fr-trip__meta">
                Leaving {formatDepartureClock(departureTime)}
                {weatherLabel ? (
                  <>
                    {" "}
                    · {STRINGS["weather.label"]} · {weatherLabel}
                  </>
                ) : null}{" "}
                · {data.routes.length} routes, in time order
              </p>
            </div>
            <DifficultyLegendLink />
          </div>

          <DriveStackBand
            routes={data.routes}
            selectedId={selectedId}
            onSelect={setSelectedId}
            ratings={ratingMap}
            departureTime={departureTime}
            onRetryDifficulty={() => {
              if (data) void loadDifficulty(data.routes, departureTime);
            }}
          />

          {selected ? (
            <RouteStopStrip route={selected} departureTime={departureTime} />
          ) : null}
        </>
      ) : null}

      {!data && !loading && !routeError ? (
        <p style={{ color: "var(--fr-text-secondary)", fontSize: 14 }}>
          Search New England routes (ME, MA, CT, VT, RI), or load example data to
          preview difficulty stars.
        </p>
      ) : null}

      <footer className="fr-footer">
        <span>Weather data: OpenWeather · Map: Mapbox</span>
        <DifficultyScaleLine />
      </footer>
    </main>
  );
}
