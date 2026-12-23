# StarRating design spec (FR-17), draft v0.4

Author: Ntikuma (Design) · Draft **v0.4** · 2026-12-15 · Status: **draft for PM (Sadique) and Engineer review**; Daniel review 2026-12-15 to 12-16; approval and handoff 2026-12-18. Route screens follow **concept E, Drive Stack** (Daniel, 2026-12-15).
Source: Daniel’s 12/15 pick of concept E (`concepts/concepts.md` §E); `pm/handoff-design-spec.md` (DS-1 to DS-10), `pm/merge-plan.md` Sections 3, 6, 8, 9; `pm/handoff-repo-merge-api-contract.md`; `pm/handoff-ml-contract.md`; Engineer answers; Daniel’s 12/6 answers; current iOS views from foreroute-nav `3a5c46d` in `/workspace/studio/engineer/ios-current-views/`.
Next owners: ForeRoute Engineer (builds one `StarRating` per platform), Suzzy Lou (visual and accessibility checks), Daniel (approves).
Single source for values: `tokens.json` in this folder (agreed home: **`contracts/ui/tokens.json`**, a sibling of `contracts/difficulty/`). Every number below is copied from it. If they differ, `tokens.json` wins.

All routes, times, distances, weather and ratings in the images are **example data**. They are not measurements or model output.

## Changelog

- **12/20 (updated 12/22): star direction flipped to `higher_stars_safer` (5★ = safest/easiest → 1★ = riskiest/hardest).** Daniel finalized the star-rating contract on 2026-12-20, superseding the Dec 6 direction while keeping 9 half-star levels (`1.0` to `5.0` in `0.5` steps). The quiet “Easiest drive” marker now highlights the **highest-rated** route (and every tied highest-rated route). Spoken accessibility labels now match `forerouteweb` PR #10: `"Safety rating {n} out of 5 (5 is safest)"`. Updated in this spec and `tokens.json` (values only; no token keys renamed).
- **12/19: official ForeRoute logo (Option 3, Architectural Monogram).** The web header now uses the official lockup (mark + outlined wordmark) from `/workspace/foreroute-brand/official/svg/` (`foreroute-lockup-light.svg` / `foreroute-lockup-dark.svg`), copied unchanged to `assets/brand/` and inlined by `src/brand_logo.py`. It replaces the earlier redrawn mark plus typed “ForeRoute”. Lockup height 28 px (above the 20 px minimum), light and dark variants as published. Dark-mode teal tokens (`color.dark.accent`, `focus.ring`, `selection.indicator`, `route.line`, `brand.line`) in `tokens.json` are aligned from `#2ec4a6` to the official `#35bfa3` (no keys renamed; all 86 contrast pairs re-verified). Re-rendered: `v04-web-light.png`, `v04-web-dark.png`.
- **12/15: Daniel chose concept E, Drive Stack, over A–F.** v0.4 (2026-12-15) develops E into the route-screen direction for web and iOS. Changes against the concept E render:
  - **Rail ratings are readable.** The rail uses the real `StarRating compact` (14 pt stars, 13/18 semibold numeral) instead of E’s 9 pt stars, in a fixed 142 pt rating slot so stars and numbers line up down the rail. It grows with Dynamic Type like any compact rating. `notEnoughData` rows show the main line *and* the hint in the rail.
  - **Interaction defined.** Swipe and tap behaviour, the selected state, and VoiceOver order and labels for the stack and the rail (§11.3, §11.4, §9).
  - **Map band is a real map.** iOS: a non-interactive MapKit `Map`; web: the existing Mapbox GL map. Renders keep a labelled placeholder (§11.5).
  - **Panel trimmed.** The ring-to-pin strip with road ticks moved from the list panel to the detail sheet (as the stop list) to make room for a full-height rail.
  - **States rendered:** loading, `notEnoughData(outsideCoverage)`, `notEnoughData(tryAgain)` (with a Try again button on the panel), the calm route-fetch error that replaces the red “Error:” banner, the largest accessibility size (AX5) as a vertical list, and the 10-day outlook with stars.
  - **10-day outlook shows stars** in place of the Safety Score pill. This reverses the v0.3 rule in §12 that banned `StarRating` from day cells (§12.4).
  - **Tokens:** new `driveStack.*`, `outlook.*`, Drive Stack colours, `skeleton.strong`, new strings; `color.light.star.empty` darkened to `#6f8290`. No key renamed (§6).
- **v0.3 → v0.4 files.** New PNGs carry a `v04-` prefix; the v0.3 PNGs stay in place for comparison and are superseded.
- **v0.3 (2026-12-06).** Daniel decided that stars replace the Safety Score everywhere: the web list badge, the iOS `RiskBadge`, `RiskScoreCard`, segment-row badges, and the 10-day outlook numeric pill. Weather appears only as labelled conditions, for example “Weather · Light rain · 48°F”. This replaces his earlier “keep the weather badge” answer from the same day. The former recommendation in §12 is now the rule, including what the outlook shows instead. The badge-contrast note is removed.
- **v0.2 (2026-12-06).** Includes Daniel’s 12/6 answers (secondary hints, legend wording “least / most difficult”, easiest-drive marker, navy/cream ink stars approved, web light and dark following the system, distances in miles) and the Engineer’s inputs (tokens at `contracts/ui/tokens.json`, display states mapped from the server `reason`, `coverage_fraction` and the 80% rule, rating for departure time, current iOS views at commit `3a5c46d`, calm replacement for the red route-fetch banner). Dates are unchanged.

---

## 1. Decisions in this draft (short version)

