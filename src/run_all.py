"""End-to-end NFCS pipeline: data, labels, training, explanation, and figures."""
from __future__ import annotations
if __package__ in {None, ""}:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import config as C
    from src import data_io, explain as EX, features as F, labels as L, models as M, persona as P, train as TR, visualize as V
    from src import make_persona_assets as MPA, tree_report as TRP, tuning as TU
else:
    from . import config as C
    from . import data_io, explain as EX, features as F, labels as L, models as M, persona as P, train as TR, visualize as V
    from . import make_persona_assets as MPA, tree_report as TRP, tuning as TU
import argparse
import json
import warnings
import joblib
import numpy as np
import pandas as pd
warnings.filterwarnings("ignore")


def _selected_tasks(tasks: tuple[str, ...] | list[str] | None = None) -> tuple[str, ...]:
    chosen = tuple(tasks or C.TASKS_TO_RUN)
    invalid = [task for task in chosen if task not in L.TASKS]
    if invalid:
        raise ValueError(f"Unknown task(s): {invalid}. Valid tasks: {tuple(L.TASKS)}")
    return chosen


def _artifacts_match_current_data(metrics: dict, df: pd.DataFrame, tasks: tuple[str, ...]) -> bool:
    for task in tasks:
        if task not in metrics:
            return False
        X, _, feats = F.get_xy(df, task)
        expected = data_io.data_signature(df.loc[X.index], feats)
        found = metrics[task].get("data_signature")
        if found != expected:
            return False
    return True


def _safe_mode(series: pd.Series):
    m = series.dropna().mode()
    return m.iloc[0] if len(m) else 0


def _print_runtime_summary(tasks: tuple[str, ...]) -> None:
    print("=" * 80)
    print("[run_all] Runtime configuration summary")
    for key, value in C.runtime_summary().items():
        print(f"  - {key}: {value}")
    print(f"  - RESOLVED_TASKS: {tasks}")
    print(f"  - MODEL_BACKEND: {M.backend_summary()}")
    print("=" * 80)


def _labels_output_path() -> pd.io.common.FilePath:
    if C.USE_REAL_DATA:
        return data_io.labels_path(C.NFCS_YEAR, C.NFCS_SCOPE)
    return C.DATA_SYNTH / "nfcs_with_labels.csv"


def _required_model_paths(tasks: tuple[str, ...]) -> list:
    return [C.MODELS_DIR / f"{task}_main.pkl" for task in tasks]


def _load_metrics(metrics_path) -> dict:
    if not metrics_path.exists():
        return {}
    return json.loads(metrics_path.read_text(encoding="utf-8"))


def _load_existing_importance(tasks: tuple[str, ...]) -> dict[str, pd.DataFrame]:
    out: dict[str, pd.DataFrame] = {}
    missing: list[str] = []
    for task in tasks:
        path = C.TAB_DIR / f"importance_{task}.csv"
        if not path.exists():
            missing.append(str(path))
            continue
        out[task] = pd.read_csv(path)
    if missing:
        joined = "\n".join(missing)
        raise FileNotFoundError(
            "RUN_GLOBAL_IMPORTANCE=False but requested importance artifacts are missing.\n"
            "Please enable RUN_GLOBAL_IMPORTANCE=True or provide these files:\n"
            f"{joined}"
        )
    return out


def _local_whatif_path():
    return C.TAB_DIR / "local_whatif_resilience.csv"


def _load_resilience_bundle(df: pd.DataFrame) -> tuple[object, pd.DataFrame, pd.Series]:
    model_path = C.MODELS_DIR / "resilience_main.pkl"
    if not model_path.exists():
        raise FileNotFoundError(
            "Resilience model is required for the current stage, but "
            f"{model_path} does not exist. Please enable RUN_TRAINING or provide the model artifact."
        )
    Xr, yr, _ = F.get_xy(df, "resilience")
    if Xr.empty:
        raise RuntimeError("No valid resilience rows are available for explanation/figure generation.")
    return joblib.load(model_path), Xr, yr


