"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ThemeBrandLogo } from "@/components/ThemeBrandLogo";
import { SearchForm, type SearchPayload } from "@/components/SearchForm";
import {
  DriveStackBand,
  type DriveStackBandHandle,
} from "@/components/routes/DriveStackBand";
import { CrashyStretches } from "@/components/routes/CrashyStretches";
import { TripWeatherTimeline } from "@/components/routes/TripWeatherTimeline";
import { RoutesLoadError } from "@/components/routes/RoutesLoadError";
import {
  DifficultyLegendLink,
  DifficultyScaleLine,
} from "@/components/routes/DifficultyLegend";
import type {
  CrashHistory,
  CrashHistoryStretch,
  DifficultyDisplayState,
} from "@/lib/difficulty";
import {
  departureTimeWithOffset,
  difficultyRequestForRoute,
  fetchDifficultyDisplayState,
} from "@/lib/difficulty/client";
import {
  createDifficultyRequestGate,
  type DifficultyRequestGate,
} from "@/lib/difficulty/requestGate";
import type { TimelineTown } from "@/lib/crashyStretches/labels";
import {
  exampleBostonDrive,
  exampleOutsideCoverage,
} from "@/lib/routes/exampleData";
import type { RoutesResponse } from "@/lib/types";
import { formatDepartureClock } from "@/lib/ui/distance";
import { STRINGS } from "@/lib/ui/tokens";

type ExampleMode = "boston" | "outside" | null;

function crashHistoryFromState(
  state: DifficultyDisplayState | undefined,
): CrashHistory | undefined {
  if (!state) return undefined;
  if (state.kind === "rated" || state.kind === "notEnoughData") {
    return state.crash_history;
  }
  return undefined;
}

export default function HomePage() {
  const [data, setData] = useState<RoutesResponse | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [routeError, setRouteError] = useState(false);
  const [locationError, setLocationError] = useState<string | null>(null);
  const [lastPayload, setLastPayload] = useState<SearchPayload | null>(null);
  const [departureTime, setDepartureTime] = useState(() => departureTimeWithOffset());
  const [weatherLabel, setWeatherLabel] = useState<string | null>(null);
  const [ratings, setRatings] = useState<Map<string, DifficultyDisplayState>>(
    () => new Map(),
  );
  const [exampleMode, setExampleMode] = useState<ExampleMode>(null);
  const [timelineTowns, setTimelineTowns] = useState<TimelineTown[]>([]);
  const gateRef = useRef<DifficultyRequestGate | null>(null);
  if (!gateRef.current) gateRef.current = createDifficultyRequestGate();
  const stackRef = useRef<DriveStackBandHandle | null>(null);

  const onTownsResolved = useCallback((towns: TimelineTown[]) => {
    setTimelineTowns(towns);
  }, []);

  const loadDifficulty = useCallback(
    async (routes: RoutesResponse["routes"], dep: string) => {
      const gate = gateRef.current!;
      const { signal, isCurrent } = gate.begin();

      setRatings(
        new Map(routes.map((r) => [r.id, { kind: "loading" as const }])),
      );

      const next = new Map<string, DifficultyDisplayState>();
      await Promise.all(
        routes.map(async (route) => {
          const state = await fetchDifficultyDisplayState(
            difficultyRequestForRoute(route, dep),
            { signal },
          );
          if (isCurrent()) next.set(route.id, state);
        }),
      );
      if (isCurrent()) setRatings(new Map(next));
    },
    [],
  );

  async function search(payload: SearchPayload) {
    setLoading(true);
    setRouteError(false);
    setLocationError(null);
    setSelectedId(null);
    setExampleMode(null);
    setTimelineTowns([]);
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
        const body = (await res.json().catch(() => ({}))) as {
          error?: string;
          message?: string;
        };
        if (body.error === "location_not_found" || res.status === 400) {
          setLocationError(
            body.message ??
              "Could not find that place. Check the name and try again.",
          );
          setData(null);
          setRatings(new Map());
          gateRef.current?.cancel();
          return;
        }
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
    // Invalidate any in-flight live difficulty fetch so it cannot overwrite
    // example ratings (or leave them stuck on loading skeletons).
    gateRef.current?.cancel();

    const pack =
      mode === "boston" ? exampleBostonDrive() : exampleOutsideCoverage();
    setRouteError(false);
    setLocationError(null);
    setExampleMode(mode);
    setLoading(false);
    setData(pack.response);
    setDepartureTime(pack.departureTime);
    setWeatherLabel(pack.weatherLabel);
    setSelectedId(pack.response.routes[0]?.id ?? null);
    setTimelineTowns([]);
    setRatings(new Map(Object.entries(pack.ratings)));
  }

  function cycleExample() {
    if (exampleMode === "boston") loadExample("outside");
    else loadExample("boston");
  }

  const selected = data?.routes.find((r) => r.id === selectedId) ?? null;
  const originName = selected?.start.name ?? lastPayload?.from ?? "Origin";
  const destName = selected?.end.name ?? lastPayload?.to ?? "Destination";

  // Drop stale towns when the selected route changes; timeline re-fills them.
  useEffect(() => {
    setTimelineTowns([]);
  }, [selectedId]);

  const ratingMap = useMemo(() => ratings, [ratings]);
  const selectedRating = selectedId ? ratings.get(selectedId) : undefined;
  const selectedCrash = crashHistoryFromState(selectedRating);
  const selectedStretches = useMemo<CrashHistoryStretch[]>(() => {
    if (selectedCrash?.status !== "ok") return [];
    return selectedCrash.stretches.slice(0, 3);
  }, [selectedCrash]);
  const ratingsLoading = selectedRating?.kind === "loading";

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

      {locationError ? (
        <div className="fr-routes-error" role="status">
          <div>
            <h2 className="fr-routes-error__title">Place not found</h2>
            <p className="fr-routes-error__body">{locationError}</p>
          </div>
        </div>
      ) : null}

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
            ref={stackRef}
            routes={data.routes}
            selectedId={selectedId}
            onSelect={setSelectedId}
            ratings={ratingMap}
            departureTime={departureTime}
            selectedCrashStretches={selectedStretches}
            onRetryDifficulty={() => {
              if (data) void loadDifficulty(data.routes, departureTime);
            }}
          />

          {selected ? (
            <div className="fr-route-details">
              <CrashyStretches
                crashHistory={selectedCrash}
                route={selected}
                timelineTowns={timelineTowns}
                loading={ratingsLoading}
                onFocusStretch={(stretch) => {
                  stackRef.current?.focusCrashStretch(stretch);
                }}
              />
              <TripWeatherTimeline
                route={selected}
                departureTime={departureTime}
                onTownsResolved={onTownsResolved}
              />
            </div>
          ) : null}
        </>
      ) : null}

      {!data && !loading && !routeError && !locationError ? (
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
