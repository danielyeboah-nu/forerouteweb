import type { CrashHistoryStretch } from "@/lib/difficulty";
import { STRINGS } from "@/lib/ui/tokens";

/** True when amber stretch overlays would be drawn on the selected route. */
export function crashLegendVisible(
  stretches: readonly CrashHistoryStretch[] | null | undefined,
): boolean {
  if (!stretches || stretches.length === 0) return false;
  return stretches.some((s) => s.geometry.length >= 2);
}

/** Map overlay key for crashy-stretch highlights (aria-hidden with the map). */
export function CrashStretchMapLegend({
  stretches,
}: {
  stretches: readonly CrashHistoryStretch[] | null | undefined;
}) {
  if (!crashLegendVisible(stretches)) return null;
  return (
    <div className="fr-map-crash-legend" data-testid="crashy-stretch-legend">
      <span className="fr-map-crash-legend__swatch" aria-hidden />
      <span>{STRINGS["crashyStretches.legend"]}</span>
    </div>
  );
}
