# v2 → v1 (history dropped) before/after on unseen-block `test`

v2 = snapped corridor negatives + forecast visibility + history **in** the model (Gate 1 history fail).  
v1 = same pipeline with `prior_year_crash_count` **dropped** from the model (all four SHAP gates pass).

Overall ROC / PR / Brier / ECE:

| Model | Slice | v2 (with history) | v1 (history dropped) |
|---|---|---|---|
| lightgbm | overall | 0.7366 / 0.4422 / 0.1636 / 0.0095 | 0.7296 / 0.4376 / 0.1648 / 0.0093 |
| xgboost | overall | 0.7388 / 0.4469 / 0.1630 / 0.0092 | 0.7334 / 0.4454 / 0.1639 / 0.0084 |
| histgb | overall | 0.7380 / 0.4465 / 0.1631 / 0.0074 | 0.7331 / 0.4455 / 0.1640 / 0.0076 |
| logreg | overall | 0.7208 / 0.4206 / 0.1667 / 0.0078 | 0.7182 / 0.4241 / 0.1673 / 0.0095 |
| boston_legacy | overall | 0.5983 / 0.3028 / 0.1829 / 0.0078 | 0.5983 / 0.3028 / 0.1829 / 0.0078 |

v2 per-state and `on_road` LightGBM (with history), for geographic context — see also `../fr7_v2/before_after.md`:

| Model | Slice | v2 ROC/PR/Brier/ECE |
|---|---|---|
| lightgbm | ME | 0.7015 / 0.4118 / 0.1694 / 0.0129 |
| lightgbm | MA | 0.7425 / 0.4392 / 0.1621 / 0.0134 |
| lightgbm | CT | 0.7362 / 0.4404 / 0.1641 / 0.0092 |
| lightgbm | VT | 0.7251 / 0.4389 / 0.1668 / 0.0265 |
| lightgbm | RI | 0.7720 / 0.5124 / 0.1561 / 0.0192 |
| lightgbm | on_road | 0.7352 / 0.4346 / 0.1638 / 0.0095 |
| boston_legacy | ME | 0.6396 / 0.3473 / 0.1811 / 0.0451 |
| boston_legacy | MA | 0.6191 / 0.3136 / 0.1810 / 0.0287 |
| boston_legacy | CT | 0.5949 / 0.3002 / 0.1845 / 0.0269 |
| boston_legacy | VT | 0.5770 / 0.2863 / 0.1848 / 0.0168 |
| boston_legacy | RI | 0.5895 / 0.3087 / 0.1869 / 0.0297 |
| boston_legacy | on_road | 0.5974 / 0.3007 / 0.1826 / 0.0076 |

Dropping history costs ~0.007 ROC / ~0.005 PR on LightGBM overall while clearing Gate 1.
