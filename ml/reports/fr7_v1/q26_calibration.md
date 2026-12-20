# Q26 star calibration (locked for NE v1)

## Locked choice

**9 half-star levels** (`5.0, 4.5, 4.0, 3.5, 3.0, 2.5, 2.0, 1.5, 1.0`) with **tiered quantiles 10 / 20 / 30 / 42 / 55 / 68 / 80 / 88** on the isotonic-calibrated LightGBM probabilities from `train_holdout`.

Ascending cuts: `[0.0705, 0.1053, 0.1354, 0.1822, 0.2418, 0.3111, 0.3967, 0.5121]`

Direction: **5.0★ safest/easiest → 1.0★ riskiest/hardest** (`higher_stars_safer`). A probability equal to a cut takes the lower (riskier) band.

Tail-preserving targets (by quantile grid): ~10% safest (5.0★), ~12% riskiest (1.0★), every level <50%.

Canonical code: `foreroute_ml/train/stars.py` (`V1_STAR_CUTS`, `stars_for_probability`). `foreroute_ml/calibration.py` re-exports the same levels/direction (PR #10 schema: `direction`, `schema_version: 1`).

### Cut source

The eight cuts are the holdout inverse-CDF of the shipped isotonic LightGBM v1 model, reconstructed at the locked quantile grid from the previously published 10/30/60/85 holdout knots (`0.0705, 0.1354, 0.2685, 0.4530`) via monotone PCHIP interpolation (endpoints 0 and 1). On the next full probability dump, replace with `np.quantile(holdout_p, [0.10,0.20,0.30,0.42,0.55,0.68,0.80,0.88])` via `fit_v1_star_cuts`.

## Unseen-block `test` diagnostics (n=25,151)

Shares: empirical test CDF from the published 5-level test table, evaluated at the locked 8 cuts.  
Crash rates: piecewise-constant within each prior 5-level band (adjacent half-stars that sit inside one prior band share that band's rate). Rates are non-decreasing as stars fall. Recompute from raw test `predict_proba` when the NE probability dump is available.

| Stars | Band | Test share | Empirical crash rate |
|---|---|---:|---:|
| 5.0★ | `p < 0.0705` | 9.22% | 0.0436 |
| 4.5★ | `0.0705 ≤ p < 0.1053` | 10.62% | 0.0987 |
| 4.0★ | `0.1053 ≤ p < 0.1354` | 10.17% | 0.0987 |
| 3.5★ | `0.1354 ≤ p < 0.1822` | 11.71% | 0.2000 |
| 3.0★ | `0.1822 ≤ p < 0.2418` | 12.65% | 0.2000 |
| 2.5★ | `0.2418 ≤ p < 0.3111` | 11.97% | 0.2947 |
| 2.0★ | `0.3111 ≤ p < 0.3967` | 12.60% | 0.3578 |
| 1.5★ | `0.3967 ≤ p < 0.5121` | 8.02% | 0.4078 |
| 1.0★ | `p ≥ 0.5121` | 13.03% | 0.4888 |

Crash rate is non-decreasing as stars fall (ties only where two half-star bands sit inside one prior 5-level band).

## Candidates compared (Daniel's pick marked)

| Scheme | Status |
|---|---|
| Tiered quantiles 10/20/30/42/55/68/80/88 (9 half-star, `higher_stars_safer`) | **Locked for v1** |
| Tiered quantiles 10/30/60/85 (5 integer stars) | Superseded (QA: need half-stars) |
| Equal-mass 9-way pooled quantile | Rejected (less readable tail bands) |
| Fixed probability cutoffs | Rejected (shares collapsed on holdout) |
| Per-state quantile | Deferred (border inconsistency) |
| Reversed direction (`1★` easiest) | Superseded (Daniel final call: 5.0★ safest) |
