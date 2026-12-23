import type { DifficultyStars } from "./contract";
import { STAR_LEVELS } from "@/lib/ui/tokens";

/** Exact FR-9 half-star enum — never round toward a neighbour. */
export function isDifficultyStars(value: unknown): value is DifficultyStars {
  return (
    typeof value === "number" &&
    Number.isFinite(value) &&
    (STAR_LEVELS as readonly number[]).includes(value)
  );
}

export function displayStarsText(stars: DifficultyStars): string {
  return stars.toFixed(1);
}

/** Spoken numeral drops trailing .0 (matches PR #10 / FR-17 a11y table). */
export function a11yStarsText(stars: DifficultyStars): string {
  return Number.isInteger(stars) ? String(stars) : String(stars);
}
