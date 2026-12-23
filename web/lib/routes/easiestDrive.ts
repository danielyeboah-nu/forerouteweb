import type { DifficultyDisplayState } from "@/lib/difficulty";
import { EASIEST_DRIVE } from "@/lib/ui/tokens";

/** Mark every tied highest-rated route when ≥ minRatedRoutes are rated. */
export function easiestDriveIds(
  ratings: ReadonlyMap<string, DifficultyDisplayState>,
): Set<string> {
  let best = -Infinity;
  const rated: string[] = [];

  for (const [id, state] of ratings) {
    if (state.kind !== "rated") continue;
    rated.push(id);
    if (state.stars > best) best = state.stars;
  }

  const out = new Set<string>();
  if (rated.length < EASIEST_DRIVE.minRatedRoutes) return out;

  for (const id of rated) {
    const state = ratings.get(id);
    if (state?.kind === "rated" && state.stars === best) out.add(id);
  }
  return out;
}
