import { STRINGS } from "@/lib/ui/tokens";

/** Known factor codes → copy. Unknown codes are dropped silently. */
export const DIFFICULTY_FACTOR_CODES = [
  "clear_dry",
  "light_traffic",
  "rain",
  "heavy_rain",
  "snow_or_ice",
  "low_visibility",
  "rush_hour",
  "night_driving",
  "divided_highway",
  "busy_arterials",
  "quiet_local_roads",
  "high_crash_history",
  "low_crash_history",
] as const;

export type DifficultyFactorCode = (typeof DIFFICULTY_FACTOR_CODES)[number];

const FACTOR_LABELS = STRINGS["difficulty.factor"] as Record<
  DifficultyFactorCode,
  string
>;

/** Proper-noun-like labels keep their capital when used as the second factor. */
const PROPER_NOUN_SECOND = new Set<string>([
  // Reserved for future proper-noun factor labels (none in v1 copy).
]);

function labelForCode(code: string): string | null {
  // Object.hasOwn ignores inherited keys like "__proto__" / "constructor".
  if (!Object.hasOwn(FACTOR_LABELS, code)) return null;
  return FACTOR_LABELS[code as DifficultyFactorCode] ?? null;
}

function lowerSecond(label: string): string {
  if (!label) return label;
  if (PROPER_NOUN_SECOND.has(label)) return label;
  return label.charAt(0).toLowerCase() + label.slice(1);
}

/**
 * Maps 1–2 factor codes to visible copy.
 * Returns null when factors are absent, empty, or all unknown (hide completely).
 * Format: one factor "{Factor 1}"; two "{Factor 1}, {factor 2}".
 */
export function formatDifficultyFactors(
  factors: readonly string[] | null | undefined,
): string | null {
  if (!factors || factors.length === 0) return null;

  const labels: string[] = [];
  for (const code of factors) {
    const label = labelForCode(code);
    if (label) labels.push(label);
    if (labels.length === 2) break;
  }
  if (labels.length === 0) return null;
  if (labels.length === 1) return labels[0];
  return `${labels[0]}, ${lowerSecond(labels[1])}`;
}

/** Each approved factor label is ≤32 characters (contract for compact UI). */
export function maxFactorLabelLength(): number {
  return Math.max(...Object.values(FACTOR_LABELS).map((s) => s.length));
}
