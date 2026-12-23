import { COLOR } from "@/lib/ui/tokens";

export type CrashHighlightColors = {
  /** Amber core (`brand.pin`). */
  core: string;
  /** Navy high-contrast casing (`brand.pin.stroke`). */
  casing: string;
};

/**
 * Map overlay colors for crashy stretches.
 * Casing uses brand.pin.stroke so dark mode stays distinct from the amber core.
 */
export function crashHighlightColors(
  scheme: "light" | "dark" = "light",
): CrashHighlightColors {
  const palette = COLOR[scheme];
  return {
    core: palette["brand.pin"],
    casing: palette["brand.pin.stroke"],
  };
}

export function crashHighlightColorsForWindow(
  win: { matchMedia: (q: string) => { matches: boolean } } | undefined = undefined,
): CrashHighlightColors {
  if (!win) return crashHighlightColors("light");
  const dark = win.matchMedia("(prefers-color-scheme: dark)").matches;
  return crashHighlightColors(dark ? "dark" : "light");
}
