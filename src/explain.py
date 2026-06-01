"""
可解释性 (explain.py)
=====================
- 全局:置换重要性(permutation importance);若安装 shap 则额外算 TreeSHAP。
- 局部:what-if 消融解释(把某特征置为基线/众数,看预测概率变化),
  与浏览器端解释思路一致,任何模型都适用。
- 交互:部分依赖图 PDP(由 visualize.py 调用)。
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from . import config as C

try:
    import shap
    HAS_SHAP = True
except Exception:
    HAS_SHAP = False


def global_importance(model, X, y, n_repeats: int | None = None, top: int | None = None) -> pd.DataFrame:
    """置换重要性(模型无关、稳健)。返回 top 特征。"""
    n_repeats = C.IMPORTANCE_N_REPEATS if n_repeats is None else n_repeats
    top = C.IMPORTANCE_TOP_K if top is None else top
    r = permutation_importance(model, X, y, n_repeats=n_repeats,
                               random_state=C.RANDOM_SEED, scoring="f1_macro")
    imp = pd.DataFrame({"feature": X.columns,
                        "importance": r.importances_mean,
                        "std": r.importances_std})
    return imp.sort_values("importance", ascending=False).head(top).reset_index(drop=True)


def local_whatif(model, x_row: pd.DataFrame, target_class: str | None, baseline: dict, top: int | None = None):
    """
    局部解释:对 x_row,逐特征置为 baseline 值,测 P(target_class) 变化。
    delta>0 表示该特征把"属于 target_class 的概率"推高了。
    """
    target_class = C.LOCAL_WHATIF_TARGET_CLASS if target_class is None else target_class
    top = C.LOCAL_WHATIF_TOP_K if top is None else top
    classes = list(model.classes_)
    ci = classes.index(target_class)
    base_p = float(model.predict_proba(x_row)[0][ci])
    deltas = {}
    for col in x_row.columns:
        if col not in baseline:
            continue
        xx = x_row.copy()
        xx.iloc[0, xx.columns.get_loc(col)] = baseline[col]
        p = float(model.predict_proba(xx)[0][ci])
        deltas[col] = base_p - p
    s = pd.Series(deltas).sort_values(key=lambda v: v.abs(), ascending=False)
    return base_p, s.head(top)


def shap_global(model, X_sample, max_display=15):
    """若安装 shap,返回 (explainer, shap_values);否则 None。"""
    if not HAS_SHAP:
        return None
    try:
        explainer = shap.Explainer(model.predict_proba, X_sample)
        sv = explainer(X_sample)
        return explainer, sv
    except Exception:
        return None
