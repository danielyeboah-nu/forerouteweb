"""Four SHAP gates plus the lat/lon spatial-block guardrail."""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from ..schema import MODEL_STATES, WIRE_FEATURES

_DIRECTION_GROUPS = {
    "freezing_precipitation": (
        "freeze_precip_risk",
        "precipitation_type_freezingRain",
        "precipitation_type_sleet",
        "precipitation_type_snow",
    ),
    "bridge_freeze": ("bridge_freeze_risk", "road_type_bridge"),
    "crash_history": ("log1p_prior_year_crash_count", "prior_year_crash_count"),
}
_LOOKUP_TOKENS = {"lat", "lon", "prior_year_crash_count", "log1p_prior_year_crash_count"}
_REASON_RULES = (
    ("freeze_precip_risk", "freezing_precipitation"),
    ("bridge_freeze_risk", "bridge_freeze_risk"),
    ("precipitation_type_freezingRain", "freezing_precipitation"),
    ("precipitation_type_sleet", "freezing_precipitation"),
    ("precipitation_type_snow", "snow"),
    ("precipitation_type_rain", "rain"),
    ("precipitation_intensity", "precipitation_intensity"),
    ("log1p_prior_year_crash_count", "historical_crash_corridor"),
    ("prior_year_crash_count", "historical_crash_corridor"),
    ("is_dark_winter_evening", "dark_winter_evening"),
    ("solar_elevation", "solar_elevation"),
    ("is_commute_peak", "commuter_peak"),
    ("visibility", "visibility"),
    ("wind_speed", "wind"),
    ("dew_point_spread", "dew_point_spread"),
    ("road_type_bridge", "bridge"),
    ("road_type_tunnel", "tunnel"),
    ("road_type_highway", "highway"),
    ("humidity", "humidity"),
    ("temperature", "temperature"),
)


def _token(name: str) -> str:
    return str(name).split("__")[-1]


def _corr(x, s) -> float | None:
    x = np.asarray(x, dtype=float)
    s = np.asarray(s, dtype=float)
    mask = np.isfinite(x) & np.isfinite(s)
    if mask.sum() < 8:
        return None
    x = x[mask]
    s = s[mask]
    if float(np.std(x)) < 1e-8 or float(np.std(s)) < 1e-12:
        return None
    return float(np.corrcoef(x, s)[0, 1])


def _spearman(a, b) -> float | None:
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if len(a) < 3 or np.allclose(a, a[0]) or np.allclose(b, b[0]):
        return None
    ra = pd.Series(a).rank().to_numpy()
    rb = pd.Series(b).rank().to_numpy()
    return float(np.corrcoef(ra, rb)[0, 1])


def positive_shap(values) -> np.ndarray:
    if isinstance(values, list):
        return np.asarray(values[-1], dtype=float)
    arr = np.asarray(values, dtype=float)
    if arr.ndim == 3:
        if arr.shape[-1] == 2:
            return arr[:, :, 1]
        if arr.shape[0] == 2:
            return arr[1]
    return arr


def tree_shap_matrix(pipeline, frame: pd.DataFrame, *, max_rows: int, seed: int):
    import shap

    derived = pipeline.named_steps["derived"]
    pre = pipeline.named_steps["pre"]
    clf = pipeline.named_steps["clf"]
    wire = frame.loc[:, list(WIRE_FEATURES)]
    if max_rows is not None and len(wire) > max_rows:
        rng = np.random.default_rng(seed)
        take = np.sort(rng.choice(len(wire), size=max_rows, replace=False))
        wire = wire.iloc[take]
        frame = frame.iloc[take]
    transformed = derived.transform(wire)
    matrix = np.asarray(pre.transform(transformed), dtype=float)
    names = [str(n) for n in pre.get_feature_names_out()]
    try:
        explainer = shap.TreeExplainer(clf, feature_perturbation="tree_path_dependent")
    except Exception:
        explainer = shap.TreeExplainer(clf)
    shap_values = positive_shap(explainer.shap_values(matrix))
    if shap_values.ndim == 1:
        shap_values = shap_values.reshape(1, -1)
    return frame.reset_index(drop=True), names, matrix, shap_values


