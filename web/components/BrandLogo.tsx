import Image from "next/image";

const LOCKUP_ASPECT = 534.11 / 100;
const MARK_ASPECT = 54.1 / 51.2;
/** Brand guideline: lockup must be at least 20px tall; below that use the mark. */
const LOCKUP_MIN_HEIGHT = 20;

type BrandSurface = "light" | "dark";
type BrandMode = "lockup" | "mark" | "auto";

type BrandLogoProps = {
  /** Light lockup/mark for light surfaces; dark for dark surfaces. */
  surface?: BrandSurface;
  mode?: BrandMode;
  /** Rendered height in CSS pixels. */
  height?: number;
  className?: string;
  priority?: boolean;
};

export function BrandLogo({
  surface = "dark",
  mode = "auto",
  height = 28,
  className,
  priority = false,
}: BrandLogoProps) {
  const useMark =
    mode === "mark" || (mode === "auto" && height < LOCKUP_MIN_HEIGHT);
  const src = useMark
    ? `/brand/foreroute-mark-${surface}.svg`
    : `/brand/foreroute-lockup-${surface}.svg`;
  const aspect = useMark ? MARK_ASPECT : LOCKUP_ASPECT;
  const width = Math.round(height * aspect);
  // Clear space ≈ 1/4 of logo height on each side (brand guideline).
  const clear = Math.ceil(height / 4);

  return (
    <span
      className={className}
      style={{ padding: clear, display: "inline-flex", lineHeight: 0 }}
    >
      <Image
        src={src}
        alt="ForeRoute"
        width={width}
        height={height}
        priority={priority}
        unoptimized
      />
    </span>
  );
}
