import { STAR_GLYPH } from "@/lib/ui/tokens";

export type StarFill = "full" | "half" | "empty";

interface StarGlyphProps {
  fill: StarFill;
  size: number;
  className?: string;
}

/** Neutral-ink star matching tokens.starRating.glyph (no clipPath ids). */
export function StarGlyph({ fill, size, className }: StarGlyphProps) {
  const stroke = STAR_GLYPH.strokeWidth;
  return (
    <svg
      width={size}
      height={size}
      viewBox={`0 0 ${STAR_GLYPH.viewBox} ${STAR_GLYPH.viewBox}`}
      aria-hidden="true"
      className={className}
      style={{ display: "block", flexShrink: 0 }}
    >
      {fill === "full" ? (
        <path
          d={STAR_GLYPH.path}
          fill="currentColor"
          stroke="currentColor"
          strokeWidth={stroke}
          strokeLinejoin="round"
        />
      ) : null}
      {fill === "half" ? (
        <>
          <path
            d={STAR_GLYPH.path}
            fill="none"
            stroke="currentColor"
            strokeWidth={stroke}
            strokeLinejoin="round"
          />
          <path d={STAR_GLYPH.halfPath} fill="currentColor" stroke="none" />
        </>
      ) : null}
      {fill === "empty" ? (
        <path
          d={STAR_GLYPH.path}
          fill="none"
          stroke="currentColor"
          strokeWidth={stroke}
          strokeLinejoin="round"
          className="fr-star-empty"
        />
      ) : null}
    </svg>
  );
}

export function glyphForPosition(stars: number, position: 1 | 2 | 3 | 4 | 5): StarFill {
  if (stars >= position) return "full";
  if (stars === position - 0.5) return "half";
  return "empty";
}