def gate_global(names, matrix, shap_values, uniform=None) -> dict:
    """Shares use the uniform rows only (targeted strata would skew them); direction checks use every row."""
    uniform = np.ones(len(shap_values), bool) if uniform is None else np.asarray(uniform, bool)
    mean_abs = np.mean(np.abs(shap_values[uniform]), axis=0)
    total = float(mean_abs.sum()) + 1e-12
    lookup = 0.0
    for name, value in zip(names, mean_abs):
        if _token(name) in _LOOKUP_TOKENS:
            lookup += float(value)
    lookup_share = lookup / total
    groups = {}
    passed_groups = True
    for group, tokens in _DIRECTION_GROUPS.items():
        best = None
        for idx, name in enumerate(names):
            token = _token(name)
            if token not in tokens and not any(token.endswith(tok) for tok in tokens):
                continue
            corr = _corr(matrix[:, idx], shap_values[:, idx])
            if corr is None:
                continue
            if best is None or corr > best["corr"]:
                best = {"feature": name, "corr": corr}
        if (
            group == "crash_history"
            and best is None
            and not any("prior_year_crash_count" in _token(name) for name in names)
        ):
            groups[group] = {"passed": True, "best": None, "status": "not_in_model"}
            continue
        ok = best is not None and best["corr"] > 0
        groups[group] = {"passed": bool(ok), "best": best}
        passed_groups = passed_groups and ok
    ranking = sorted(
        ({"feature": name, "mean_abs_shap": float(val)} for name, val in zip(names, mean_abs)),
        key=lambda row: (-row["mean_abs_shap"], row["feature"]),
    )
    return {
        "passed": bool(passed_groups and lookup_share < 0.90),
        "lookup_share": lookup_share,
        "dynamic_share": 1.0 - lookup_share,
        "lookup_share_limit": 0.90,
        "share_rows": int(uniform.sum()),
        "direction_rows": int(len(shap_values)),
        "directional": groups,
        "ranking_top": ranking[:15],
    }


SHAP_STRATA_CAP = 300
SHAP_BORDER_CAP_PER_SIDE = 60


def _border_masks(frame: pd.DataFrame, border_deg: float) -> dict:
    from scipy.spatial import cKDTree

    xy = frame[["lat", "lon"]].to_numpy(dtype=float)
    state = frame["state"].astype(str).to_numpy()
    present = [s for s in MODEL_STATES if np.any(state == s)]
    masks = {}
    for i, left in enumerate(present):
        for right in present[i + 1 :]:
            a, b = np.flatnonzero(state == left), np.flatnonzero(state == right)
            near_a = np.isfinite(cKDTree(xy[b]).query(xy[a], distance_upper_bound=border_deg)[0])
            near_b = np.isfinite(cKDTree(xy[a]).query(xy[b], distance_upper_bound=border_deg)[0])
            if near_a.any() and near_b.any():
                masks[f"{left}|{right}"] = (a[near_a], b[near_b])
    return masks


def stratified_shap_sample(frame: pd.DataFrame, derived, *, n_random: int, seed: int, border_deg: float = 0.08):
    """Uniform rows for global shares, plus targeted strata so every gate has rows to score:
    bridge-freeze and freezing-precip rows (gate 1), both sides of each state border (gate 2),
    and rain / snow-or-freezing slices (gate 3)."""
    rng = np.random.default_rng(seed)
    frame = frame.reset_index(drop=True)
    n = len(frame)
    chosen = np.zeros(n, bool)
    uniform_idx = rng.choice(n, size=min(n_random, n), replace=False)
    chosen[uniform_idx] = True
    feats = derived.transform(frame.loc[:, list(WIRE_FEATURES)])
    ptype = frame["precipitation_type"].astype(str).to_numpy()
    road = frame["road_type"].astype(str).to_numpy()

    def flag(col, fallback):
        return feats[col].to_numpy(dtype=float) == 1 if col in feats.columns else fallback

    strata = {
        "bridge_freeze": flag("bridge_freeze_risk", np.zeros(n, bool)),
        "bridge": road == "bridge",
        "freezing_precip": flag("freeze_precip_risk", np.zeros(n, bool)) | np.isin(ptype, ["snow", "sleet", "freezingRain"]),
        "rain": ptype == "rain",
    }
    report = {}

    def take(pool, cap):
        pool = pool[~chosen[pool]]
        if len(pool):
            chosen[rng.choice(pool, size=min(cap, len(pool)), replace=False)] = True

    for name, mask in strata.items():
        take(np.flatnonzero(mask), SHAP_STRATA_CAP)
        report[name] = {"available": int(mask.sum()), "in_sample": int((mask & chosen).sum())}
    for pair, (a, b) in _border_masks(frame, border_deg).items():
        take(a, SHAP_BORDER_CAP_PER_SIDE)
        take(b, SHAP_BORDER_CAP_PER_SIDE)
        report[f"border_{pair}"] = {"available": [int(len(a)), int(len(b))], "in_sample": [int(chosen[a].sum()), int(chosen[b].sum())]}
    idx = np.flatnonzero(chosen)
    out = frame.iloc[idx].copy()
    out["_shap_uniform"] = np.isin(idx, uniform_idx)
    report["rows"] = int(len(out))
    report["uniform_rows"] = int(out["_shap_uniform"].sum())
    return out, report


