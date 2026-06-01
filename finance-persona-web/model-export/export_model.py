"""Export the current calibrated LightGBM pipelines to browser-readable JSON."""
from __future__ import annotations

import argparse
import json
import math
import sys
import warnings
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import config as C  # noqa: E402
from src import persona as P  # noqa: E402
from src.predict_persona import FIELD_SPECS  # noqa: E402

TASKS = ("literacy", "risk", "resilience")
TASK_TARGETS = {
    "literacy": "lit_class",
    "risk": "risk_class",
    "resilience": "resilience_class",
}
TASK_CN = {
    "literacy": "金融素养",
    "risk": "风险偏好",
    "resilience": "财务韧性",
}
DEFAULT_OUTPUT = WEB_DIR / "public" / "model.json"
DEFAULT_META_OUTPUT = WEB_DIR / "public" / "model-meta.json"
DEFAULT_CASES = WEB_DIR / "model-export" / "export" / "validation_cases.json"


def _jsonable(value: Any) -> Any:
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    if isinstance(value, (list, tuple, np.ndarray)):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    return value


def _opts(mapping: dict[str, int]) -> list[dict[str, Any]]:
    return [{"value": int(value), "label": label} for label, value in mapping.items()]


def _age_opts() -> list[dict[str, Any]]:
    labels = {
        1: "18-24 岁",
        2: "25-34 岁",
        3: "35-44 岁",
        4: "45-54 岁",
        5: "55-64 岁",
        6: "65 岁及以上",
    }
    return [{"value": value, "label": label} for value, label in labels.items()]


def _credit_card_opts() -> list[dict[str, Any]]:
    labels = {
        7: "没有(0 张)",
        1: "1 张",
        2: "2-3 张",
        3: "4-8 张",
        4: "9-12 张",
        5: "13-20 张",
        6: "21 张及以上",
    }
    return [{"value": value, "label": label} for value, label in labels.items()]


def _range_opts(minimum: int, maximum: int) -> list[dict[str, Any]]:
    return [{"value": value, "label": str(value)} for value in range(minimum, maximum + 1)]


def _feature_spec_map() -> dict[str, dict[str, Any]]:
    return {spec["feature"]: spec for spec in FIELD_SPECS if spec.get("feature")}


def _export_features(metrics: dict[str, Any]) -> list[dict[str, Any]]:
    spec_by_feature = _feature_spec_map()
    features: list[dict[str, Any]] = []
    for field in metrics["literacy"]["features"]:
        spec = spec_by_feature[field]
        kind = spec["kind"]
        if kind == "choice":
            opts = _opts(spec["mapping"])
            ui_type = "categorical"
        elif kind == "age":
            opts = _age_opts()
            ui_type = "numeric"
        elif kind == "credit_cards":
            opts = _credit_card_opts()
            ui_type = "numeric"
        elif kind == "int_range":
            opts = _range_opts(spec["min"], spec["max"])
            ui_type = "numeric"
        else:
            raise ValueError(f"Unsupported web field kind for {field}: {kind}")
        features.append({
            "field": field,
            "type": ui_type,
            "q": spec["prompt"],
            "section": spec["section"],
            "opts": opts,
        })
    return features


def _export_preprocessor(pre) -> dict[str, Any]:
    num_pipe = pre.named_transformers_["num"]
    cat_pipe = pre.named_transformers_["cat"]
    raw_num_cols = list(pre.transformers_[0][2])
    raw_cat_cols = list(pre.transformers_[1][2])
    num_stats = num_pipe.named_steps["impute"].statistics_
    cat_stats = cat_pipe.named_steps["impute"].statistics_
    num_keep = [not pd.isna(stat) for stat in num_stats]
    cat_keep = [not pd.isna(stat) for stat in cat_stats]
    num_cols = [col for col, keep in zip(raw_num_cols, num_keep) if keep]
    cat_cols = [col for col, keep in zip(raw_cat_cols, cat_keep) if keep]
    return {
        "feature_names": [str(x) for x in pre.get_feature_names_out()],
        "numeric": {
            "columns": num_cols,
            "impute": _jsonable([stat for stat, keep in zip(num_stats, num_keep) if keep]),
            "mean": _jsonable(num_pipe.named_steps["scale"].mean_),
            "scale": _jsonable(num_pipe.named_steps["scale"].scale_),
        },
        "categorical": {
            "columns": cat_cols,
            "impute": [str(x) for x, keep in zip(cat_stats, cat_keep) if keep],
            "categories": [[str(x) for x in cats] for cats in cat_pipe.named_steps["onehot"].categories_],
        },
    }


