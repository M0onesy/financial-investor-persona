"""Build supervised labels from NFCS survey responses."""
from __future__ import annotations

if __package__ in {None, ""}:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import config as C
    from src import data_io
else:
    from . import config as C
    from . import data_io

import numpy as np
import pandas as pd


def _num(df: pd.DataFrame, col: str) -> pd.Series:
    if col not in df.columns:
        return pd.Series(np.nan, index=df.index, dtype="float64")
    return pd.to_numeric(df[col], errors="coerce")


def literacy_score(df: pd.DataFrame) -> pd.Series:
    """Big-5 correct count, 0..5. DK/refused/blank responses count incorrect."""
    correct = np.zeros(len(df), dtype=int)
    for q, key in C.LIT_ANSWER_KEY.items():
        ans = _num(df, q)
        correct += (ans == key).astype(int).values
    return pd.Series(correct, index=df.index, name="lit_score")


def literacy_label(df: pd.DataFrame) -> pd.Series:
    return literacy_score(df).map(C.lit_bucket).astype("category").rename("lit_class")


def risk_label_sxs(df: pd.DataFrame) -> pd.Series:
    j2 = _num(df, C.RISK_VAR_SXS)
    valid = j2.where(j2.between(1, 10))
    return valid.map(C.risk_bucket).astype("category").rename("risk_class")


def risk_label_investor(df: pd.DataFrame) -> pd.Series:
    b10 = _num(df, "B10")
    return b10.map(C.B10_TO_RISK).astype("category").rename("risk_class_inv")


def resilience_observed_mask(df: pd.DataFrame) -> pd.Series:
    """Rows with enough observed components to create a real resilience label."""
    j20_ok = _num(df, "J20").isin([1, 2, 3, 4])
    j5_ok = _num(df, "J5").isin([1, 2])
    j4_ok = _num(df, "J4").isin([1, 2, 3])
    g20_ok = _num(df, "G20").isin([1, 2])
    return (j20_ok & j5_ok & j4_ok & g20_ok).rename("resilience_observed")


def resilience_score(df: pd.DataFrame) -> pd.Series:
    """
    0-100 resilience score.

    Labels require all four components to be observed. Missing or invalid
    components produce NA instead of an artificial neutral label.
    """
    j20_raw = _num(df, "J20")
    j20 = j20_raw.map({1: 1.0, 2: 0.66, 3: 0.33, 4: 0.0})
    j5 = _num(df, "J5").map({1: 1.0, 2: 0.0})
    j4 = _num(df, "J4").map({1: 0.0, 2: 0.5, 3: 1.0})
    g20 = _num(df, "G20").map({1: 0.0, 2: 1.0})
    score = 100.0 * (0.50 * j20 + 0.20 * j5 + 0.15 * j4 + 0.15 * g20)
    score = score.where(resilience_observed_mask(df))
    return score.rename("resilience_score")


def resilience_label(df: pd.DataFrame) -> pd.Series:
    s = resilience_score(df)
    lab = pd.Series(pd.NA, index=df.index, dtype="object", name="resilience_class")
    lab.loc[s.notna() & (s >= C.RES_BINARY_CUTOFF)] = "韧性充足"
    lab.loc[s.notna() & (s < C.RES_BINARY_CUTOFF)] = "脆弱"
    return lab.astype("category")


def build_all_labels(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["lit_score"] = literacy_score(df)
    out["lit_class"] = literacy_label(df)
    out["risk_class"] = risk_label_sxs(df)
    out["resilience_observed"] = resilience_observed_mask(df)
    out["resilience_score"] = resilience_score(df)
    out["resilience_class"] = resilience_label(df)
    if "B10" in df.columns:
        out["risk_class_inv"] = risk_label_investor(df)
    return out


TASKS = {
    "literacy": ("lit_class", C.LIT_CLASSES),
    "risk": ("risk_class", C.RISK_CLASSES),
    "resilience": ("resilience_class", C.RES_CLASSES),
}


if __name__ == "__main__":
    d = build_all_labels(data_io.load_data())
    print("rows:", len(d))
    if "TRACK" in d.columns:
        print("rows by year:\n", d["TRACK"].value_counts(dropna=False).sort_index())
    print("literacy distribution:\n", d["lit_class"].value_counts(normalize=True).round(3))
    print("risk distribution:\n", d["risk_class"].value_counts(normalize=True).round(3))
    print("resilience observed rows:", int(d["resilience_class"].notna().sum()))
    print("resilience distribution:\n", d["resilience_class"].value_counts(normalize=True).round(3))
    print("resilience score mean:", round(d["resilience_score"].mean(), 1))