1. **Star colour is neutral ink, not gold — approved by Daniel, 2026-12-06.** Filled stars use the text ink: navy `#0e2a3f` on light, cream `#f4efe2` on dark. Empty stars are a hollow outline in a mid slate. A gold star reads as “good review”, which would invert a difficulty scale.
2. **Meaning never relies on colour.** It is carried by shape (solid, half solid, hollow), the numeral next to the stars (`3.5`), and the word “Difficulty”.
3. **Not enough data is text plus a short hint.** The slot shows “Not enough data” and, under it, a draft hint: `outsideCoverage` → “Outside our coverage area”; `tryAgain` → “Couldn’t load. Try again.” No star glyphs, no zero, no warning icon. Hint copy is draft for PM review.
4. **Loading is a static neutral bar** with the same one-line height as a rated value. No stars while waiting. There is no shimmer or pulse.
5. **One component, two sizes:** `compact` (route list) and `regular` (route detail header). It is the same component on list and detail, on each platform. The component takes a **display state**, never a raw server `reason`.
6. **iOS uses SF Symbols** `star.fill`, `star.leadinghalf.filled` and `star`, all available long before iOS 17. Web uses three SVGs drawn to match them.
7. **The rating is for the departure time** (Daniel via Alidu). The detail header shows “Rated for departure at {time}”. One rating per whole route; per-segment ETAs are a scoring input only and have no per-segment difficulty UI.
8. **List order stays by time.** The highest-rated *rated* route (5★ = safest/easiest, `higher_stars_safer`, finalized 2026-12-20) gets a quiet “Easiest drive” text marker.
9. **Stars replace the Safety Score everywhere — decided by Daniel, 2026-12-06** (and this replaces his earlier “keep the weather badge” answer the same day). Weather appears only as labelled conditions. Details in §12.
10. **Route screens are the Drive Stack (concept E) — Daniel, 2026-12-15.** One route panel in front with a map band; the neighbours peek at the edges; a rail below lists every route in time order with its compact rating. On web the same idea is a horizontal band. Details in §11.
11. **The rail is never a lesser rating.** It uses the same `StarRating compact` as every other list, so the comparison view is as legible as the panel.
12. **The 10-day outlook shows that route’s StarRating per day** in place of the Safety Score pill (§12.4).

## 2. Inputs used and inputs still missing

| Input | Status |
|---|---|
| Contract `stars` / `reason` / `coverage_fraction` | Plan Section 3, handoff A, and Engineer: `stars` ∈ {1, 1.5, …, 5} or `null`; `reason` ∈ `ok`, `out_of_coverage`, `model_unavailable` (server-only, never extended); `coverage_fraction` is always returned. A route is rated only when at least 80% of its length is covered. Contract v1 draft is in forerouteweb PR #2 (checked in `pr2-design-check.md`). |
| Current **web** screens | `/workspace/studio/ml/repo/web/` at `e841c8c`: `RouteCard.tsx`, `RouteDetail.tsx`, `RiskBadge.tsx`, `app/page.tsx`. Map left, vertical route cards right, detail below. Dark-only today. The list card shows a weather/rule-based `RiskBadge` (Safe/Caution/Risky/Hazardous + a 0–100 value) and a separate “Crash history” verdict pill. Distances were in km; this spec switches them to miles. |
| Current **iOS** screens | **Read** from `/workspace/studio/engineer/ios-current-views/` (foreroute-nav `3a5c46d`, 16 Oct 2026, 8:50 AM ET). Primary views: `RouteSelectionView` (horizontal cards in a bottom sheet on a MapKit map), `RouteDetailView` (sheet titled “Route Details”), `WeatherAttributionView`. v0.4 replaces those list and detail layouts with the Drive Stack (§11); the current views stay the reference for what is removed (`RiskBadge`, `RiskScoreCard`, the red error banner) and for `WeatherAttributionView`. There is no token file in the app today. Daniel’s Mac was not used. |
| Model card wording | `ml/repo/MODEL_CARD.md` is still the Boston verdict card. Legend body should be checked against Abiba’s updated card (ML-9). The scale direction is finalized (`higher_stars_safer`, 2026-12-20): “5 safest / easiest · 1 riskiest / hardest”. |

## 3. Component contract (DS-10)

There is exactly one `StarRating` per platform, used by the Drive Stack panel and rail, the web band, the route detail, and the 10-day outlook rows (v0.4). Nothing else on that platform draws difficulty stars (plan acceptance 19c).

The component does **not** take raw `reason` codes. A thin mapper next to the API client (not inside `StarRating`) turns the server payload and any client error into a display state.

| Prop | Type | Source | Notes |
|---|---|---|---|
| `state` | `rated(stars)` \| `notEnoughData(hint)` \| `loading` | Mapper, from the API and client status | `stars` is 1.0–5.0 in 0.5 steps. `hint` is `outsideCoverage` or `tryAgain`. |
| `size` | `"compact"` \| `"regular"` | Caller | `compact` for the list, `regular` for the detail header. |

### Mapping table (server and client → display state)

| Source | Display state |
|---|---|
| Server `stars` in {1, 1.5, …, 5} and `reason: ok` | `rated(stars)` — value rendered as-is, no rounding |
| Server `stars: null` and `reason: out_of_coverage` | `notEnoughData(outsideCoverage)` |
| Server `stars: null` and `reason: model_unavailable` | `notEnoughData(tryAgain)` |
| Any client network error or timeout | `notEnoughData(tryAgain)` |
| Rating request in flight (`reason` not yet available) | `loading` |
| Contract error (for example `ok` with `null`, a value not in 0.5 steps, stars with a non-ok reason, unknown reason) | `notEnoughData(tryAgain)`; the client logs the error and never rounds |

The `reason` enum stays **server-only**: `ok`, `out_of_coverage`, `model_unavailable`. It is never extended with client-only values. Generated API types come from `contracts/difficulty/`. Display-state types live with the UI, generated from `contracts/ui/tokens.json` or declared next to the component (Engineer’s generator).

**Coverage (contract fact, no coverage UI).** A route is rated only when at least 80% of its length is covered. The API always returns `coverage_fraction`. A route below the threshold comes back as `stars: null`, `reason: out_of_coverage`, and the UI shows `notEnoughData(outsideCoverage)`. This spec does not show `coverage_fraction` anywhere. Daniel decided on 12/15 to keep it hidden.

**Glyph per position** i = 1…5: full if `stars ≥ i`; half if `stars == i − 0.5`; otherwise empty.

**Not in the component:** raw `reason`, raw probability, mapping version, `coverage_fraction`, per-segment anything, weather, and any “best/safest” badge.

**Timeout duration** is an engineering choice; this spec only requires that a timeout maps to `notEnoughData(tryAgain)` and that the screen stays usable (plan acceptance 14).

## 4. States (DS-3, DS-4, DS-5) — see `v04-levels-sheet.png`

| Display state | Typical source | Visual | Screen reader |
|---|---|---|---|
| `rated(1)` … `rated(5)` | `stars` + `reason: ok` | 5 glyphs + numeral `1.0` … `5.0` | “Safety rating 3.5 out of 5 (5 is safest)” (table in §7) |
| `notEnoughData(outsideCoverage)` | `null` + `out_of_coverage` | “Not enough data” + hint “Outside our coverage area” | “Difficulty: not enough data. Outside our coverage area” |
| `notEnoughData(tryAgain)` | `null` + `model_unavailable`, or client error/timeout | “Not enough data” + hint “Couldn’t load. Try again.” | “Difficulty: not enough data. Couldn’t load. Try again.” |
| `loading` | request in flight | two static bars in `skeleton` | “Difficulty loading” |