def _validate_figure_requirements(figures: tuple[str, ...], tasks: tuple[str, ...]) -> None:
    valid = {f"F{i}" for i in range(1, 17)}
    unknown = [fig for fig in figures if fig not in valid]
    if unknown:
        raise ValueError(f"Unknown figure id(s): {unknown}. Valid figure ids: {sorted(valid)}")

    if "F7" in figures:
        missing = [str(C.TAB_DIR / f"model_comparison_{task}.csv") for task in tasks if not (C.TAB_DIR / f"model_comparison_{task}.csv").exists()]
        if missing:
            raise FileNotFoundError(
                "Figure F7 requires model comparison tables. Please run training first or restore these files:\n"
                + "\n".join(missing)
            )

    if "F9" in figures and not (C.MODELS_DIR / "metrics.json").exists():
        raise FileNotFoundError("Figure F9 requires models/metrics.json. Please run training first.")

    if "F11" in figures:
        missing = [str(C.TAB_DIR / f"importance_{task}.csv") for task in tasks if not (C.TAB_DIR / f"importance_{task}.csv").exists()]
        if missing and not C.RUN_GLOBAL_IMPORTANCE:
            raise FileNotFoundError(
                "Figure F11 requires importance tables, but RUN_GLOBAL_IMPORTANCE=False and these files are missing:\n"
                + "\n".join(missing)
            )

    if any(fig in figures for fig in ("F8", "F10", "F12")) and not (C.MODELS_DIR / "resilience_main.pkl").exists():
        raise FileNotFoundError(
            "Figures F8/F10/F12 require models/resilience_main.pkl. "
            "Please enable RUN_TRAINING or provide the trained resilience model."
        )


