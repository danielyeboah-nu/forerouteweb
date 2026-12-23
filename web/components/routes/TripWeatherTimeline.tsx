"use client";

import { useEffect, useMemo, useState } from "react";
import type { Route } from "@/lib/types";
import { formatDepartureClock } from "@/lib/ui/distance";
import { STRINGS } from "@/lib/ui/tokens";
import {
  townsFromTimelinePlaces,
  type TimelineTown,
} from "@/lib/crashyStretches/labels";
import {
  buildTripWeatherStops,
  midRouteSamplePoints,
  type TimelineStop,
} from "@/lib/tripWeather/buildStops";
import {
  derivePrecip,
  deriveSurface,
  formatTempF,
  isAfterDark,
} from "@/lib/tripWeather/conditions";
import { fetchStopForecast } from "@/lib/tripWeather/openMeteo";
import { reverseGeocodeTown } from "@/lib/tripWeather/reverseGeocodeCache";
import { routeStepsFor } from "@/lib/tripWeather/roadAtDistance";

export interface TripWeatherTimelineProps {
  route: Route;
  departureTime: string;
  /** Emits resolved timeline towns for crashy-stretch road/town labels. */
  onTownsResolved?: (towns: TimelineTown[]) => void;
}

type StopWeather =
  | { status: "loading" }
  | { status: "unavailable" }
  | {
      status: "ok";
      tempLabel: string;
      precipLabel: string;
      surfaceLabel: string;
      afterDark: boolean;
      precipKind: string;
    };

function viaLabel(routeName: string): string {
  const cleaned = routeName.replace(/^via\s+/i, "").trim();
  return STRINGS["tripWeather.via"].replace("{route}", cleaned || routeName);
}

