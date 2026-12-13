import pandas as pd

from foreroute_ml.labels import attach_labels


def test_injury_plus_label():
    df = pd.DataFrame({"severity": ["K", "A", "B", "C", "I", "O", "U"]})
    out = attach_labels(df)
    assert list(out["label_all"]) == [1] * 7
    assert list(out["label_injury_plus"]) == [1, 1, 1, 1, 1, 0, 0]
