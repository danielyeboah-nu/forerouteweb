# web/components/difficulty

**Boundary:** reusable web UI for difficulty stars and "Not enough data".

One `StarRating` component (sizes `compact` | `regular`) is used by the Drive Stack band, route cards, and route detail. Stars follow `higher_stars_safer` (5★ safest → 1★ riskiest) with neutral ink glyphs from `contracts/ui/tokens.json`.

This package must not import from `ml/` or embed scoring logic — it only renders a `DifficultyDisplayState` from `web/lib/difficulty` (`rated` / `notEnoughData` / `loading`). Server `reason` stays out of the DOM; mapping lives in `web/lib/difficulty/displayState.ts`.