def _export_tree_node(node: dict[str, Any]) -> Any:
    if "leaf_value" in node:
        return float(node["leaf_value"])
    if node.get("decision_type") != "<=":
        raise ValueError(f"Only numeric <= LightGBM splits are supported, got {node.get('decision_type')!r}")
    return [
        int(node["split_feature"]),
        float(node["threshold"]),
        1 if node.get("default_left", True) else 0,
        _export_tree_node(node["left_child"]),
        _export_tree_node(node["right_child"]),
    ]


def _export_booster(clf) -> dict[str, Any]:
    dump = clf.booster_.dump_model()
    raw_dim = int(dump.get("num_class") or 1)
    return {
        "raw_dim": raw_dim,
        "objective": str(getattr(clf, "objective_", "") or getattr(clf, "objective", "")),
        "classes": [str(c) for c in clf.classes_],
        "trees": [_export_tree_node(tree["tree_structure"]) for tree in dump["tree_info"]],
    }


def _export_calibrators(calibrators) -> list[dict[str, list[float]]]:
    out = []
    for calibrator in calibrators:
        out.append({
            "x": _jsonable(calibrator.X_thresholds_),
            "y": _jsonable(calibrator.y_thresholds_),
        })
    return out


def _export_task(task: str, metrics: dict[str, Any]) -> dict[str, Any]:
    model_path = ROOT / "models" / f"{task}_main.pkl"
    model = joblib.load(model_path)
    folds = []
    for calibrated in model.calibrated_classifiers_:
        estimator = calibrated.estimator
        pre = estimator.named_steps["pre"]
        clf = estimator.named_steps["clf"]
        folds.append({
            "preprocess": _export_preprocessor(pre),
            "booster": _export_booster(clf),
            "calibrators": _export_calibrators(calibrated.calibrators),
        })

    info = metrics[task]
    return {
        "name": TASK_CN[task],
        "target": info["target"],
        "classes": [str(c) for c in model.classes_],
        "model": info["main_model"],
        "n": int(info["n"]),
        "n_full": int(info["n_full"]),
        "n_features": int(info["n_features"]),
        "features": list(info["features"]),
        "n_by_year": info["n_by_year"],
        "class_prior": info["class_prior"],
        "metrics": {
            "oof": info["oof_metrics"],
            "confusion_matrix": info["confusion_matrix"],
        },
        "folds": folds,
    }


def _persona_grid() -> dict[str, Any]:
    pct_by_name: dict[str, float] = {}
    table_path = ROOT / "paper" / "tables" / "persona_grid_distribution.csv"
    if table_path.exists():
        table = pd.read_csv(table_path)
        pct_by_name = {str(row.persona): float(row.pct) for row in table.itertuples(index=False)}

    grid = {}
    for (lit, risk), (cn, en, desc) in P.PERSONA_GRID.items():
        meta = P.PERSONA_META[cn]
        grid[f"{lit}|{risk}"] = {
            "name_cn": cn,
            "name_en": en,
            "desc": desc,
            "emblem": meta["emblem"],
            "emoji": meta["emoji"],
            "color": meta["color"],
            "tagline": meta["tagline"],
            "long": meta["long"],
            "pct": pct_by_name.get(cn),
        }
    return grid


def _build_model() -> dict[str, Any]:
    metrics_path = ROOT / "models" / "metrics.json"
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    return {
        "version": 2,
        "kind": "calibrated_lightgbm_pipeline",
        "generated_from": {
            "metrics": "models/metrics.json",
            "models": [f"models/{task}_main.pkl" for task in TASKS],
        },
        "meta": {
            "sample_n": 160967,
            "resilience_n": 120441,
            "years": [2009, 2012, 2015, 2018, 2021, 2024],
            "cv": "5 折 out-of-fold",
            "feature_count": len(metrics["literacy"]["features"]),
        },
        "features": _export_features(metrics),
        "tasks": {task: _export_task(task, metrics) for task in TASKS},
        "persona_grid": _persona_grid(),
        "resilience_levels": {
            "脆弱": {"label": "脆弱", "desc": "应急缓冲较薄,需优先建立 3 个月应急金、理清债务。"},
            "韧性充足": {"label": "韧性充足", "desc": "具备较好的抗风险缓冲,可稳步推进投资与长期规划。"},
        },
    }


