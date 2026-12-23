import type { Route, WeatherCondition } from "@/lib/types";
import type { DifficultyDisplayState } from "@/lib/difficulty";
import { StarRating } from "@/components/difficulty/StarRating";
import {
  formatArrivalTime,
  formatDepartureClock,
  formatDistance,
  formatDurationMinutes,
} from "@/lib/ui/distance";
import { PRECIPITATION_LABEL, ROAD_TYPE_LABEL } from "@/lib/labels";
import { STRINGS } from "@/lib/ui/tokens";
import {
  DropIcon,
  EyeIcon,
  PrecipitationIcon,
  RulerIcon,
  ThermometerIcon,
  WindIcon,
} from "./icons";

export interface RouteDetailProps {
  route: Route;
  difficulty?: DifficultyDisplayState;
  departureTime?: string;
  easiestDrive?: boolean;
  onRetryDifficulty?: () => void;
}

function WeatherConditions({ c }: { c: WeatherCondition }) {
  return (
    <div
      style={{
        borderRadius: 12,
        border: "1px solid var(--fr-border-hairline)",
        background: "var(--fr-surface-card)",
        padding: 12,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <PrecipitationIcon type={c.precipitationType} width={28} height={28} />
        <div>
          <div style={{ fontWeight: 600 }}>
            {PRECIPITATION_LABEL[c.precipitationType]}
          </div>
          <div
            style={{
              fontSize: 12,
              color: "var(--fr-text-secondary)",
              display: "flex",
              alignItems: "center",
              gap: 4,
            }}
          >
            <ThermometerIcon width={12} height={12} />
            {Math.round((c.temperature * 9) / 5 + 32)}°F
          </div>
        </div>
      </div>
      <div
        style={{
          marginTop: 12,
          display: "grid",
          gridTemplateColumns: "repeat(3, 1fr)",
          gap: 8,
          fontSize: 12,
        }}
      >
        <span>
          <WindIcon width={12} height={12} /> {c.windSpeed.toFixed(0)} km/h
        </span>
        <span>
          <EyeIcon width={12} height={12} /> {c.visibility.toFixed(1)} km
        </span>
        <span>
          <DropIcon width={12} height={12} />{" "}
          {c.precipitationIntensity.toFixed(1)} mm/h
        </span>
      </div>
    </div>
  );
}

export function RouteDetail({
  route,
  difficulty = { kind: "loading" },
  departureTime,
  easiestDrive = false,
  onRetryDifficulty,
}: RouteDetailProps) {
  const dep = departureTime ?? new Date().toISOString();

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div>
        {easiestDrive ? (
          <div className="fr-easiest">{STRINGS["difficulty.easiestDrive"]}</div>
        ) : null}
        <h2 style={{ margin: "4px 0", fontSize: "1.25rem", fontWeight: 700 }}>
          {route.name}
        </h2>
        <p style={{ margin: 0, color: "var(--fr-text-secondary)", fontSize: 14 }}>
          {route.start.name ?? "Origin"} → {route.end.name ?? "Destination"}
        </p>
        <div
          style={{
            marginTop: 8,
            display: "flex",
            flexWrap: "wrap",
            gap: 12,
            fontSize: 14,
          }}
        >
          <span className="tabular-nums">{formatDistance(route.totalDistance)}</span>
          <span className="tabular-nums">
            {formatDurationMinutes(route.estimatedDuration)}
          </span>
          <span>
            arrives{" "}
            <span className="tabular-nums">
              {formatArrivalTime(dep, route.estimatedDuration)}
            </span>
          </span>
        </div>
      </div>

      <section
        style={{
          borderRadius: 12,
          border: "1px solid var(--fr-border-hairline)",
          background: "var(--fr-surface-panel)",
          padding: 16,
        }}
      >
        <div className="fr-route-col__diff-label">
          {STRINGS["difficulty.label"].toUpperCase()}
        </div>
        <StarRating
          state={difficulty}
          size="regular"
          onRetry={
            difficulty.kind === "notEnoughData" && difficulty.hint === "tryAgain"
              ? onRetryDifficulty
              : undefined
          }
        />
        <p className="fr-route-col__departure">
          {STRINGS["difficulty.scale.short"]}
          {" · "}
          {STRINGS["difficulty.departureLine"].replace(
            "{time}",
            formatDepartureClock(dep),
          )}
        </p>
      </section>

      {route.segments.length > 0 ? (
        <section>
          <h3
            style={{
              fontSize: 12,
              letterSpacing: "0.06em",
              color: "var(--fr-text-tertiary)",
              textTransform: "uppercase",
              marginBottom: 8,
            }}
          >
            {STRINGS["weather.label"]} along this route
          </h3>
          <div
            style={{
              display: "grid",
              gap: 8,
              gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
            }}
          >
            {route.segments.map((s) => (
              <WeatherConditions key={`w-${s.id}`} c={s.conditions} />
            ))}
          </div>
        </section>
      ) : null}

      <section>
        <h3
          style={{
            fontSize: 12,
            letterSpacing: "0.06em",
            color: "var(--fr-text-tertiary)",
            textTransform: "uppercase",
            marginBottom: 8,
          }}
        >
          Route breakdown
        </h3>
        <ul style={{ listStyle: "none", margin: 0, padding: 0, display: "grid", gap: 8 }}>
          {route.segments.map((s, i) => (
            <li
              key={s.id}
              style={{
                borderRadius: 10,
                border: "1px solid var(--fr-border-hairline)",
                background: "var(--fr-surface-card)",
                padding: 12,
                fontSize: 14,
              }}
            >
              <div style={{ fontWeight: 600 }}>
                Segment {i + 1} · {ROAD_TYPE_LABEL[s.roadType]}
              </div>
              <div
                style={{
                  marginTop: 4,
                  color: "var(--fr-text-secondary)",
                  fontSize: 12,
                  display: "flex",
                  gap: 12,
                }}
              >
                <span className="tabular-nums">
                  <RulerIcon width={12} height={12} /> {formatDistance(s.distance)}
                </span>
                <span>
                  {PRECIPITATION_LABEL[s.conditions.precipitationType]}
                </span>
              </div>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
