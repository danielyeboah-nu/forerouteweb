"use client";

import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  forwardRef,
  useImperativeHandle,
} from "react";
import dynamic from "next/dynamic";
import { StarRating } from "@/components/difficulty/StarRating";
import { WhyThisRating } from "@/components/difficulty/WhyThisRating";
import type {
  CrashHistoryStretch,
  DifficultyDisplayState,
} from "@/lib/difficulty";
import { easiestDriveIds } from "@/lib/routes/easiestDrive";
import type { Route } from "@/lib/types";
import {
  formatArrivalTime,
  formatDepartureClock,
  formatDistance,
  formatDurationMinutes,
} from "@/lib/ui/distance";
import { DRIVE_STACK, STRINGS } from "@/lib/ui/tokens";
import { DifficultyScaleLine } from "./DifficultyLegend";
import type { RouteMapBandHandle } from "./RouteMapBand";

const RouteMapBand = dynamic(
  () => import("./RouteMapBand").then((m) => m.RouteMapBand),
  { ssr: false },
);

export interface DriveStackBandProps {
  routes: Route[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  ratings: ReadonlyMap<string, DifficultyDisplayState>;
  departureTime: string;
  onRetryDifficulty?: () => void;
  /** Crashy-stretch geometries for the selected route map overlay. */
  selectedCrashStretches?: CrashHistoryStretch[];
}

export interface DriveStackBandHandle {
  focusCrashStretch: (stretch: CrashHistoryStretch) => void;
}

function counterLabel(n: number, total: number): string {
  return STRINGS["routes.counter"]
    .replace("{n}", String(n))
    .replace("{total}", String(total));
}

export const DriveStackBand = forwardRef<
  DriveStackBandHandle,
  DriveStackBandProps
>(function DriveStackBand(
  {
    routes,
    selectedId,
    onSelect,
    ratings,
    departureTime,
    onRetryDifficulty,
    selectedCrashStretches = [],
  },
  ref,
) {
  const easiest = useMemo(() => easiestDriveIds(ratings), [ratings]);
  const listRef = useRef<HTMLOListElement>(null);
  const mapRef = useRef<RouteMapBandHandle | null>(null);

  useImperativeHandle(ref, () => ({
    focusCrashStretch(stretch: CrashHistoryStretch) {
      mapRef.current?.focusStretch(stretch);
    },
  }));

  const selectedIndex = Math.max(
    0,
    routes.findIndex((r) => r.id === selectedId),
  );

  const focusColumn = useCallback((index: number) => {
    const el = listRef.current?.querySelectorAll<HTMLElement>("[data-route-col]")[
      index
    ];
    el?.focus();
  }, []);

  useEffect(() => {
    const el = listRef.current?.querySelector<HTMLElement>(
      `[data-route-id="${selectedId}"]`,
    );
    el?.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" });
  }, [selectedId]);

  function onKeyDown(e: React.KeyboardEvent) {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    const next =
      e.key === "ArrowRight"
        ? Math.min(routes.length - 1, selectedIndex + 1)
        : Math.max(0, selectedIndex - 1);
    onSelect(routes[next].id);
    focusColumn(next);
  }

  return (
    <ol
      ref={listRef}
      className="fr-drive-stack"
      aria-label="Routes, by time"
      onKeyDown={onKeyDown}
    >
      {routes.map((route, index) => {
        const selected = route.id === selectedId;
        const rating = ratings.get(route.id) ?? { kind: "loading" as const };
        const isEasiest = easiest.has(route.id);
        const size = selected ? "regular" : "compact";

        return (
          <li
            key={route.id}
            data-route-col
            data-route-id={route.id}
            className={`fr-route-col ${selected ? "fr-route-col--selected" : ""}`}
            aria-current={selected ? "true" : undefined}
            tabIndex={selected ? 0 : -1}
            style={
              selected
                ? {
                    flexBasis: DRIVE_STACK.web.band.selectedColumnWidth,
                    maxWidth: DRIVE_STACK.web.band.selectedColumnWidth,
                  }
                : undefined
            }
          >
            {selected ? (
              <div className="fr-route-col__map">
                <RouteMapBand
                  handleRef={mapRef}
                  route={route}
                  crashStretches={selectedCrashStretches}
                />
              </div>
            ) : null}

            <div className="fr-route-col__top">
              {isEasiest ? (
                <span className="fr-easiest">{STRINGS["difficulty.easiestDrive"]}</span>
              ) : (
                <span className="fr-easiest fr-easiest--spacer" aria-hidden>
                  &nbsp;
                </span>
              )}
              <span className="fr-route-col__counter">
                {counterLabel(index + 1, routes.length).toUpperCase()}
              </span>
            </div>

            <h3 className="fr-route-col__name">{route.name}</h3>
            <div className="fr-route-col__time tabular-nums">
              {formatDurationMinutes(route.estimatedDuration)}
            </div>
            <div className="fr-route-col__meta">
              <span className="tabular-nums">{formatDistance(route.totalDistance)}</span>
              <span aria-hidden>·</span>
              <span>
                arrives{" "}
                <span className="tabular-nums">
                  {formatArrivalTime(departureTime, route.estimatedDuration)}
                </span>
              </span>
            </div>

            <hr className="fr-route-col__rule" />

            <div className="fr-route-col__diff-label">
              {STRINGS["difficulty.label"].toUpperCase()}
            </div>
            <StarRating
              state={rating}
              size={size}
              onRetry={
                selected && rating.kind === "notEnoughData" && rating.hint === "tryAgain"
                  ? onRetryDifficulty
                  : undefined
              }
            />
            <WhyThisRating state={rating} size={size === "regular" ? "regular" : "compact"} />

            {selected ? (
              <>
                <p className="fr-route-col__departure">
                  {STRINGS["difficulty.scale.short"]}
                  {" · "}
                  {STRINGS["difficulty.departureLine"].replace(
                    "{time}",
                    formatDepartureClock(departureTime),
                  )}
                </p>
                <button type="button" className="fr-btn-filled fr-route-col__go">
                  {STRINGS["routes.go"]}
                </button>
              </>
            ) : (
              <button
                type="button"
                className="fr-link-btn fr-route-col__show"
                aria-pressed={false}
                onClick={() => onSelect(route.id)}
              >
                Show this route
              </button>
            )}
          </li>
        );
      })}
      <span className="sr-only">
        <DifficultyScaleLine />
      </span>
    </ol>
  );
});
