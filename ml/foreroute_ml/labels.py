"""Label columns for the NE training set (CONTRACT §2.4)."""
import pandas as pd

INJURY_PLUS = frozenset({"K", "A", "B", "C", "I"})


def attach_labels(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["label_all"] = 1
    out["label_injury_plus"] = out["severity"].isin(INJURY_PLUS).astype("int8")
    return out