**Layout height.** Rated and loading use the one-line row height (compact 18, regular 26) and the same minimum slot width (compact 106, regular 152). `notEnoughData` adds the hint on a second line (compact 36, regular 46). Loading is sized to the *rated* line so a rating can arrive without a jump. Growing when the final state is Not enough data is accepted, so every rated row is not forced to carry an empty second line. See `v04-web-states-light.png` / `-dark.png` and the iOS state screens in §11.

**Reveal:** loading → final value uses an opacity fade, 0 → 1, 160 ms, `cubic-bezier(0.23, 1, 0.32, 1)`. Under Reduce Motion it swaps instantly.

## 5. Size variants and redlines — see `v04-redlines.png`

Units are px on web and pt on iOS at the default text size. Glyph geometry is unchanged from the first draft: 24×24 viewBox, path and left-half polygon in `tokens.json`, stroke 2 with round joins, half fill split on x = 12.

| | compact (list) | regular (detail header) |
|---|---|---|
| Star box | 14 × 14 | 20 × 20 |
| Gap between stars | 2 | 3 |
| Stars row width | 78 | 112 |
| Gap stars → numeral | 6 | 8 |
| Numeral | 13/18, weight 600, tabular figures, `text.primary` | 20/26, weight 600, tabular figures, `text.primary` |
| “Not enough data” | 13/18, weight 400, `text.secondary` | 17/26, weight 500, `text.secondary` |
| Hint | 12/16, weight 400, `text.tertiary` | 13/18, weight 400, `text.tertiary` |
| Row height (rated / loading) | 18 | 26 |
| Block height (Not enough data + hint) | 36 | 46 |
| Min slot width | 106 | 152 |
| iOS text style | `.footnote`, symbol weight `.semibold` | `.title3`, symbol weight `.semibold` |
| Used in (v0.4) | Drive Stack rail, web side columns, 10-day outlook rows | Drive Stack panel, web selected column, detail sheet |

Half-star method: the left-half polygon (no `clipPath` ids). The half star keeps its whole outline in the filled colour, matching `star.leadinghalf.filled`. Under RTL, web mirrors with `scaleX(-1)`.

Spacing scale used on the screens: 2 / 4 / 6 / 8 / 12 / 16 / 20 / 24 / 32.

**Drive Stack measurements (iOS, pt at the default text size; `tokens.json` → `driveStack`):**

| Part | Value |
|---|---|
| Panel width | screen − 2 × (peek 12 + gap 8) → 350 on a 390 pt iPhone |
| Panel | radius 24, padding 16 horizontal / 14 top and bottom, `surface.panel`, light shadow `0 8 24 rgba(14,42,63,0.12)`, dark: no shadow (surface step) |
| Map band | 104 tall on iOS, 190 on web; hidden at accessibility sizes |
| Panel type | name 20/26 700 (`.title3`); minutes 34/40 700 tabular (`.largeTitle`); miles and arrival 13/18 `text.secondary` |
| Rail | inset-grouped list section, 16 side insets, radius 12 |
| Rail row | min height 48; padding 11 / 12 / 11 / 14; columns 52 (minutes) · flexible (name, “Easiest drive”) · 142 (rating slot); gap 8 |
| Selected rail row | `surface.selected` fill, 3 pt `selection.indicator` bar on the leading edge, name weight 600 |
| Web band | 430 tall, selected column 460 wide with a 190 map band, radius 20; other columns share the remaining width |

## 6. Tokens and colour

The full set is in `tokens.json`. `accent` light stays `#0f7867` (deepened in v0.2 so links pass 4.5:1 on the page). `accent` is never used inside the star glyphs.

**v0.4 token changes (no key renamed):**

| Key | Light | Dark | Use |
|---|---|---|---|
| `color.*.surface.panel` | `#ffffff` | `#132b3f` | Drive Stack panel, detail sheet, web selected column |
| `color.*.surface.panel.peek` | `#d3dee3` | `#0e2232` | the neighbour panels’ visible edges (decorative) |
| `color.*.surface.selected` | `#e8f2ef` | `#0f2e2c` | selected rail row |
| `color.*.selection.indicator` | `#0f7867` | `#35bfa3` | 3 pt bar on the selected rail row; 2 pt outline on the web selected column |
| `color.*.route.line` | `#0f7867` | `#35bfa3` | selected route polyline on the map |
| `color.*.brand.pin` / `brand.pin.stroke` | `#f6b84a` / `#0e2a3f` | `#f6b84a` / `#08141d` | amber destination pin |
| `color.*.brand.line` | `#0f7867` | `#35bfa3` | stop-list line (detail, web stop strip) |
| `color.*.skeleton.strong` | `#cdd8de` | `#284a63` | loading bars on `surface.panel` and `surface.selected` (plain `skeleton` measured 1.08:1 there) |
| `driveStack.*` | | | panel, rail, motion, Dynamic Type and web band values (§5) |
| `outlook.*` | | | 10-day outlook rows (§12.4) |
| `strings.en.routes.*`, `difficulty.retry`, `outlook.*`, `routes.loadError.message` | | | copy in §7 |

**One value change:** `color.light.star.empty` `#7a8c99` → `#6f8290`, so empty stars keep 3:1 on the selected rail row (was 2.98:1 there; now 3.49:1). Dark is unchanged.

Navy/cream ink for stars was approved by Daniel on 2026-12-06.

## 7. Copy and accessibility strings

Single source: `tokens.json` → `strings.en`. Hint, easiest-drive, departure, load-error and legend strings are **draft copy for PM review**.

| Display state | Visible | Screen-reader label |
|---|---|---|
| `rated(1)` | 1.0 | “Safety rating 1 out of 5 (5 is safest)” |
| `rated(1.5)` | 1.5 | “Safety rating 1.5 out of 5 (5 is safest)” |
| `rated(2)` | 2.0 | “Safety rating 2 out of 5 (5 is safest)” |
| `rated(2.5)` | 2.5 | “Safety rating 2.5 out of 5 (5 is safest)” |
| `rated(3)` | 3.0 | “Safety rating 3 out of 5 (5 is safest)” |
| `rated(3.5)` | 3.5 | “Safety rating 3.5 out of 5 (5 is safest)” |
| `rated(4)` | 4.0 | “Safety rating 4 out of 5 (5 is safest)” |
| `rated(4.5)` | 4.5 | “Safety rating 4.5 out of 5 (5 is safest)” |
| `rated(5)` | 5.0 | “Safety rating 5 out of 5 (5 is safest)” |
| `notEnoughData(outsideCoverage)` | Not enough data / Outside our coverage area | “Difficulty: not enough data. Outside our coverage area” |
| `notEnoughData(tryAgain)` | Not enough data / Couldn’t load. Try again. | “Difficulty: not enough data. Couldn’t load. Try again.” |
| `loading` | (bars) | “Difficulty loading” |

