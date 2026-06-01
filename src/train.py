"""Train and persist the three NFCS supervised models."""
from __future__ import annotations

if __package__ in {None, ""}:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import config as C
    from src import data_io, evaluate as E, features as F, labels as L, models as M
else:
    from . import config as C
    from . import data_io, evaluate as E, features as F, labels as L, models as M

import argparse
import json
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline

warnings.filterwarnings("ignore")


def _selected_tasks(tasks: tuple[str, ...] | list[str] | None = None) -> tuple[str, ...]:
    chosen = tuple(tasks or C.TASKS_TO_RUN)
    invalid = [task for task in chosen if task not in L.TASKS]
    if invalid:
        raise ValueError(f"Unknown task(s): {invalid}. Valid tasks: {tuple(L.TASKS)}")
    return chosen


def _labels_output_path():
    if C.USE_REAL_DATA:
        return data_io.labels_path(C.NFCS_YEAR, C.NFCS_SCOPE)
    return C.DATA_SYNTH / "nfcs_with_labels.csv"


def _cv_predict_proba(pipe, X, y, classes, n_splits=C.N_SPLITS):
    min_class = int(y.value_counts().min())
    splits = min(n_splits, min_class)
    if splits < 2:
        raise ValueError("not enough samples per class for cross validation")
    skf = StratifiedKFold(n_splits=splits, shuffle=True, random_state=C.RANDOM_SEED)
    proba = cross_val_predict(pipe, X, y, cv=skf, method="predict_proba", n_jobs=-1)
    order = np.array(sorted(pd.unique(y)))
    col_index = [list(order).index(c) for c in classes if c in order]
    proba = proba[:, col_index]
    pred = np.array(classes)[proba.argmax(1)]
    return proba, pred


def train_task(df: pd.DataFrame, task: str) -> dict:
    target, classes = L.TASKS[task]
    # 全量可用行数(去除该任务标签缺失)
    n_full = int(df[target].notna().sum()) if target in df.columns else int(len(df))
    # 单核 + 大样本:可选分层子采样训练(FIT_MAX_ROWS>0 时生效;默认 0=全量)
    fit_df = df
    if C.FIT_MAX_ROWS and n_full > C.FIT_MAX_ROWS:
        valid = df.dropna(subset=[target])
        fit_df = valid.groupby(target, group_keys=False, observed=True).sample(
            frac=C.FIT_MAX_ROWS / len(valid), random_state=C.RANDOM_SEED)
        print(f"  [subsample] {task}: 全量 {n_full:,} -> 训练用分层子样本 {len(fit_df):,} "
              f"(FIT_MAX_ROWS={C.FIT_MAX_ROWS})")
    X, y, feats = F.get_xy(fit_df, task)
    pre = F.make_preprocessor(feats)
    zoo = M.get_model_zoo()

    print(f"\n=== task={task} target={target} classes={classes} n={len(X):,} features={len(feats)} ===")
    rows = []
    per_model_oof = {}
    for name, clf in zoo.items():
        pipe = Pipeline([("pre", pre), ("clf", clf)])
        try:
            proba, pred = _cv_predict_proba(pipe, X, y, classes)
        except Exception as ex:
            print(f"  [skip] {name}: {ex}")
            continue
        met = E.compute_metrics(y.values, pred, proba, classes)
        met["model"] = name
        rows.append(met)
        per_model_oof[name] = (proba, pred)
        print(
            f"  {name:<18} macroF1={met['macro_f1']:.3f} "
            f"balAcc={met['balanced_accuracy']:.3f} ROCAUC={met.get('roc_auc', float('nan')):.3f}"
        )

    if not rows:
        raise RuntimeError(f"No model successfully trained for task={task}")
    cmp_df = pd.DataFrame(rows).set_index("model")
    cmp_df.to_csv(C.TAB_DIR / f"model_comparison_{task}.csv")

    main_name = M.primary_model_name(zoo)
    if main_name not in cmp_df.index:
        main_name = cmp_df["macro_f1"].idxmax()
    print(f"  -> main model: {main_name}")

    main_clf = M.get_model_zoo()[main_name]
    base_pipe = Pipeline([("pre", pre), ("clf", main_clf)])
    cal_splits = min(C.CALIBRATION_MAX_CV, int(y.value_counts().min()))
    if cal_splits >= 2:
        calibrated = CalibratedClassifierCV(base_pipe, method="isotonic", cv=cal_splits)
        calibrated.fit(X, y)
    else:
        calibrated = base_pipe.fit(X, y)

    main_proba, main_pred = per_model_oof[main_name]
    main_metrics = E.compute_metrics(y.values, main_pred, main_proba, classes)
    cm = E.confusion(y.values, main_pred, classes).tolist()
    joblib.dump(calibrated, C.MODELS_DIR / f"{task}_main.pkl")

    if "TRACK" in df.columns:
        valid_years = pd.to_numeric(df.loc[X.index, "TRACK"], errors="coerce")
        n_by_year = {str(int(k)): int(v) for k, v in valid_years.value_counts().sort_index().items()}
    else:
        n_by_year = {}

    artifact = {
        "task": task,
        "target": target,
        "classes": classes,
        "n": int(len(X)),
        "n_full": n_full,
        "n_by_year": n_by_year,
        "n_features": int(len(feats)),
        "features": feats,
        "data_signature": data_io.data_signature(df.loc[X.index], feats),
        "main_model": main_name,
        "oof_metrics": main_metrics,
        "confusion_matrix": cm,
        "class_prior": y.value_counts(normalize=True).round(4).to_dict(),
    }
    return {
        "artifact": artifact,
        "comparison": cmp_df,
        "oof": per_model_oof,
        "X": X,
        "y": y,
        "classes": classes,
        "feats": feats,
        "preprocessor": pre,
    }


