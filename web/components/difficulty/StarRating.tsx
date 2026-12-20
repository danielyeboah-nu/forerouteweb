import type { DifficultyDisplayState } from "@/lib/difficulty";

interface StarRatingProps {
  state: DifficultyDisplayState;
  className?: string;
}

const HINT_COPY = {
  outsideCoverage: "Outside our coverage area",
  tryAgain: "Try again later",
} as const;

/** Renders difficulty display state only — no scoring, no server reason. */
export function StarRating({ state, className }: StarRatingProps) {
  if (state.kind === "loading") {
    return (
      <span className={className} data-difficulty-state="loading">
        Loading…
      </span>
    );
  }

  if (state.kind === "notEnoughData") {
    return (
      <span className={className} data-difficulty-state="not-enough-data" data-difficulty-hint={state.hint}>
        Not enough data — {HINT_COPY[state.hint]}
      </span>
    );
  }

  return (
    <span
      className={className}
      data-difficulty-state="rated"
      data-difficulty-stars={state.stars}
      aria-label={`Safety rating ${state.stars} out of 5 (5 is safest)`}
    >
      {state.stars} / 5
    </span>
  );
}
