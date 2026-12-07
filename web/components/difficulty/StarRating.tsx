import type { DifficultyReason } from "@/lib/difficulty";

interface StarRatingProps {
  stars: number | null;
  reason: DifficultyReason;
  className?: string;
}

/**
 * Single reusable difficulty display for list + detail.
 * Renders whole-route stars or "Not enough data" — no scoring logic here.
 */
export function StarRating({ stars, reason, className }: StarRatingProps) {
  if (reason !== "ok" || stars === null) {
    return (
      <span className={className} data-difficulty-reason={reason}>
        Not enough data
      </span>
    );
  }

  return (
    <span className={className} data-difficulty-stars={stars} aria-label={`${stars} of 5 difficulty`}>
      {stars} / 5
    </span>
  );
}