def _build_meta(model: dict[str, Any]) -> dict[str, Any]:
    tasks = {}
    for task, info in model["tasks"].items():
        tasks[task] = {key: value for key, value in info.items() if key != "folds"}
    return {
        "version": model["version"],
        "kind": "calibrated_lightgbm_pipeline_meta",
        "generated_from": model["generated_from"],
        "meta": model["meta"],
        "features": model["features"],
        "tasks": tasks,
        "persona_grid": model["persona_grid"],
        "resilience_levels": model["resilience_levels"],
    }


def _prepare_for_model(df: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    out = df.reindex(columns=features).copy()
    for col in out.columns:
        if col in C.NUMERIC_FEATURES:
            out[col] = pd.to_numeric(out[col], errors="coerce")
        else:
            cleaned = []
            for value in out[col].to_numpy(dtype=object, copy=False):
                if pd.isna(value):
                    cleaned.append(np.nan)
                else:
                    try:
                        number = float(value)
                        text = str(int(number)) if np.isfinite(number) and number.is_integer() else str(value)
                    except (TypeError, ValueError):
                        text = str(value)
                    text = text.strip()
                    cleaned.append(text if text else np.nan)
            out[col] = pd.Series(cleaned, index=out.index, dtype=object)
    return out


def _write_validation_cases(path: Path, n_cases: int) -> None:
    if n_cases <= 0:
        return
    metrics = json.loads((ROOT / "models" / "metrics.json").read_text(encoding="utf-8"))
    features = list(metrics["literacy"]["features"])
    df = pd.read_csv(ROOT / "data" / "processed" / "nfcs_2009_2024_tracking_with_labels.csv", low_memory=False)
    valid = df.dropna(subset=[TASK_TARGETS[t] for t in TASKS]).sample(n=n_cases, random_state=42)
    prepared = _prepare_for_model(valid, features)
    models = {task: joblib.load(ROOT / "models" / f"{task}_main.pkl") for task in TASKS}
    cases = []
    for idx in prepared.index:
        row = prepared.loc[[idx]]
        answers = {}
        for feature, value in valid.loc[idx, features].items():
            if pd.isna(value):
                answers[feature] = None
            elif feature not in C.NUMERIC_FEATURES:
                try:
                    number = float(value)
                    answers[feature] = int(number) if np.isfinite(number) and number.is_integer() else str(value)
                except (TypeError, ValueError):
                    answers[feature] = str(value).strip()
            elif isinstance(value, np.generic):
                answers[feature] = value.item()
            else:
                answers[feature] = value
        predictions = {}
        for task, model in models.items():
            probs = model.predict_proba(row)[0].tolist()
            classes = [str(c) for c in model.classes_]
            label = classes[int(np.argmax(probs))]
            predictions[task] = {"classes": classes, "probs": probs, "label": label}
        cases.append({"answers": _jsonable(answers), "predictions": _jsonable(predictions)})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"cases": cases}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export current calibrated LightGBM web model.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--meta-output", type=Path, default=DEFAULT_META_OUTPUT)
    parser.add_argument("--validation-cases", type=int, default=200)
    parser.add_argument("--validation-output", type=Path, default=DEFAULT_CASES)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=UserWarning)
        model = _build_model()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(model, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        meta = _build_meta(model)
        args.meta_output.parent.mkdir(parents=True, exist_ok=True)
        args.meta_output.write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        _write_validation_cases(args.validation_output, args.validation_cases)
    size_mb = args.output.stat().st_size / 1024 / 1024
    meta_kb = args.meta_output.stat().st_size / 1024
    print(f"[export_model] wrote {args.output} ({size_mb:.1f} MB)")
    print(f"[export_model] wrote {args.meta_output} ({meta_kb:.1f} KB)")
    if args.validation_cases:
        print(f"[export_model] wrote {args.validation_output} ({args.validation_cases} cases)")


if __name__ == "__main__":
    main()