def main(tasks: tuple[str, ...] | list[str] | None = None):
    tasks = _selected_tasks(tasks)
    figures = C.selected_figures()
    _print_runtime_summary(tasks)

    print("[run_all] Stage 1/5 - loading data from raw / processed cache")
    df = data_io.load_data()

    print("[run_all] Stage 2/5 - building supervised labels")
    df = L.build_all_labels(df)
    labels_out = _labels_output_path()
    df.to_csv(labels_out, index=False)
    print(f"[run_all] labels cached to {labels_out}")

    metrics_path = C.MODELS_DIR / "metrics.json"
    current_metrics = _load_metrics(metrics_path)
    required_models = _required_model_paths(tasks)
    have_required_models = all(path.exists() for path in required_models) and metrics_path.exists()
    artifacts_match = have_required_models and _artifacts_match_current_data(current_metrics, df, tasks)

    print("[run_all] Stage 3/5 - training or reusing models")
    trained_this_run = False
    if C.RUN_TRAINING:
        if C.RETRAIN:
            print("[run_all] RETRAIN=True, forcing model retraining.")
            TR.main(tasks)
            trained_this_run = True
        elif not have_required_models:
            print("[run_all] required model artifacts are missing, training from scratch.")
            TR.main(tasks)
            trained_this_run = True
        elif not artifacts_match:
            print("[run_all] existing models do not match current data signature, retraining.")
            TR.main(tasks)
            trained_this_run = True
        else:
            print("[run_all] existing models match current data; reusing artifacts.")
    else:
        if not have_required_models:
            missing = [str(path) for path in required_models if not path.exists()]
            if not metrics_path.exists():
                missing.append(str(metrics_path))
            raise FileNotFoundError(
                "RUN_TRAINING=False but required model artifacts are missing.\n"
                "Please set RUN_TRAINING=True or provide these files:\n"
                + "\n".join(missing)
            )
        if not artifacts_match:
            raise RuntimeError(
                "RUN_TRAINING=False, but existing model artifacts do not match the current data configuration.\n"
                "Please enable RUN_TRAINING=True or RETRAIN=True to rebuild matching models."
            )
        print("[run_all] RUN_TRAINING=False and artifacts match current data; proceeding with reuse.")

    metrics = _load_metrics(metrics_path)

    print("[run_all] Stage 4/5 - explanations")
    imp_dict: dict[str, pd.DataFrame] = {}
    if C.RUN_GLOBAL_IMPORTANCE:
        if not trained_this_run and artifacts_match:
            try:
                imp_dict = _load_existing_importance(tasks)
                print("[explain] reusing existing importance tables.")
                for task in tasks:
                    print(f"  {task}: top3 = {list(imp_dict[task]['feature'][:3])}")
            except FileNotFoundError:
                print("[explain] importance tables missing; recomputing permutation importance...")
        if not imp_dict:
            print("[explain] computing permutation importance...")
            for task in tasks:
                model = joblib.load(C.MODELS_DIR / f"{task}_main.pkl")
                X, y, _ = F.get_xy(df, task)
                sample_n = min(C.IMPORTANCE_SAMPLE_SIZE, len(X))
                idx = np.random.RandomState(C.RANDOM_SEED).choice(len(X), sample_n, replace=False)
                imp = EX.global_importance(model, X.iloc[idx], y.iloc[idx])
                imp.to_csv(C.TAB_DIR / f"importance_{task}.csv", index=False)
                imp_dict[task] = imp
                print(f"  {task}: top3 = {list(imp['feature'][:3])}")
    elif C.RUN_FIGURES and "F11" in figures:
        print("[explain] RUN_GLOBAL_IMPORTANCE=False, reusing existing importance tables for F11.")
        imp_dict = _load_existing_importance(tasks)

    if C.RUN_LOCAL_WHATIF:
        local_path = _local_whatif_path()
        if not trained_this_run and artifacts_match and local_path.exists():
            cached = pd.read_csv(local_path)
            print("[explain] reusing existing local what-if table.")
            if not cached.empty:
                print(f"  top={list(cached['feature'][:3])}")
        else:
            print("[explain] computing local what-if for resilience...")
            res_model, Xr, _ = _load_resilience_bundle(df)
            sample_idx = min(max(C.LOCAL_WHATIF_SAMPLE_INDEX, 0), len(Xr) - 1)
            baseline = {
                col: (pd.to_numeric(Xr[col], errors="coerce").median() if col in C.NUMERIC_FEATURES else _safe_mode(Xr[col]))
                for col in Xr.columns
            }
            x0 = Xr.iloc[[sample_idx]]
            base_p, contrib = EX.local_whatif(res_model, x0, None, baseline)
            contrib.rename("delta").rename_axis("feature").reset_index().to_csv(local_path, index=False)
            print(f"[explain] sample={sample_idx} P(resilient)={base_p:.3f}; top={list(contrib.index[:3])}")

    print("[run_all] Stage 5/5 - figures and tables")
    if C.RUN_FIGURES:
        _validate_figure_requirements(figures, tasks)
        print(f"[viz] generating figures: {', '.join(figures)}")

        resilience_bundle = None
        if any(fig in figures for fig in ("F8", "F10", "F12")):
            resilience_bundle = _load_resilience_bundle(df)
        figure_dispatch = {
            "F1": lambda: V.f1_concept(),
            "F2": lambda: V.f2_big5(df),
            "F3": lambda: V.f3_risk(df),
            "F4": lambda: V.f4_fragility(df),
            "F5": lambda: V.f5_corr(df),
            "F6": lambda: V.f6_missing(df),
            "F7": lambda: V.f7_model_comparison(),
            "F8": lambda: V.f8_roc_pr(resilience_bundle[0], resilience_bundle[1], resilience_bundle[2], C.RES_CLASSES, task="resilience"),
            "F9": lambda: V.f9_confusion(),
            "F10": lambda: V.f10_calibration(resilience_bundle[0], resilience_bundle[1], resilience_bundle[2], C.RES_CLASSES),
            "F11": lambda: V.f11_importance(imp_dict),
            "F12": lambda: V.f12_pdp(resilience_bundle[0], resilience_bundle[1], C.RES_CLASSES, task="resilience"),
            "F13": lambda: V.f13_trend(df),
            "F14": lambda: V.f14_grid(df),
            "F15": lambda: V.f15_class_distribution(df),
            "F16": lambda: V.f16_resilience_score(df),
        }
        for figure in figures:
            figure_dispatch[figure]()
    else:
        print("[viz] RUN_FIGURES=False, skipping paper figure generation.")

    # ---- 附加分析阶段:超参选择 / 决策树报告 / 人格图鉴 ----
    if C.RUN_TUNING:
        print("[run_all] 附加阶段 - 超参选择(交叉验证深度曲线 + RF网格 + 训练/测试差距)")
        try:
            TU.run_tuning(tasks)
        except Exception as e:
            print(f"  [tuning] 跳过: {e}")
    if C.RUN_TREE_REPORT:
        print("[run_all] 附加阶段 - 决策树可视化与按题目/选项重要性")
        try:
            TRP.run_tree_report(tasks)
        except Exception as e:
            print(f"  [tree_report] 跳过: {e}")
    if C.RUN_PERSONA_ASSETS:
        print("[run_all] 附加阶段 - 生成人格图标与九宫格图鉴")
        try:
            MPA.run()
        except Exception as e:
            print(f"  [persona_assets] 跳过: {e}")

    if C.EXPORT_PERSONA_GRID_TABLE:
        grid = P.grid_distribution(df)
        grid.to_csv(C.TAB_DIR / "persona_grid_distribution.csv", index=False)
        print("[run_all] exported persona grid table to paper/tables/persona_grid_distribution.csv")

    metrics = _load_metrics(metrics_path)
    print("\n" + "=" * 80)
    print("Done. Main-model out-of-fold metrics:")
    for task in tasks:
        if task not in metrics:
            continue
        info = metrics[task]
        m = info["oof_metrics"]
        print(
            f"  {task:<11} model={info['main_model']:<18} n={info['n']:<7} "
            f"macroF1={m['macro_f1']:.3f} balAcc={m['balanced_accuracy']:.3f} "
            f"ROCAUC={m.get('roc_auc', float('nan')):.3f}"
        )
    print("Artifacts: data/processed/*.csv, models/*.pkl, models/metrics.json, paper/figures/F*.png, paper/tables/*.csv")
    print("=" * 80)
    return metrics


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the end-to-end NFCS pipeline for one or more tasks."
    )
    parser.add_argument(
        "tasks",
        nargs="*",
        choices=tuple(L.TASKS),
        help="Optional task subset to run. Defaults to the tasks configured in src.config.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    main(tuple(args.tasks) or None)