def main(tasks: tuple[str, ...] | list[str] | None = None):
    tasks = _selected_tasks(tasks)
    print("=" * 80)
    print("[train] Runtime configuration summary")
    for key, value in C.runtime_summary().items():
        print(f"  - {key}: {value}")
    print(f"  - RESOLVED_TASKS: {tasks}")
    print(f"  - MODEL_BACKEND: {M.backend_summary()}")
    print("=" * 80)

    df = L.build_all_labels(data_io.load_data())
    labels_out = _labels_output_path()
    df.to_csv(labels_out, index=False)

    metrics_path = C.MODELS_DIR / "metrics.json"
    params_path = C.MODELS_DIR / "params.json"
    # 合并已有结果(支持分任务多次运行累积,不丢失其它任务)
    all_metrics = {}
    params = {}
    if metrics_path.exists():
        try:
            all_metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        except Exception:
            all_metrics = {}
    if params_path.exists():
        try:
            params = json.loads(params_path.read_text(encoding="utf-8"))
        except Exception:
            params = {}

    for task in tasks:
        res = train_task(df, task)
        all_metrics[task] = res["artifact"]
        params[task] = {
            "main_model": res["artifact"]["main_model"],
            "n_features": res["artifact"]["n_features"],
            "data_signature": res["artifact"]["data_signature"],
        }
        with open(metrics_path, "w", encoding="utf-8") as f:
            json.dump(all_metrics, f, ensure_ascii=False, indent=2)
        with open(params_path, "w", encoding="utf-8") as f:
            json.dump(params, f, ensure_ascii=False, indent=2)
        print(f"[train] saved task={task} -> metrics.json / {task}_main.pkl")
    return all_metrics


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Train and persist the NFCS supervised models for one or more tasks."
    )
    parser.add_argument(
        "tasks",
        nargs="*",
        choices=tuple(L.TASKS),
        help="Optional task subset to train. Defaults to the tasks configured in src.config.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    main(tuple(args.tasks) or None)
