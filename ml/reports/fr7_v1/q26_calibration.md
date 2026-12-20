# Q26 star calibration (locked for NE v1)

## Locked choice

**Tiered quantiles 10 / 30 / 60 / 85** on the isotonic-calibrated LightGBM probabilities from `train_holdout`.

Ascending cuts: `[0.0705, 0.1354, 0.2685, 0.4530]`

Orientation: **5★ safest → 1★ highest risk**. A probability equal to a cut takes the lower (riskier) band.

Canonical code: `foreroute_ml/train/stars.py` (`V1_STAR_CUTS`, `stars_for_probability`).

## Unseen-block `test` diagnostics (n=25,151)

| Stars | Band | Test share | Empirical crash rate |
|---|---|---:|---:|
| 5★ | `p < 0.0705` | 9.22% | 0.0436 |
| 4★ | `0.0705 ≤ p < 0.1354` | 20.79% | 0.0987 |
| 3★ | `0.1354 ≤ p < 0.2685` | 29.15% | 0.2000 |
| 2★ | `0.2685 ≤ p < 0.4530` | 24.75% | 0.3578 |
| 1★ | `p ≥ 0.4530` | 16.10% | 0.4888 |

Crash rate rises monotonically as stars fall.

## Candidates compared (Daniel's pick marked)

| Scheme | Status |
|---|---|
| Tiered quantiles 10/30/60/85 | **Locked for v1** |
| Equal-mass 5-way pooled quantile | Rejected (less readable risk bands) |
| Fixed probability cutoffs | Rejected (shares collapsed on holdout) |
| Per-state quantile | Deferred (border inconsistency) |
