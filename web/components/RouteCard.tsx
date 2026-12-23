import type { Route } from "@/lib/types";
import type { DifficultyDisplayState } from "@/lib/difficulty";
import { StarRating } from "@/components/difficulty/StarRating";
import { formatDistance, formatDurationMinutes } from "@/lib/ui/distance";
import { STRINGS } from "@/lib/ui/tokens";

export interface RouteCardProps {
  route: Route;
  selected?: boolean;
  onSelect?: () => void;
  difficulty?: DifficultyDisplayState;
  easiestDrive?: boolean;
}

export function RouteCard({
  route,
  selected,
  onSelect,
  difficulty = { kind: "loading" },
  easiestDrive = false,
}: RouteCardProps) {
  return (
    <button
      onClick={onSelect}
      className={`fr-route-col ${selected ? "fr-route-col--selected" : ""}`}
      style={{ width: "100%", textAlign: "left", cursor: "pointer" }}
      type="button"
      aria-pressed={selected}
    >
      {easiestDrive ? (
        <span className="fr-easiest">{STRINGS["difficulty.easiestDrive"]}</span>
      ) : null}
      <h3 className="fr-route-col__name">{route.name}</h3>
      <div className="fr-route-col__time tabular-nums">
        {formatDurationMinutes(route.estimatedDuration)}
      </div>
      <div className="fr-route-col__meta">
        <span className="tabular-nums">{formatDistance(route.totalDistance)}</span>
        <span>{route.segments.length} segments</span>
      </div>
      <hr className="fr-route-col__rule" />
      <div className="fr-route-col__diff-label">
        {STRINGS["difficulty.label"].toUpperCase()}
      </div>
      <StarRating state={difficulty} size="compact" />
    </button>
  );
}
