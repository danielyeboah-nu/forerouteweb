import type { DifficultyDisplayState } from "@/lib/difficulty";
import { formatDifficultyFactors } from "@/lib/difficulty/factors";
import { STRINGS } from "@/lib/ui/tokens";

export type WhyThisRatingSize = "compact" | "regular";

interface WhyThisRatingProps {
  state: DifficultyDisplayState;
  size?: WhyThisRatingSize;
  className?: string;
}

/**
 * Compact "why this rating" line under stars.
 * Hidden entirely when loading, notEnoughData, or no mappable factors.
 */
export function WhyThisRating({
  state,
  size = "compact",
  className = "",
}: WhyThisRatingProps) {
  if (state.kind !== "rated") return null;

  const text = formatDifficultyFactors(state.factors);
  if (!text) return null;

  const prefix = STRINGS["difficulty.why.a11yPrefix"];
  const sizeClass =
    size === "regular" ? "fr-why-rating--regular" : "fr-why-rating--compact";

  return (
    <p
      className={`fr-why-rating ${sizeClass} ${className}`.trim()}
      title={text}
    >
      <span className="sr-only">{prefix}</span>
      <span className="fr-why-rating__text">{text}</span>
    </p>
  );
}
