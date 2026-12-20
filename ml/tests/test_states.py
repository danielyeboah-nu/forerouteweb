import pandas as pd

from foreroute_ml.states import _coarse_severity, SPECS


def test_coarse_severity():
    s = pd.Series(["Property damage only (none injured)", "Non-fatal injury", "Fatal injury", "Injury",
                   "Injury of any type (Serious, Minor, Possible)", "Fatal (Kill)", "Property Damage Only", "Unknown", None])
    assert list(_coarse_severity(s)) == ["O", "I", "K", "I", "I", "K", "O", "U", "U"]


def test_vt_domestic_is_not_wild():
    r = pd.DataFrame({"Animal": ["Deer", "Domestic", "None/Other", None, "Wild"]})
    assert list(SPECS["VT"].animal(r)) == ["deer", "domestic", "none", "none", "other_wild"]
