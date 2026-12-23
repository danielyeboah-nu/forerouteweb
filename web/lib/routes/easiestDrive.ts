import type { DifficultyDisplayState } from "@/lib/difficulty";
import { EASIEST_DRIVE } from "@/lib/ui/tokens";

/**
 * Mark every tied highest-rated route when ≥ minRatedRoutes are rated and
 * maxStars > minStars (all-equal ties mark none — matches iOS eed0686).
 */
export function easiestDriveIds(
  ratings: ReadonlyMap<string, DifficultyDisplayState>,
): Set<string> {
  let maxStars = -Infinity;
  let minStars = Infinity;
  const rated: string[] = [];

  for (const [id, state] of ratings) {
    if (state.kind !== "rated") continue;
    rated.push(id);
    if (state.stars > maxStars) maxStars = state.stars;
    if (state.stars < minStars) minStars = state.stars;
  }

  const out = new Set<string>();
  if (rated.length < EASIEST_DRIVE.minRatedRoutes) return out;
  if (!(maxStars > minStars)) return out;

  for (const id of rated) {
    const state = ratings.get(id);
    if (state?.kind === "rated" && state.stars === maxStars) out.add(id);
  }
  return out;
}
