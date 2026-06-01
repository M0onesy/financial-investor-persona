"""Feature engineering helpers for NFCS supervised tasks."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from . import config as C


def _normalise_missing(X: pd.DataFrame) -> pd.DataFrame:
    out = X.replace(r"^\s*$", np.nan, regex=True)
    # Real NFCS data often contains pandas.NA from earlier cleaning steps.
    # Convert them to plain np.nan so sklearn imputers can consume them reliably.
    return out.replace({pd.NA: np.nan})


def _clean_categorical(series: pd.Series) -> pd.Series:
    """Normalize categorical cells without using pandas string accessors.

    On Windows, large NFCS tracking tables triggered access violations inside
    pandas' vectorized string routines (`.str.strip()` and similar). A small
    Python-level pass is slower but much more robust for this project scale.
    """
    cleaned = []
    for value in series.to_numpy(dtype=object, copy=False):
        if pd.isna(value):
            cleaned.append(np.nan)
            continue
        value = str(value).strip()
        cleaned.append(value if value else np.nan)
    return pd.Series(cleaned, index=series.index, dtype=object)


def make_preprocessor(feature_cols: list[str]) -> ColumnTransformer:
    num = [c for c in feature_cols if c in C.NUMERIC_FEATURES]
    cat = [c for c in feature_cols if c in C.CATEGORICAL_FEATURES]

    num_pipe = Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
    ])
    cat_pipe = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer(
        [("num", num_pipe, num), ("cat", cat_pipe, cat)],
        remainder="drop",
        verbose_feature_names_out=True,
    )


def get_xy(df: pd.DataFrame, task: str):
    target = {"literacy": "lit_class", "risk": "risk_class", "resilience": "resilience_class"}[task]
    feats = C.features_for(task)
    feats = [c for c in feats if c in df.columns and not df[c].replace(r"^\s*$", np.nan, regex=True).isna().all()]
    sub = df.dropna(subset=[target]).copy()
    X = _normalise_missing(sub[feats].copy())
    numeric_cols = [c for c in feats if c in C.NUMERIC_FEATURES]
    categorical_cols = [c for c in feats if c in C.CATEGORICAL_FEATURES]
    for col in numeric_cols:
        X[col] = pd.to_numeric(X[col], errors="coerce")
    for col in categorical_cols:
        X[col] = _clean_categorical(X[col])
    y = sub[target].astype(str)
    return X, y, feats