The visible numeral always has one decimal place. The spoken label drops “.0” and states the scale direction (matching `forerouteweb` PR #10): `Safety rating {n} out of 5 (5 is safest)`. On iOS: `accessibilityLabel("Safety rating")` + `accessibilityValue` (for example “3.5 out of 5 (5 is safest)”, or the not-enough-data sentence including the hint).

Other strings: “Difficulty”; “5 safest / easiest · 1 riskiest / hardest”; “What’s difficulty?”; “Rated for departure at {time}”; “Easiest drive” (a11y: “Easiest drive”); “Weather”; route-fetch error title “Couldn’t load routes”, body “Check your connection, then try again. Your search is kept.” (`routes.loadError.message`) and action “Try again”.

**Drive Stack strings (v0.4, draft copy for PM):** `routes.counter` “{n} of {total} · by time”; `routes.rail.title` “All routes · by time”; `routes.details` “Details”; `routes.go` “Go”; `routes.goVia` “Go · {route}”; `routes.map` “Map”; `routes.stack.a11yLabel` “Route {n} of {total}”; `routes.stack.a11yHint` “Swipe up or down to change route. Double-tap for details.”; `routes.rail.a11yHint` “Double-tap to show this route.”; `routes.ratingsUpdated.a11y` “Difficulty ratings updated.”; `difficulty.retry` “Try again”; outlook: `outlook.title` “10-day outlook”, `outlook.caption` “Leaving at {time} each day”, `outlook.today` “Today”, column heads “Day / Weather / Difficulty”, row label `outlook.row.a11y`.

## 8. Legend (DS-6)

Scale direction finalized on 2026-12-20 (`higher_stars_safer`, superseding the Dec 6 direction): **5★ = safest/easiest → 1★ = riskiest/hardest**.

**Trigger:** “What’s difficulty?” in the list header, and the scale line plus an ⓘ button in the detail header.
- Web: a `<button>` styled as a link that opens a popover (`aria-expanded`, Esc closes, focus returns).
- iOS: `info.circle`, 44×44 pt hit area, sheet with `.presentationDetents([.medium])` (iOS 16+). On the Drive Stack list, “What’s difficulty?” sits at the trailing end of the rail header (“All routes · by time”); on the detail sheet it is in the difficulty card.

**Copy (draft for PM; body still to match the updated model card):**
> **What difficulty means**
> Each route gets one safety rating from 1 to 5, in half steps. 5 is the safest, easiest drive and 1 is the riskiest, hardest. It looks at the whole route, not single streets.
> [5.0] safest / easiest · [3.0] middle of the scale · [1.0] riskiest / hardest
> Not enough data means we can’t rate this route yet.

The rows use the real compact `StarRating`, so the examples cannot drift.

## 9. Accessibility (DS-7)

**Contrast** (WCAG 2.x relative luminance). Rerun for v0.4 over every foreground/background pair the Drive Stack renders: `src/v04_contrast.py` → `v04-contrast.json`. **86 pairs, 0 failures.** Main pairs:

| Pair | Light | Dark | Needs |
|---|---|---|---|
| `star.filled` on card / panel / selected row | 14.77 / 14.77 / 12.93 | 14.62 / 12.66 / 12.64 | 3:1 (non-text) |
| `star.empty` on page / card / panel / selected row | 3.64 / 3.98 / 3.98 / 3.49 | 4.90 / 4.42 / 3.82 / 3.82 | 3:1 |
| `star.empty.increasedContrast` on selected row | 5.72 | 7.13 | 4.5:1 |
| numeral `text.primary` on selected row (lowest surface) | 12.93 | 12.64 | 4.5:1 |
| “Not enough data” `text.secondary` on selected row | 5.72 | 7.13 | 4.5:1 |
| hint `text.tertiary` on page / selected row (lowest two) | 4.90 / 4.70 | 6.98 / 5.44 | 4.5:1 |
| `accent` links and outline buttons on page / selected row | 4.91 / 4.71 | 8.48 / 6.61 | 4.5:1 |
| Go / Try again label `accent.onAccent` on `accent` | 5.38 | 6.73 | 4.5:1 |
| `selection.indicator` on selected row | 4.71 | 6.61 | 3:1 |
| `route.line` on panel | 5.38 | 6.62 | 3:1 |
| `brand.pin.stroke` on `brand.pin` | 8.35 | 10.53 | 3:1 |

Decorative only (no requirement, listed for honesty): `surface.panel.peek` on page 1.25 / 1.15; `skeleton.strong` on panel 1.55 / 1.56. Selection never relies on the fill alone: the 3 pt bar, the heavier name and the `isSelected` trait carry it.

**Dynamic Type.** Glyphs cap at `.accessibility3`. Up to `xxxLarge`, the Drive Stack keeps its layout: the rail’s minutes column, name and rating slot use `@ScaledMetric` widths, the name wraps to two lines, and if the name column would fall under 96 pt the rating moves under the name (same leading edge). At **accessibility1 and larger** the stack becomes a vertical list of full-width route blocks in time order: name, “Easiest drive”, minutes, miles, arrival, “Difficulty”, then the rating (or “Not enough data” and its hint). No peeks, no map band, and no rail, since it would repeat the list. Each block is a button that opens the detail sheet. See `v04-ios-ax5-light.png` / `-dark.png` (AX5, the largest size). Web uses rem; the band becomes a vertical list of route rows below 720 CSS px and at 200% text.

**VoiceOver — iOS Drive Stack (list screen), in reading order:**

1. Back (“Search”), trip title (“Davis Square to Seaport”, header trait), trip line (“Leaving 5:40 PM. Weather: light rain, 48 degrees.”), Map.
2. **The stack: one element**, the front panel. Label: “Route {n} of {total}, {name}, [Easiest drive,] {minutes} minutes, {miles} miles, arrives {time}, {difficulty}”, where {difficulty} is the §7 label (for example “Safety rating 4 out of 5 (5 is safest)” or “Difficulty: not enough data. Couldn’t load. Try again.”). Traits: `.adjustable` (swipe up = next route in time order, swipe down = previous; the label is re-read after each change) and button. Double-tap opens the detail sheet. Hint: `routes.stack.a11yHint`. The peek edges and the map band are `accessibilityHidden` (the full map is the Map button). In the `tryAgain` state the panel’s **Try again** button follows the panel as its own element, and is also offered as a custom action (“Try again”) on the panel.
3. Rail header “All routes, by time” (header trait), then “What’s difficulty?” (button).
4. **Rail rows in time order**, one element each: “{name}, [Easiest drive,] {minutes} minutes, {difficulty}”. Traits: button, plus `.isSelected` on the selected row. Hint: `routes.rail.a11yHint`. Activating a row selects that route; focus stays on the row.
5. Details (“Details, {name}”), Go (“Go, {name}”), then `WeatherAttributionView` (“Apple Weather”, “Other data sources, link”).

When ratings arrive after the routes, one polite announcement: “Difficulty ratings updated.” Selection and order never change when ratings arrive.

**Web keyboard and screen reader.** The band is an ordered list, `aria-label="Routes, by time"`. Each column is an `<li>`; its “Show this route” control is a `<button aria-pressed>`, and the selected column has `aria-current="true"`. Left/Right arrows move between columns (roving `tabindex`), Enter or Space selects. Reading order inside a column: counter (“2 of 4, by time”), name, “Easiest drive”, minutes, miles and arrival, difficulty, then the column’s button (Go on the selected one). The map is `aria-hidden` inside the band. Its own controls stay reachable through Mapbox’s attribution control.

## 10. Dark mode and web theme

Web follows the system (`prefers-color-scheme`); both light and dark are first-class (Daniel, 2026-12-06). Today’s web app is dark-only; v1 should honour the system setting. iOS uses Any/Dark colour sets. Under Increase Contrast, `star.empty` switches to `star.empty.increasedContrast`.

## 11. Placement (DS-1, DS-2)

### Distance format (mi / ft)

Shared formatter, generated from `tokens.json` → `distance`. The API and routers still use metres; the client formats.

- Miles = metres / 1609.344.
- If the result is **under 0.1 mi** (528 ft): show feet, rounded to the nearest 10 ft, with a hair space or none before `ft` (visible “320 ft”; spoken “320 feet”).
- Otherwise: miles with **one decimal place**, including whole values (“7.3 mi”, “10.0 mi”; spoken “7.3 miles”, “10.0 miles”).
- Never mix mi and ft in one string. Use tabular figures. Do not show km.

Example conversions used in the mockups (example data): 11.8 km → 7.3 mi, 10.9 km → 6.8 mi, 10.2 km → 6.3 mi, 38.5 km → 23.9 mi.

### “Easiest drive” marker

- Quiet text, 12/16 weight 500, `text.secondary`, no fill, no icon, never the word “safest”.
- **Drive Stack (v0.4):** on the panel as a top-leading kicker above the name (the counter “2 of 4 · by time” sits top-trailing); in the rail under the route name; on web under the name in a side column and as the kicker in the selected column. It never sits in the rating slot.
- **Tie rule: mark every tied highest-rated route.** Justification: under `higher_stars_safer` (5★ = safest/easiest), the marker highlights the highest-rated route, not time. If two routes are both 4.0, both are the easiest drive; the time column already shows which is faster. Marking only the fastest of a tie would mix the two scales.
- No marker when fewer than two routes are *rated* (`notEnoughData` and `loading` do not count). No marker on a `notEnoughData` route even if it is the only other option. No marker while ratings are loading.
- Order stays by time (Daniel, 2026-12-06). The rail and the stack are never re-sorted by difficulty, and the default selection is the first route in time order, not the easiest.
- Screen reader: include “Easiest drive” after the route name (§9).

### 11.1 Route list — iOS Drive Stack (`v04-ios-list-light.png` / `-dark.png`)

Top to bottom on an iPhone 390 × 844:

1. **Navigation row:** Back (“Search”), Map (opens today’s full-screen MapKit view with all routes, selected one highlighted).
2. **Trip header:** “Davis Square → Seaport” (`.headline`), then “Leaving 5:40 PM · **Weather** · Light rain · 48°F” — weather as a labelled condition only.
3. **The stack.** The selected route’s **panel** (350 pt wide on a 390 pt screen), with the previous and next panels peeking 12 pt at each edge in `surface.panel.peek`. Panel content: map band (§11.5); “Easiest drive” kicker (when it applies) and “{n} of {total} · by time”; route name; large minutes with miles · arrival; a hairline; “DIFFICULTY” label; **StarRating regular**; legend line “5 safest / 1 hardest”.
4. **Rail.** Header “ALL ROUTES · BY TIME” with “What’s difficulty?” trailing. Then one row per route **in time order**: minutes (52 pt column, tabular), name with “Easiest drive” under it when it applies, and **StarRating compact** in a 142 pt trailing slot, leading-aligned so stars and numerals form a column. Selected row: `surface.selected` fill, 3 pt `selection.indicator` bar, name weight 600.
5. **Actions:** Details (outline) and “Go · {route}” (filled accent), then `WeatherAttributionView`.

The rail replaces today’s horizontal card scroller; the panel replaces the selected card. `RiskBadge`, the Safety Score and the factor chips are not on this screen (§12).

### 11.2 Rail legibility (the fix for concept E’s weak spot)

- Concept E drew 9 pt stars in the rail; v0.4 uses the **same `StarRating compact` as every list**: 14 pt stars, gap 2, numeral 13/18 weight 600 tabular, `.footnote` text style, so it scales with Dynamic Type and caps at `.accessibility3`.
- A fixed, scaled rating slot (142 pt at default) keeps every rail rating in one column, so ratings can be compared by eye down the rail without reading names.
- `notEnoughData` in the rail shows both lines: “Not enough data” and the hint (“Outside our coverage area” / “Couldn’t load. Try again.”). The row grows to fit; it never truncates the hint. See `v04-ios-ned-outside-*.png` and `v04-ios-ned-tryagain-*.png`.
- Loading rows show the compact static bars at the rated width (`skeleton`, or `skeleton.strong` on the selected row).
- Time order and the Easiest drive marker are unchanged by any of this.

### 11.3 Swipe and tap behaviour

| Input | Result |
|---|---|
| Horizontal swipe on the panel | Pages to the next / previous route in time order. Paging `ScrollView` with `.scrollTargetBehavior(.viewAligned)` and `containerRelativeFrame`. No wrap at the ends (system rubber-band). Snap 250 ms `cubic-bezier(0.23, 1, 0.32, 1)`; Reduce Motion: instant, no slide. |
| Tap a peek edge | Same as a swipe toward that neighbour. |
| Tap the panel (anywhere, including the map band) | Opens the detail sheet for that route (same as Details). The map band itself is not interactive. |
| Tap a rail row | Selects that route: the panel animates to it, the rail row takes the selected state, the Go label updates. It does **not** open detail. Tapping the already-selected row does nothing. |
| Details / Go | Act on the selected route. |
| Map | Opens the full map with the selected route highlighted. |
| Try again (panel, `tryAgain` only) | Re-requests difficulty for **all** routes; every rating returns to `loading`, then resolves. Routes, order and selection stay. |

One `selectedRouteID` drives the panel, the rail, the map polyline and the Go label. A selection change plays `.sensoryFeedback(.selection)` (iOS 17). When a swipe selects a route whose rail row is off screen, the rail scrolls it into view. The rail sits in the same scroll view as the panel, so on short screens the whole page scrolls; the action bar stays pinned as a `safeAreaInset`.

### 11.4 Selected state

- **Panel:** the selected route is always the front panel. No extra border.
- **Rail row:** `surface.selected` fill + 3 pt `selection.indicator` bar on the leading edge + name weight 600 + `.isSelected` trait. All three visual cues together; colour alone never carries selection.
- **Web column:** wider (460 px), `surface.panel`, 2 px inset `selection.indicator` outline, its own map band, and Go.

### 11.5 Map band (iOS MapKit, web Mapbox)

- **iOS:** a real **MapKit `Map`** (iOS 17 `Map(initialPosition:interactionModes:)` with `interactionModes: []`), showing only the selected route’s `MapPolyline` in `route.line` (stroke 4 pt), a start ring and the amber `brand.pin` end annotation, framed to the route with 16 pt insets. It updates on selection and is hidden at accessibility sizes. **`WeatherAttributionView` is the only attribution element the design adds** — once under the rail and once at the bottom of detail. No Mapbox, OpenWeather or crash-data credit on iOS. **Caveat for the Engineer:** SwiftUI `Map` draws Apple’s own “Legal” label in its corner and has no public API to remove it, and Apple’s terms expect it to stay; an `MKMapSnapshotter` image has no label but is a static picture. The design reserves no space for that label; if MapKit shows it, it sits bottom-trailing inside the band, where the placeholder label is now, and nothing else moves. Whether to accept the system label or use a snapshot is open question 3.
- **Web:** the existing **Mapbox GL JS** map in the selected column, non-interactive (`interactive: false`), same polyline, ring and pin. Mapbox’s attribution control stays (“© Mapbox © OpenStreetMap”), as Mapbox requires; weather attribution remains OpenWeather in the footer.
- **Renders** use a labelled placeholder (“MapKit map · placeholder”, “Mapbox GL map · placeholder”). Not real tiles.

### 11.6 Route detail — iOS (`v04-ios-detail-light.png` / `-dark.png`)

The panel opens into a large sheet (`.presentationDetents([.large])`, grabber visible), titled by the route. Map band; “Easiest drive” and the counter; name and minutes; “6.8 mi · arrives 6:07 · **Weather** · Light rain · 48°F”; the **difficulty card** (label, **StarRating regular**, “5 safest / 1 hardest”, “Rated for departure at {time}”, “What’s difficulty?”) — this replaces `RiskScoreCard`; “On the way” stop list from the start ring to the amber pin with distances in mi and arrival times; a “10-day outlook” row (§12.4); Go pinned as a `safeAreaInset`; `WeatherAttributionView`. No per-segment difficulty and no segment `RiskBadge`s.

### 11.7 Route list and detail — web (`v04-web-light.png` / `-dark.png`, `v04-web-states-light.png` / `-dark.png`)

- Header with From / To and Find routes. Trip title and “Leaving 5:40 PM · **Weather** · Light rain · 48°F · 4 routes, in time order”, “What’s difficulty?” trailing.
- **Band:** all routes as columns in time order. The selected column is 460 px wide with the Mapbox map band (190 px), kicker and counter, name, large minutes, miles · arrival, “DIFFICULTY”, **StarRating regular**, the legend and departure line, and Go. Side columns: counter, name, “Easiest drive”, minutes, miles · arrival, “DIFFICULTY”, **StarRating compact**, “Show this route”.
- **Below the band:** “On the way” stop strip for the selected route, ring to amber pin, with times and miles. This is the web detail; there is no separate detail page in v1.
- States (`v04-web-states-*`): loading, `notEnoughData(outsideCoverage)` (Pittsfield → Great Barrington example), `notEnoughData(tryAgain)` with Try again in the selected column, and the calm route-fetch error.
- Footer: “Weather data: OpenWeather · Map: Mapbox” and the difficulty scale line.

### 11.8 States on iOS

| State | File | What changes |
|---|---|---|
| `loading` | `v04-ios-loading-*.png` | Routes and times show; every rating is the static bar; no Easiest drive marker yet. Default selection: first by time. |
| `notEnoughData(outsideCoverage)` | `v04-ios-ned-outside-*.png` | Pittsfield → Great Barrington example; NY-22 S selected. Panel and rail show “Not enough data / Outside our coverage area”. Two rated routes remain, so US-7 S keeps the marker. |
| `notEnoughData(tryAgain)` | `v04-ios-ned-tryagain-*.png` | Difficulty request failed. Every route shows “Not enough data / Couldn’t load. Try again.”; the panel adds a **Try again** outline button. Routes stay usable. **This replaces the red “Error:” banner** for difficulty failures. |
| Route fetch failed | `v04-ios-routes-error-*.png` | Not a StarRating state. Today’s red `Error: \(error)` banner is replaced by a calm panel: “Couldn’t load routes”, “Check your connection, then try again. Your search is kept.”, filled “Try again”. No red. |
| Largest text (AX5) | `v04-ios-ax5-*.png` | Vertical list, see §9. |

## 12. Weather, Safety Score, and Apple Weather attribution (DS-9)

### Decision (Daniel, 2026-12-06)

**Stars replace the Safety Score everywhere.** That includes:

- the web list `RiskBadge` (Safe/Caution/Risky/Hazardous + 0–100);
- the iOS list `RiskBadge`;
- the iOS detail `RiskScoreCard` (“Safety Score”);
- `RiskBadge` on iOS route-breakdown segment rows;
- the numeric `Int(riskScore.value)` pill on each iOS 10-day outlook cell.

This replaces Daniel’s earlier “keep the weather badge” answer from the same day. Those badges and pills were the same rule-based 0–100 conditions score (web labelled it “Weather right now” on detail; iOS labelled it “Safety Score”). The web “Crash history” verdict pill is also replaced by stars, as already decided.

**Weather appears only as labelled conditions,** in the form **“Weather · Light rain · 48°F”** (condition words, temperature, and a line weather icon where a row already has one). It is never a Safe/Caution/Risky/Hazardous badge, never a 0–100 score, and never stars. It must not sit in the difficulty slot.

### What each surface shows

1. **Route list (web and iOS Drive Stack).** StarRating regular on the panel / selected column, compact in the rail and side columns. Weather is one labelled line in the trip header: “Weather · {condition} · {temp}”. No Safety Score badge.
2. **Route detail.** StarRating regular in the difficulty card replaces the web crash-history card and the iOS `RiskScoreCard`. Weather appears as the labelled line under the name; a fuller “Weather along this route” section may stay below as conditions, temperatures and times.
3. **Route breakdown / segment rows.** Segment-row `RiskBadge`s are removed (per-segment difficulty is out of v1). Road type, distance (mi/ft), optional “Arrive ~{time}”, and `RoadSurfaceBadge` may stay. Surface is surface, not difficulty.
4. **10-day outlook (changed in v0.4, Daniel 2026-12-15).** Each day row shows: weekday (or “Today”) and date; weather as labelled conditions (“Light rain”, “48° / 39° · Roads wet”); and **that route’s `StarRating compact` for leaving at the same time that day**, in place of the numeric 0–100 Safety Score pill. Still removed: the green “Best” tag and green stroke. No day is highlighted as best and there is no colour ramp, so the list stays a forecast to read, not a ranking. Each day’s rating uses the normal display states (a failed day shows “Not enough data / Couldn’t load. Try again.”; a pending day shows the bar). Caption “Leaving at {time} each day.”; legend line under the list. Row label for VoiceOver: `outlook.row.a11y` (for example “Today, light rain, 48 high, 39 low, roads wet, Safety rating 4 out of 5 (5 is safest)”). This replaces the v0.3 rule that kept `StarRating` off day cells. See `v04-ios-outlook-light.png` / `-dark.png`. *API cost: one difficulty request per day per route — open question 4.* It is still one rating per route per departure; there is no per-segment rating.

### Attribution (DS-9)


- **iOS:** keep `WeatherAttributionView` as it is today: WeatherKit combined mark, height 12 pt, light/dark URL from `colorScheme`, caption2 link titled **“Other data sources”** to `legalPageURL`, leading alignment, under the Drive Stack rail, at the bottom of route detail, and under the 10-day outlook. If attribution fails to load, the view is empty, as today. The mockups use a dashed “Apple Weather” placeholder; I did not redraw Apple’s mark. No Mapbox or crash-data credit exists in the current app, and none is added here. On the Drive Stack map band it is the only attribution the design adds; see §11.5 for the MapKit legal-label caveat. The full Map view keeps Apple’s system legal text. After the v1 move to MapKit Directions, the developer “Mapbox key missing” banner should go away with the client token; that is FR-14, not this component.
- **Web:** OpenWeather, no Apple mark, in the footer (“Weather data: OpenWeather · Map: Mapbox”). The Mapbox attribution control stays on the map band. Moving web to WeatherKit is out of v1.

## 13. iOS 17 notes (DS-8)

Everything specified here exists on iOS 17: the three star symbols, `.footnote` / `.title3`, `.symbolRenderingMode(.monochrome)`, `@ScaledMetric`, `dynamicTypeSize` / `.isAccessibilitySize`, `.presentationDetents`, `List` / rounded cards, accessibility label/value, horizontal `ScrollView`, `safeAreaInset`, WeatherKit attribution (iOS 16+). Drive Stack additions: SwiftUI `Map` with `MapPolyline`, `Annotation` and `interactionModes` (iOS 17), `scrollTargetBehavior(.viewAligned)` and `containerRelativeFrame` (iOS 17) for the paging stack, `scrollPosition(id:)` (iOS 17) to sync stack and rail, `sensoryFeedback` (iOS 17), `accessibilityAdjustableAction`, `accessibilityAddTraits(.isSelected)`.

Avoid, or gate with a fallback: `.glassEffect` (iOS 26) → `.regularMaterial` or solid `surface.card`; iOS 18 symbol effects → none; `MeshGradient` → not used.

**Sketch (intent, not final code):**

```swift
enum StarRatingState {
    case rated(Double)                          // 1...5 in 0.5 steps
    case notEnoughData(Hint)                    // .outsideCoverage or .tryAgain
    case loading
}
struct StarRating: View {
    let state: StarRatingState
    let size: Size // compact | regular
    // mapper lives with DifficultyAPI, not in this view
}
```

Strings come from a String Catalog generated from `tokens.json`.

## 14. Web implementation notes (Next.js)

- **Location:** `web/components/difficulty/StarRating.tsx`. Pure render; the mapper lives in `web/lib/difficulty/`. Do not pass `reason` into the component.
- Markup, CSS variables, `tabular-nums`, opacity-only motion, and RTL notes are unchanged from the first draft, except that `notEnoughData` renders the hint under the main line and `aria-label` includes it.
- Theme: `prefers-color-scheme` (light and dark).
- **Drive Stack band (v0.4):** `web/components/routes/DriveStackBand.tsx` composes `StarRating`; it does not draw stars itself. Columns are an `<ol>` with roving `tabindex` (§9). The selected column’s width change animates `flex-basis` 250 ms with the shared easing, instant under `prefers-reduced-motion`. Map band: the existing Mapbox GL JS map, `interactive: false`, attribution control kept. Below 720 CSS px the band becomes a vertical list of route rows with compact ratings.
- Distances: the shared mi/ft formatter, not a hardcoded km string.

## 15. Where shared tokens and level strings live — agreed

```
contracts/ui/tokens.json          ← this folder’s tokens.json, moved verbatim
                                  (sibling of contracts/difficulty/, not inside it)
contracts/difficulty/             API schema, reason enum, examples (handoff A)
generated from contracts/ui/ →
  web/components/difficulty/tokens.css
  web/components/difficulty/tokens.ts
  ios/DifficultyUI/Colors.xcassets
  ios/DifficultyUI/Tokens.swift
  ios/DifficultyUI/Localizable.xcstrings
```

TS and Swift are generated from that one tokens file the way contract types are generated from `contracts/difficulty/`. Neither platform hand-copies a colour, size or string. The generator tool is the Engineer’s choice. Extend the drift check to `contracts/ui/`.

## 16. Reference principles applied

Unchanged in intent from the first draft: Uizze (work from the real screens — web components and, in v0.2, the iOS views at `3a5c46d`; every state covered; native iOS structure first); Impeccable (no chip soup, no gold stars, no pulsing skeleton, no “safest” badge); taste-skill (one token file, plain copy, aligned columns on web); Emil Kowalski (tabular figures, ease-out under 300 ms, no layout shift on the common loading→rated path); Vercel guidelines (roles, labels, focus, reduced motion, system color-scheme).

v0.4 adds: one idea per screen (the front panel), comparison kept in a plain aligned rail rather than chips; no gold, no gradient, no glass; motion limited to a 250 ms snap with Reduce Motion respected.

Limits disclosed: no iOS simulator; Inter stands in for SF Pro; map tiles are placeholders; Apple’s Weather mark is a dashed stand-in.

## 17. Traceability (DS-1 … DS-10)

| DS | Requirement | Where | Evidence (v0.4) |
|---|---|---|---|
| DS-1 | One rating per option, next to time and distance, same component | §3, §11.1, §11.2, §11.7 | `v04-ios-list-light/dark.png` (panel + rail, compact 14 pt in the rail), `v04-web-light/dark.png` |
| DS-2 | Same StarRating in the detail header + scale description | §11.6, §11.7, §8 | `v04-ios-detail-light/dark.png` (replaces `RiskScoreCard`), selected column of `v04-web-light/dark.png` |
| DS-3 | Half-star accuracy, all 9 levels | §3, §5 | `v04-levels-sheet.png` (panel, rail/outlook and selected-row surfaces, light and dark), `v04-redlines.png` |
| DS-4 | Not enough data for both sources, with hints, nothing reads as zero | §3 mapping, §4, §7, §11.8 | `v04-ios-ned-outside-*.png`, `v04-ios-ned-tryagain-*.png`, `v04-web-states-*.png`, `v04-levels-sheet.png` |
| DS-5 | Neutral placeholder, no wrong-value flash | §3, §4, §11.8 | `v04-ios-loading-*.png`, loading row of `v04-web-states-*.png` and `v04-levels-sheet.png` |
| DS-6 | Legend: 5 safest/easiest, 1 riskiest/hardest (`higher_stars_safer`, 12/20) | §8 | “What’s difficulty?” on the rail header and detail card; legend line on the panel, detail and outlook |
| DS-7 | Screen reader, large text, dark mode, colour independence | §7, §9, §10, §11.4 | `v04-contrast.json` (86 pairs, 0 fails); `v04-ios-ax5-*.png`; VoiceOver order in §9; selected state not colour-only |
| DS-8 | iOS 17 only, fallbacks listed | §13 | all Drive Stack APIs are iOS 17; simulator check is QA’s, after 12/19 |
| DS-9 | Attribution visible; weather is visibly weather, not difficulty stars or a Safety Score | §11.5, §12 | `WeatherAttributionView` on list, detail and outlook; “Weather · Light rain · 48°F” labelled line; outlook stars replace the Safety Score pill, weather stays labelled conditions (`v04-ios-outlook-*.png`) |
| DS-10 | One component per platform, display-state props, shared tokens | §3, §6, §14, §15 | `tokens.json` (v0.4 keys added, none renamed) → `contracts/ui/tokens.json` |

## 18. Decisions logged, and open questions

### Daniel’s decisions, 2026-12-06 (removed from the open list)

1. **Secondary hint.** Show a short hint under “Not enough data”. Display state is `notEnoughData(hint)` with `outsideCoverage` or `tryAgain`, mapped as in §3. Draft copy in §7, for PM review.
2. **Scale direction & legend (updated 12/20).** `higher_stars_safer`: 5★ = safest/easiest → 1★ = riskiest/hardest (supersedes Dec 6).
3. **Highest-rated marker.** Quiet “Easiest drive” text on the highest-rated route, list still ordered by time. Tie rule and limits in §11.
4. **Weather badge, later the same day.** First answer was to keep the existing weather badge on the list. **Superseded the same day:** stars replace the Safety Score everywhere (web list badge, iOS `RiskBadge`, `RiskScoreCard`, segment-row badges, and the 10-day outlook numeric pill). Weather appears only as labelled conditions, for example “Weather · Light rain · 48°F”. Outlook rules are in §12. This closes former open question 1.
5. **Star colour.** Plain navy/cream ink, approved.
6. **Web theme and units.** Web supports light and dark (follows the system). Distances are in miles (format in §11).
7. **Q8, departure time.** The rating is for departure time, with per-segment ETA when available. Detail header shows the departure line. Dates are not pulled earlier.

### Daniel’s decision, 2026-12-15

8. **Route screens:** concept E, Drive Stack, over A–F. Developed in this v0.4. The 10-day outlook shows stars in place of the Safety Score pill.

### Open questions

1. **Resolved 12/15. Show `coverage_fraction` anywhere?** No. Daniel chose to keep it hidden; there is no coverage UI.
2. **For the Engineer.** Confirm the generator for `contracts/ui/tokens.json` (path is agreed). Re-check §3 against contract v1 as it freezes (PR #2 notes are in `pr2-design-check.md`).
3. **For the Engineer — MapKit legal label on the map band.** SwiftUI `Map` shows Apple’s “Legal” label and offers no public way to hide it. Accept it bottom-trailing in the band (no layout change), or use an `MKMapSnapshotter` image and confirm that meets Apple’s terms. Design prefers the live `Map` with the system label if a label is required.
4. **For the Engineer and Daniel — outlook API cost.** Stars on the 10-day outlook need a difficulty rating per day for the route (10 requests or one batched call). Confirm cost, latency and API shape; until then each day can show `loading`, and a failed day shows `notEnoughData(tryAgain)`.
5. **For PM — copy.** v0.4 strings (`routes.*`, `outlook.*`, `difficulty.retry`, `routes.loadError.message`) are draft.

**Noted, no design change:** Q26 (thresholds). Q4, Q5, Q11 do not affect this spec.

## 19. Files

See `README.md`.
