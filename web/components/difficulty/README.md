# web/components/difficulty

**Boundary:** reusable web UI for difficulty stars and "Not enough data".

One `StarRating` component is used on route list and route detail. Stars follow `higher_stars_safer` (5★ safest → 1★ riskiest). This package must not import from `ml/` or embed scoring logic — it only renders a `DifficultyDisplayState` from `web/lib/difficulty` (`rated` / `notEnoughData` / `loading`). Server `reason` stays out of the DOM.
