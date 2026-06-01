"""Model zoo used for the three NFCS classification tasks."""
from __future__ import annotations

from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier

from . import config as C

try:
    from lightgbm import LGBMClassifier
    HAS_LGBM = True
except Exception:
    HAS_LGBM = False

try:
    from xgboost import XGBClassifier
    HAS_XGB = True
except Exception:
    HAS_XGB = False


def get_model_zoo() -> dict:
    zoo = {
        "逻辑回归 (LR)": LogisticRegression(**C.LR_PARAMS),
        "决策树 (CART)": DecisionTreeClassifier(**C.CART_PARAMS),
        "随机森林 (RF)": RandomForestClassifier(**C.RF_PARAMS),
    }
    if HAS_LGBM and C.ENABLE_LIGHTGBM:
        zoo["LightGBM"] = LGBMClassifier(**C.LGBM_PARAMS)
    # XGBoost cannot reliably fit non-ASCII string labels across versions. Keep
    # it opt-in for robustness; HistGB remains the stable default fallback.
    if HAS_XGB and C.ENABLE_XGBOOST:
        zoo["XGBoost"] = XGBClassifier(**C.XGB_PARAMS)
    zoo["梯度提升 (HistGB)"] = HistGradientBoostingClassifier(**C.HISTGB_PARAMS)
    return zoo


def primary_model_name(zoo: dict) -> str:
    for name in C.PRIMARY_MODEL_PRIORITY:
        if name in zoo:
            return name
    return list(zoo)[-1]


def backend_summary() -> str:
    if HAS_LGBM and C.ENABLE_LIGHTGBM:
        gb = "LightGBM"
    else:
        gb = "sklearn HistGradientBoosting"
    if HAS_LGBM and C.ENABLE_LIGHTGBM:
        lgb = "enabled"
    elif HAS_LGBM:
        lgb = "installed-disabled"
    else:
        lgb = "not-installed"
    xgb = "enabled" if HAS_XGB and C.ENABLE_XGBOOST else ("installed-disabled" if HAS_XGB else "not-installed")
    return f"gradient backend = {gb} | LightGBM={lgb} XGBoost={xgb}"
