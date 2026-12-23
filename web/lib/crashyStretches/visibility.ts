import type { CrashHistory, CrashHistoryOk } from "@/lib/difficulty";

export type CrashyVisibility =
  | { mode: "hidden" }
  | { mode: "nhNoteOnly" }
  | {
      mode: "list";
      history: CrashHistoryOk;
      showNhNote: boolean;
      showOutsideNeNote: boolean;
    };

/**
 * Visibility matrix for Crashy stretches (CS-2).
 * - Hide when absent, unavailable, loading context, wholly outside NE with no stretches,
 *   or covered with zero stretches and no uncovered_states.
 * - NH + 0 stretches → calm note only.
 * - Stretches present → list (≤3) with optional NH / outside-NE footnotes.
 */
export function crashyVisibility(
  crashHistory: CrashHistory | null | undefined,
  opts: { loading?: boolean } = {},
): CrashyVisibility {
  if (opts.loading) return { mode: "hidden" };
  if (!crashHistory) return { mode: "hidden" };
  if (crashHistory.status === "unavailable") return { mode: "hidden" };

  const history = crashHistory;
  const stretches = history.stretches ?? [];
  const uncovered = history.uncovered_states ?? [];
  const hasNh = uncovered.includes("NH");

  // Wholly outside New England with nothing to show.
  if (history.outside_new_england && stretches.length === 0) {
    return { mode: "hidden" };
  }

  if (stretches.length === 0) {
    if (hasNh) return { mode: "nhNoteOnly" };
    // Fully covered, zero stretches — hide.
    return { mode: "hidden" };
  }

  return {
    mode: "list",
    history,
    showNhNote: hasNh,
    showOutsideNeNote: history.outside_new_england === true,
  };
}
