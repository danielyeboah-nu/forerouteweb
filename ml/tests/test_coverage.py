from foreroute_ml.coverage import MIN_COVERAGE_FRACTION, route_coverage


def test_eighty_percent_rule():
    r = route_coverage([80, 20], [True, False])
    assert r["coverage_fraction"] == 0.8
    assert r["in_coverage"] is True
    assert r["reason"] == "ok"
    r = route_coverage([79, 21], [True, False])
    assert r["coverage_fraction"] == 0.79
    assert r["in_coverage"] is False
    assert r["reason"] == "out_of_coverage"


def test_nh_only_route_is_out():
    r = route_coverage([10_000], [False])
    assert r["coverage_fraction"] == 0.0
    assert r["reason"] == "out_of_coverage"


def test_threshold_constant():
    assert MIN_COVERAGE_FRACTION == 0.80