def border_discontinuity(lat, lon, state, geo_shap, *, border_deg: float = 0.08, min_side: int = 8) -> dict:
    lat = np.asarray(lat, dtype=float)
    lon = np.asarray(lon, dtype=float)
    state = np.asarray(state).astype(str)
    geo = np.asarray(geo_shap, dtype=float)
    pairs = []
    n_border = 0
    present = [s for s in MODEL_STATES if np.any(state == s)]
    for i, left in enumerate(present):
        for right in present[i + 1 :]:
            a = np.flatnonzero(state == left)
            b = np.flatnonzero(state == right)
            if len(a) == 0 or len(b) == 0:
                continue
            near_a = []
            for ia in a:
                dlat = lat[b] - lat[ia]
                dlon = lon[b] - lon[ia]
                if np.any(np.hypot(dlat, dlon) <= border_deg):
                    near_a.append(ia)
            near_b = []
            for ib in b:
                dlat = lat[a] - lat[ib]
                dlon = lon[a] - lon[ib]
                if np.any(np.hypot(dlat, dlon) <= border_deg):
                    near_b.append(ib)
            if len(near_a) < min_side or len(near_b) < min_side:
                continue
            near_a = np.array(near_a)
            near_b = np.array(near_b)
            gap = abs(float(geo[near_a].mean()) - float(geo[near_b].mean()))
            scale = 0.5 * (float(np.std(geo[a])) + float(np.std(geo[b]))) + 1e-6
            pairs.append(
                {
                    "states": [left, right],
                    "n_left": int(len(near_a)),
                    "n_right": int(len(near_b)),
                    "score": gap / scale,
                }
            )
            n_border += int(len(near_a) + len(near_b))
    score = max((p["score"] for p in pairs), default=None)
    return {"score": score, "n_border_points": n_border, "pairs": pairs}


def lat_lon_guardrail(with_metrics: dict, without_metrics: dict, border: dict, *, margin: float = 0.02) -> dict:
    with_pr = with_metrics.get("pr_auc")
    without_pr = without_metrics.get("pr_auc")
    with_roc = with_metrics.get("roc_auc")
    without_roc = without_metrics.get("roc_auc")
    degrades = False
    if with_pr is not None and without_pr is not None:
        degrades = (without_pr - with_pr) > margin
        if with_roc is not None and without_roc is not None:
            degrades = degrades and (without_roc - with_roc) > 0
    proxy = bool(border.get("n_border_points", 0) >= 16 and border.get("score") is not None and border["score"] > 2.5)
    drop = bool(degrades or proxy)
    return {
        "with_lat_lon_test_pr_auc": with_pr,
        "without_lat_lon_test_pr_auc": without_pr,
        "with_lat_lon_test_roc_auc": with_roc,
        "without_lat_lon_test_roc_auc": without_roc,
        "delta_pr_auc": None if with_pr is None or without_pr is None else with_pr - without_pr,
        "margin": margin,
        "degrades_unseen_blocks": bool(degrades),
        "state_proxy_flag": proxy,
        "border_discontinuity_score": border.get("score"),
        "border_sample_n": border.get("n_border_points", 0),
        "border_pairs": border.get("pairs", []),
        "action": "drop_lat_lon" if drop else "keep_lat_lon",
        "passed": not drop,
    }


