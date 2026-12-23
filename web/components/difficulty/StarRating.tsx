"use client";

import type { DifficultyDisplayState } from "@/lib/difficulty";
import { a11yStarsText, displayStarsText } from "@/lib/difficulty/stars";
import {
  STAR_MOTION,
  STAR_RATING_SIZE,
  STAR_SKELETON,
  STRINGS,
} from "@/lib/ui/tokens";
import { StarGlyph, glyphForPosition } from "./StarGlyph";

export type StarRatingSize = "compact" | "regular";

interface StarRatingProps {
  state: DifficultyDisplayState;
  size?: StarRatingSize;
  className?: string;
  /** Show Try again control (selected column, tryAgain hint only). */
  onRetry?: () => void;
}

export function StarRating({
  state,
  size = "compact",
  className,
  onRetry,
}: StarRatingProps) {
  const sizing = STAR_RATING_SIZE[size];
  const skeleton = STAR_SKELETON[size];

  if (state.kind === "loading") {
    return (
      <span
        className={`fr-star-rating fr-star-rating--${size} ${className ?? ""}`}
        data-difficulty-state="loading"
        aria-label={STRINGS["difficulty.loading.a11y"]}
        style={{
          display: "inline-flex",
          alignItems: "center",
          gap: 6,
          minWidth: sizing.slotMinWidth,
          height: sizing.rowHeight,
        }}
      >
        <span
          aria-hidden
          style={{
            width: skeleton.starsBar.width,
            height: skeleton.starsBar.height,
            borderRadius: skeleton.starsBar.radius,
            background: "var(--fr-skeleton-strong, var(--fr-skeleton))",
          }}
        />
        <span
          aria-hidden
          style={{
            width: skeleton.valueBar.width,
            height: skeleton.valueBar.height,
            borderRadius: skeleton.valueBar.radius,
            background: "var(--fr-skeleton-strong, var(--fr-skeleton))",
          }}
        />
      </span>
    );
  }

  if (state.kind === "notEnoughData") {
    const hintKey =
      state.hint === "outsideCoverage"
        ? "difficulty.hint.outsideCoverage"
        : "difficulty.hint.tryAgain";
    const a11yKey =
      state.hint === "outsideCoverage"
        ? "difficulty.notEnoughData.a11y.outsideCoverage"
        : "difficulty.notEnoughData.a11y.tryAgain";
    return (
      <span
        className={`fr-star-rating fr-star-rating--${size} ${className ?? ""}`}
        data-difficulty-state="not-enough-data"
        data-difficulty-hint={state.hint}
        role="status"
        aria-label={STRINGS[a11yKey]}
        style={{
          display: "inline-flex",
          flexDirection: "column",
          gap: 2,
          minWidth: sizing.slotMinWidth,
          minHeight: sizing.nedBlockHeight,
        }}
      >
        <span
          style={{
            fontSize: sizing.messageFont.size,
            lineHeight: `${sizing.messageFont.lineHeight}px`,
            fontWeight: sizing.messageFont.weight,
            color: "var(--fr-text-secondary)",
          }}
        >
          {STRINGS["difficulty.notEnoughData"]}
        </span>
        <span
          style={{
            fontSize: sizing.hintFont.size,
            lineHeight: `${sizing.hintFont.lineHeight}px`,
            fontWeight: sizing.hintFont.weight,
            color: "var(--fr-text-tertiary)",
          }}
        >
          {STRINGS[hintKey]}
        </span>
        {state.hint === "tryAgain" && onRetry ? (
          <button
            type="button"
            className="fr-btn-outline"
            onClick={onRetry}
            style={{ marginTop: 8, alignSelf: "flex-start" }}
          >
            {STRINGS["difficulty.retry"]}
          </button>
        ) : null}
      </span>
    );
  }

  const stars = state.stars;
  const positions = [1, 2, 3, 4, 5] as const;
  const a11y = `Safety rating ${a11yStarsText(stars)} out of 5 (5 is safest)`;

  return (
    <span
      className={`fr-star-rating fr-star-rating--${size} fr-star-rating--reveal ${className ?? ""}`}
      data-difficulty-state="rated"
      data-difficulty-stars={stars}
      aria-label={a11y}
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: sizing.valueGap,
        minWidth: sizing.slotMinWidth,
        height: sizing.rowHeight,
        color: "var(--fr-star-filled)",
        animation: `fr-star-reveal ${STAR_MOTION.reveal.durationMs}ms ${STAR_MOTION.reveal.easing} both`,
      }}
    >
      <span
        aria-hidden
        style={{
          display: "inline-flex",
          alignItems: "center",
          gap: sizing.starGap,
        }}
      >
        {positions.map((pos) => {
          const fill = glyphForPosition(stars, pos);
          return (
            <span
              key={pos}
              style={{
                color:
                  fill === "empty" ? "var(--fr-star-empty)" : "var(--fr-star-filled)",
              }}
            >
              <StarGlyph fill={fill} size={sizing.star} />
            </span>
          );
        })}
      </span>
      <span
        aria-hidden
        style={{
          fontSize: sizing.valueFont.size,
          lineHeight: `${sizing.valueFont.lineHeight}px`,
          fontWeight: sizing.valueFont.weight,
          fontVariantNumeric: "tabular-nums",
          color: "var(--fr-text-primary)",
        }}
      >
        {displayStarsText(stars)}
      </span>
    </span>
  );
}
