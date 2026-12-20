import numpy as np
import pytest

from foreroute_ml.calibration import DIRECTION, LEVELS, StarThresholds, fit, share_table, stars_for


def _thr(method="pooled_quantile", **fit_kw):
    rng = np.random.default_rng(0)
    p = rng.beta(2, 5, 9000)
    states = rng.choice(["ME", "MA", "CT", "VT", "RI"], p.size)
    f = fit(method, p, states, **fit_kw)
    rule = "segment_state" if f["state_cuts"] else None
    return StarThresholds("t1", "m", "1", method, f["cuts"], state_cuts=f["state_cuts"], cross_state_rule=rule).validate(), p, states


@pytest.mark.parametrize("method", ["pooled_quantile", "per_state_quantile"])
def test_monotonic_all_levels(method):
    """Higher risk probability must never yield a higher star rating."""
    t, _, _ = _thr(method)
    grid = np.linspace(0, 1, 5001)
    for st in ["ME", "MA", "CT", "VT", "RI"]:
        s = [t.rate([g], [st]) for g in grid]
        assert all(b <= a for a, b in zip(s, s[1:]))
        assert set(s) == set(LEVELS)


def test_pooled_quantile_shares_near_uniform():
    t, p, _ = _thr()
    shares = share_table(p, t)
    assert all(abs(v - 1 / 9) < 0.01 for v in shares.values())


def test_cut_boundary_goes_down():
    cuts = [0.1 * k for k in range(1, 9)]
    assert stars_for(0.1, cuts) == 4.5
    assert stars_for(0.0999, cuts) == 5.0
    assert stars_for(1.0, cuts) == 1.0


def test_higher_stars_safer_extremes():
    cuts = [0.1 * k for k in range(1, 9)]
    assert stars_for(0.0, cuts) == 5.0
    assert stars_for(0.79, cuts) == 1.5
    assert stars_for(1.0, cuts) == 1.0
    assert DIRECTION == "higher_stars_safer"


def test_roundtrip_and_validation():
    t, _, _ = _thr("fixed_cutoffs", cuts=[0.1 * k for k in range(1, 9)])
    loaded = StarThresholds.from_json(t.to_json())
    assert loaded.cuts == t.cuts
    assert loaded.direction == DIRECTION
    with pytest.raises(ValueError):
        StarThresholds("t", "m", "1", "fixed_cutoffs", [0.2, 0.1, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]).validate()
    with pytest.raises(ValueError):
        StarThresholds("t", "m", "1", "fixed_cutoffs", [0.1] * 7).validate()
    with pytest.raises(ValueError):
        StarThresholds(
            "t", "m", "1", "fixed_cutoffs", [0.1 * k for k in range(1, 9)], direction="higher_stars_harder"
        ).validate()


def test_max_aggregator_route():
    t = StarThresholds("t", "m", "1", "fixed_cutoffs", [0.1 * k for k in range(1, 9)]).validate()
    assert t.rate([0.05, 0.42, 0.2]) == 3.0
    assert t.rate([0.05, 0.05, 0.05]) == 5.0
    assert t.rate([0.05, 0.95, 0.2]) == 1.0