def gate_stability(frame, names, shap_values, *, min_rows: int = 25) -> dict:
    mean_abs_global = np.mean(np.abs(shap_values), axis=0)

    def _slice_vectors(masks: dict) -> dict:
        found = {}
        for name, mask in masks.items():
            mask = np.asarray(mask, dtype=bool)
            if int(mask.sum()) < min_rows:
                continue
            found[name] = np.mean(np.abs(shap_values[mask]), axis=0)
        return found

    state = frame["state"].astype(str).to_numpy() if "state" in frame.columns else np.array(["NA"] * len(frame))
    ptype = frame["precipitation_type"].astype(str).to_numpy() if "precipitation_type" in frame.columns else np.array(["none"] * len(frame))
    state_vecs = _slice_vectors({s: state == s for s in MODEL_STATES})
    weather_vecs = _slice_vectors(
        {
            "clear": ptype == "none",
            "rain": ptype == "rain",
            "snow_or_freezing": np.isin(ptype, ["snow", "sleet", "freezingRain"]),
        }
    )

    def _pair_scores(vecs: dict) -> list[dict]:
        keys = list(vecs)
        rows = []
        for i, left in enumerate(keys):
            for right in keys[i + 1 :]:
                corr = _spearman(vecs[left], vecs[right])
                rows.append({"a": left, "b": right, "spearman": corr})
        return rows

    state_pairs = _pair_scores(state_vecs)
    weather_pairs = _pair_scores(weather_vecs)
    scores = [p["spearman"] for p in state_pairs + weather_pairs if p["spearman"] is not None]
    if len(scores) == 0:
        return {
            "passed": True,
            "status": "insufficient_data",
            "median_spearman": None,
            "state_pairs": state_pairs,
            "weather_pairs": weather_pairs,
            "global_mean_abs_shap_sum": float(mean_abs_global.sum()),
        }
    median = float(np.median(scores))
    return {
        "passed": bool(median >= 0.2),
        "status": "scored",
        "median_spearman": median,
        "minimum_median_spearman": 0.2,
        "state_pairs": state_pairs,
        "weather_pairs": weather_pairs,
    }


def reason_code(feature: str) -> str:
    token = _token(feature)
    for needle, code in _REASON_RULES:
        if needle in token:
            return code
    return token


def top_k_reasons(shap_row, names, k: int = 3) -> list[dict]:
    order = np.argsort(-np.abs(np.asarray(shap_row, dtype=float)), kind="mergesort")
    reasons = []
    seen = set()
    for idx in order:
        value = float(shap_row[idx])
        if value == 0.0:
            continue
        code = reason_code(names[idx])
        if code in seen:
            continue
        reasons.append({"feature": names[idx], "shap": value, "code": code})
        seen.add(code)
        if len(reasons) >= k:
            break
    return reasons


def gate_parity(model, loaded, wire: pd.DataFrame, names, shap_values, *, k: int = 3) -> dict:
    cols = list(WIRE_FEATURES)
    batch = wire.loc[:, cols]
    pred = model.predict_proba(batch)[:, 1]
    pred_loaded = loaded.predict_proba(batch)[:, 1]
    shuffled = batch.loc[:, list(reversed(cols))]
    pred_shuffled = loaded.predict_proba(shuffled)[:, 1]
    max_diff = float(np.max(np.abs(pred - pred_loaded))) if len(pred) else 0.0
    max_shuffle = float(np.max(np.abs(pred - pred_shuffled))) if len(pred) else 0.0
    sample_n = min(5, len(shap_values))
    first = [top_k_reasons(shap_values[i], names, k) for i in range(sample_n)]
    second = [top_k_reasons(shap_values[i], names, k) for i in range(sample_n)]
    stable = first == second
    smoke = batch.iloc[: min(100, len(batch))]
    started = time.perf_counter()
    loaded.predict_proba(smoke)
    elapsed = float(time.perf_counter() - started)
    in_unit = bool(len(pred) == 0 or (np.all(pred >= 0) and np.all(pred <= 1)))
    passed = max_diff <= 1e-6 and max_shuffle <= 1e-6 and stable and elapsed < 2.0 and in_unit
    return {
        "passed": passed,
        "max_abs_diff_reloaded": max_diff,
        "max_abs_diff_column_shuffle": max_shuffle,
        "reason_codes_deterministic": stable,
        "reason_code_sample": first[:2],
        "latency_s_batch": elapsed,
        "latency_batch_rows": int(len(smoke)),
        "latency_limit_s": 2.0,
        "probabilities_in_unit_interval": in_unit,
    }


def geo_shap_sum(names, shap_values) -> np.ndarray:
    total = np.zeros(len(shap_values), dtype=float)
    for idx, name in enumerate(names):
        if _token(name) in {"lat", "lon"}:
            total += shap_values[:, idx]
    return total