export function TripWeatherTimeline({
  route,
  departureTime,
  onTownsResolved,
}: TripWeatherTimelineProps) {
  const [stops, setStops] = useState<TimelineStop[] | null>(null);
  const [weatherByIdx, setWeatherByIdx] = useState<StopWeather[]>([]);
  const [routeUnavailable, setRouteUnavailable] = useState(false);
  const [currentOnly, setCurrentOnly] = useState(false);

  const steps = useMemo(() => routeStepsFor(route), [route]);

  useEffect(() => {
    const ac = new AbortController();
    let cancelled = false;

    async function run() {
      setStops(null);
      setWeatherByIdx([]);
      setRouteUnavailable(false);
      onTownsResolved?.([]);

      const token = process.env.NEXT_PUBLIC_MAPBOX_TOKEN;
      const samples = midRouteSamplePoints(route);
      const midResolved = await Promise.all(
        samples.map(async (s) => {
          const place = await reverseGeocodeTown(s.lng, s.lat, token, {
            signal: ac.signal,
          });
          return { ...s, place };
        }),
      );
      if (cancelled) return;

      const built = buildTripWeatherStops({
        route,
        departureTime,
        midResolved,
        steps,
      });
      setStops(built);
      onTownsResolved?.(townsFromTimelinePlaces(built));
      setWeatherByIdx(built.map(() => ({ status: "loading" })));

      const dep = new Date(departureTime);
      const results = await Promise.all(
        built.map(async (stop) => {
          const arrival = new Date(dep.getTime() + stop.etaOffsetSec * 1000);
          const forecast = await fetchStopForecast(stop.lat, stop.lng, arrival, {
            signal: ac.signal,
          });
          if (forecast.unavailable || !forecast.sample) {
            return { status: "unavailable" as const };
          }
          const precip = derivePrecip(forecast.sample);
          const surface = deriveSurface(precip.kind, forecast.sample.tempF);
          const afterDark = isAfterDark(
            arrival,
            forecast.sunrise,
            forecast.sunset,
          );
          return {
            status: "ok" as const,
            tempLabel: formatTempF(forecast.sample.tempF),
            precipLabel: precip.label,
            surfaceLabel: surface.label,
            afterDark,
            precipKind: precip.kind,
          };
        }),
      );
      if (cancelled) return;

      const allBad = results.every((r) => r.status === "unavailable");
      setRouteUnavailable(allBad);
      setWeatherByIdx(results);
      const now = Date.now();
      setCurrentOnly(
        !allBad &&
          results.every((r) => r.status === "ok") &&
          Math.abs(dep.getTime() - now) < 90 * 60_000,
      );
    }

    void run();
    return () => {
      cancelled = true;
      ac.abort();
    };
    // onTownsResolved is intentionally omitted — parents pass stable callbacks.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [route, departureTime, steps]);

  const loading = stops === null;
  const summaryNone =
    !loading &&
    !routeUnavailable &&
    weatherByIdx.length > 0 &&
    weatherByIdx.every(
      (w) => w.status === "ok" && w.precipKind === "none",
    );

  const subtitle = currentOnly
    ? STRINGS["tripWeather.subtitle.current"].replace(
        "{time}",
        formatDepartureClock(departureTime),
      )
    : STRINGS["tripWeather.subtitle"];

  return (
    <section
      className="fr-trip-weather"
      aria-busy={loading}
      aria-label={STRINGS["tripWeather.title"]}
    >
      <header className="fr-trip-weather__header">
        <h2 className="fr-trip-weather__title">{STRINGS["tripWeather.title"]}</h2>
        <span className="fr-trip-weather__via">{viaLabel(route.name)}</span>
      </header>
      <p className="fr-trip-weather__subtitle">{subtitle}</p>
      {routeUnavailable && !loading ? (
        <p className="fr-trip-weather__unavailable" role="status">
          {STRINGS["tripWeather.unavailable.route"]}
        </p>
      ) : null}
      {summaryNone ? (
        <p className="fr-trip-weather__summary">
          {STRINGS["tripWeather.summary.none"]}
        </p>
      ) : null}

      {loading ? (
        <ol
          className="fr-trip-weather__list"
          aria-label={STRINGS["tripWeather.loading.a11y"]}
        >
          {Array.from({ length: 3 }).map((_, i) => (
            <li key={i} className="fr-trip-weather__row fr-trip-weather__row--skeleton">
              <div className="fr-trip-weather__rail" aria-hidden>
                <span className="fr-trip-weather__dot fr-trip-weather__dot--mid" />
                {i < 2 ? <span className="fr-trip-weather__line" /> : null}
              </div>
              <div className="fr-trip-weather__body">
                <span className="fr-skel fr-skel--place" />
                <span className="fr-skel fr-skel--meta" />
              </div>
            </li>
          ))}
        </ol>
      ) : (
        <ol className="fr-trip-weather__list">
          {(stops ?? []).map((stop, i) => {
            const weather = routeUnavailable
              ? ({ status: "unavailable" } as const)
              : (weatherByIdx[i] ?? { status: "loading" as const });
            const isLast = i === (stops?.length ?? 0) - 1;
            const dotClass =
              stop.kind === "origin"
                ? "fr-trip-weather__dot fr-trip-weather__dot--start"
                : stop.kind === "destination"
                  ? "fr-trip-weather__dot fr-trip-weather__dot--end"
                  : "fr-trip-weather__dot fr-trip-weather__dot--mid";

            return (
              <li key={`${stop.place}-${i}`} className="fr-trip-weather__row">
                <div className="fr-trip-weather__rail" aria-hidden>
                  <span className={dotClass} />
                  {!isLast ? <span className="fr-trip-weather__line" /> : null}
                </div>
                <div className="fr-trip-weather__body">
                  <div className="fr-trip-weather__place-row">
                    <span className="fr-trip-weather__place">{stop.place}</span>
                    <span className="fr-trip-weather__time tabular-nums">
                      {stop.arrivalLabel}
                    </span>
                  </div>
                  {!routeUnavailable ? (
                    <StopWeatherLine weather={weather} road={stop.road} />
                  ) : stop.road ? (
                    <div className="fr-trip-weather__meta">
                      <span className="fr-trip-weather__road">{stop.road}</span>
                    </div>
                  ) : null}
                </div>
              </li>
            );
          })}
        </ol>
      )}

      {!loading && !routeUnavailable ? (
        <p className="fr-trip-weather__footnote">
          {STRINGS["tripWeather.footnote"]}
        </p>
      ) : null}
    </section>
  );
}

function StopWeatherLine({
  weather,
  road,
}: {
  weather: StopWeather;
  road: string | null;
}) {
  if (weather.status === "loading") {
    return <span className="fr-skel fr-skel--meta" aria-hidden />;
  }
  if (weather.status === "unavailable") {
    return (
      <span className="fr-trip-weather__meta">
        {STRINGS["tripWeather.unavailable.stop"]}
      </span>
    );
  }

  const parts = [
    weather.tempLabel,
    weather.precipLabel,
    weather.surfaceLabel,
  ];
  if (weather.afterDark) parts.push(STRINGS["tripWeather.afterDark"]);
  return (
    <div className="fr-trip-weather__meta">
      {road ? <span className="fr-trip-weather__road">{road}</span> : null}
      <span>{parts.join(", ")}</span>
    </div>
  );
}
