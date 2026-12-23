"use client";

import { useId, useMemo } from "react";
import type { CrashHistory, CrashHistoryStretch } from "@/lib/difficulty";
import {
  extentLine,
  labelCrashyStretch,
  townsFromTimelinePlaces,
  type TimelineTown,
} from "@/lib/crashyStretches/labels";
import { crashyVisibility } from "@/lib/crashyStretches/visibility";
import type { Route } from "@/lib/types";
import { STRINGS } from "@/lib/ui/tokens";
import {
  stepsFromRouteSegments,
  type RouteStep,
} from "@/lib/tripWeather/roadAtDistance";

export interface CrashyStretchesProps {
  crashHistory: CrashHistory | null | undefined;
  route: Route;
  /** Towns from the trip-weather timeline for road/town matching. */
  timelineTowns?: TimelineTown[];
  loading?: boolean;
  onFocusStretch?: (stretch: CrashHistoryStretch, index: number) => void;
}

function routeSteps(route: Route): RouteStep[] {
  if (route.steps && route.steps.length > 0) return route.steps;
  return stepsFromRouteSegments(route);
}

export function CrashyStretches({
  crashHistory,
  route,
  timelineTowns,
  loading = false,
  onFocusStretch,
}: CrashyStretchesProps) {
  const headingId = useId();
  const visibility = crashyVisibility(crashHistory, { loading });
  const steps = useMemo(() => routeSteps(route), [route]);
  const towns = timelineTowns ?? [];

  if (visibility.mode === "hidden") return null;

  if (visibility.mode === "nhNoteOnly") {
    return (
      <section
        className="fr-crashy fr-crashy--nh-only"
        aria-label={STRINGS["crashyStretches.nhOnly.a11yLabel"]}
      >
        <p className="fr-crashy__note">{STRINGS["crashyStretches.nhNote"]}</p>
      </section>
    );
  }

  const stretches = visibility.history.stretches.slice(0, 3);

  return (
    <section className="fr-crashy" aria-labelledby={headingId}>
      <h2 id={headingId} className="fr-crashy__title">
        {STRINGS["crashyStretches.title"]}
      </h2>
      <p className="fr-crashy__subhead">{STRINGS["crashyStretches.subhead"]}</p>
      <ul className="fr-crashy__list">
        {stretches.map((stretch, index) => {
          const location = labelCrashyStretch(stretch, {
            steps,
            routeName: route.name,
            towns,
          });
          const extent = extentLine(stretch);
          const length = stretch.length_mi.toFixed(
            stretch.length_mi >= 10 ? 0 : 1,
          );
          const distance = stretch.start_distance_mi.toFixed(
            stretch.start_distance_mi >= 10 ? 0 : 1,
          );
          const a11y = STRINGS["crashyStretches.item.a11y"]
            .replace("{location}", location)
            .replace("{length}", length)
            .replace("{distance}", distance);

          return (
            <li key={`${stretch.start_distance_m}-${stretch.end_distance_m}-${index}`}>
              <button
                type="button"
                className="fr-crashy__item"
                aria-label={a11y}
                onClick={() => onFocusStretch?.(stretch, index)}
              >
                <span className="fr-crashy__marker" aria-hidden />
                <span className="fr-crashy__item-body">
                  <span className="fr-crashy__item-title">{location}</span>
                  <span className="fr-crashy__item-extent">{extent}</span>
                </span>
              </button>
            </li>
          );
        })}
      </ul>
      {visibility.showNhNote ? (
        <p className="fr-crashy__note">{STRINGS["crashyStretches.nhNote"]}</p>
      ) : null}
      {visibility.showOutsideNeNote ? (
        <p className="fr-crashy__note">
          {STRINGS["crashyStretches.outsideNeNote"]}
        </p>
      ) : null}
    </section>
  );
}

/** Helper for parents that already have timeline stops. */
export function townsFromStops(
  stops: Array<{ distanceM: number; place: string; kind: string }>,
): TimelineTown[] {
  return townsFromTimelinePlaces(stops);
}
