"""超参数选择与过拟合控制 (tuning.py)

回答"模型参数依据何在、如何防止训练不足/过拟合":
  1) 决策树:5 折交叉验证扫描 max_depth(3..15 + 无限制),以 Macro-F1 选最优,
     输出"交叉验证深度选择"曲线(含 ±1 标准差误差棒)。
  2) 随机森林:在 (n_estimators × max_depth) 网格上做 CV 搜索,以 Macro-F1 选优。
  3) 留出集诊断:75%/25% 分层划分,报告训练集 vs 测试集 Macro-F1 / 准确率,
     用"训练-测试差距"量化过拟合,佐证 min_samples_leaf / max_depth / class_weight 的设置。

为适配单核 + 16 万行,调参在分层子样本(config.TUNE_MAX_ROWS)上进行;
这一规模的曲线形状与最优点对全量稳健。
"""
from __future__ import annotations

if __package__ in {None, ""}:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import config as C
    from src import data_io, labels as L, features as F
    from src import cn_font as FT
    from src import cn_labels as CN
else:
    from . import config as C
    from . import data_io, labels as L, features as F
    from . import cn_font as FT
    from . import cn_labels as CN

import argparse
import json
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.model_selection import cross_val_score, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.metrics import f1_score, accuracy_score

warnings.filterwarnings("ignore")
PALETTE = C.PALETTE


def _subsample(df: pd.DataFrame, target: str, n: int) -> pd.DataFrame:
    sub = df.dropna(subset=[target])
    if n and len(sub) > n:
        frac = n / len(sub)
        sub = sub.groupby(target, group_keys=False, observed=True).sample(
            frac=frac, random_state=C.RANDOM_SEED)
    return sub


def _xy(df, task):
    X, y, feats = F.get_xy(df, task)
    return X, y, feats, F.make_preprocessor(feats)


def depth_curve(df, task) -> tuple[pd.DataFrame, object]:
    """决策树 max_depth 交叉验证曲线。返回 (曲线表, 最佳depth)。"""
    target, classes = L.TASKS[task]
    sub = _subsample(df, target, C.TUNE_MAX_ROWS)
    X, y, feats, pre = _xy(sub, task)
    min_class = int(y.value_counts().min())
    cv = StratifiedKFold(n_splits=min(5, min_class), shuffle=True, random_state=C.RANDOM_SEED)
    rows = []
    for d in C.DT_DEPTH_GRID:
        clf = DecisionTreeClassifier(max_depth=d, class_weight="balanced",
                                     min_samples_leaf=20, random_state=C.RANDOM_SEED)
        pipe = Pipeline([("pre", pre), ("clf", clf)])
        sc = cross_val_score(pipe, X, y, cv=cv, scoring="f1_macro", n_jobs=-1)
        rows.append({"max_depth": (d if d is not None else 99),
                     "mean_f1": float(sc.mean()), "std_f1": float(sc.std())})
    cur = pd.DataFrame(rows)
    best = cur.loc[cur["mean_f1"].idxmax(), "max_depth"]
    best_depth = None if best == 99 else int(best)
    cur.to_csv(C.TAB_DIR / f"tuning_depth_{task}.csv", index=False)
    return cur, best_depth


def plot_depth_curve(cur: pd.DataFrame, best_depth, task: str):
    xs = [str(int(d)) if d != 99 else "无限制" for d in cur["max_depth"]]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.errorbar(range(len(xs)), cur["mean_f1"], yerr=cur["std_f1"],
                marker="o", color=PALETTE[0], capsize=3)
    bx = best_depth if best_depth is not None else 99
    bi = list(cur["max_depth"]).index(bx)
    ax.axvline(bi, color=PALETTE[3], ls="--",
               label=f"最优深度 = {'无限制' if best_depth is None else best_depth}")
    ax.set_xticks(range(len(xs)))
    ax.set_xticklabels(xs, fontproperties=FT.FP)
    ax.set_xlabel("决策树最大深度 max_depth", fontproperties=FT.FP)
    ax.set_ylabel("Macro-F1(5 折交叉验证)", fontproperties=FT.FP)
    FT.title(ax, f"交叉验证选择决策树深度 · {CN.task_cn(task)}任务")
    ax.legend(prop=FT.FP)
    fig.tight_layout()
    p = C.FIG_DIR / f"T1_depth_{task}.png"
    fig.savefig(p, dpi=C.FIGURE_DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"  [fig] {p.name}")


def rf_grid(df, task) -> tuple[pd.DataFrame, dict]:
    target, _ = L.TASKS[task]
    sub = _subsample(df, target, min(C.TUNE_MAX_ROWS, 15000))
    X, y, feats, pre = _xy(sub, task)
    min_class = int(y.value_counts().min())
    cv = StratifiedKFold(n_splits=min(3, min_class), shuffle=True, random_state=C.RANDOM_SEED)
    rows = []
    for n_est in C.RF_GRID["n_estimators"]:
        for md in C.RF_GRID["max_depth"]:
            clf = RandomForestClassifier(
                n_estimators=n_est, max_depth=md, min_samples_leaf=12,
                max_features="sqrt", class_weight="balanced",
                n_jobs=-1, random_state=C.RANDOM_SEED)
            pipe = Pipeline([("pre", pre), ("clf", clf)])
            sc = cross_val_score(pipe, X, y, cv=cv, scoring="f1_macro", n_jobs=-1)
            rows.append({"n_estimators": n_est,
                         "max_depth": (md if md is not None else "无限制"),
                         "mean_f1": float(sc.mean()), "std_f1": float(sc.std())})
    g = pd.DataFrame(rows).sort_values("mean_f1", ascending=False).reset_index(drop=True)
    g.to_csv(C.TAB_DIR / f"tuning_rf_grid_{task}.csv", index=False)
    best = g.iloc[0].to_dict()
    return g, best


def holdout_gap(df, task, best_depth, best_rf) -> dict:
    """75/25 分层留出集:训练集 vs 测试集 Macro-F1,量化过拟合。"""
    target, classes = L.TASKS[task]
    sub = _subsample(df, target, max(C.TUNE_MAX_ROWS, 30000))
    X, y, feats, pre = _xy(sub, task)
    Xtr, Xte, ytr, yte = train_test_split(
        X, y, test_size=0.25, random_state=C.RANDOM_SEED, stratify=y)
    rf_md = None if best_rf.get("max_depth") in ("无限制", None) else int(best_rf["max_depth"])
    models = {
        "决策树 (CART)": DecisionTreeClassifier(
            max_depth=best_depth, min_samples_leaf=20, class_weight="balanced",
            random_state=C.RANDOM_SEED),
        "随机森林 (RF)": RandomForestClassifier(
            n_estimators=int(best_rf.get("n_estimators", 300)), max_depth=rf_md,
            min_samples_leaf=12, max_features="sqrt", class_weight="balanced",
            n_jobs=-1, random_state=C.RANDOM_SEED),
        "梯度提升 (HistGB)": HistGradientBoostingClassifier(
            max_iter=300, learning_rate=0.06, max_leaf_nodes=31,
            l2_regularization=1.0, class_weight="balanced", random_state=C.RANDOM_SEED),
    }
    out = {}
    for name, clf in models.items():
        pipe = Pipeline([("pre", pre), ("clf", clf)])
        pipe.fit(Xtr, ytr)
        f1_tr = f1_score(ytr, pipe.predict(Xtr), average="macro")
        f1_te = f1_score(yte, pipe.predict(Xte), average="macro")
        acc_tr = accuracy_score(ytr, pipe.predict(Xtr))
        acc_te = accuracy_score(yte, pipe.predict(Xte))
        out[name] = {"train_macro_f1": round(float(f1_tr), 4),
                     "test_macro_f1": round(float(f1_te), 4),
                     "gap_macro_f1": round(float(f1_tr - f1_te), 4),
                     "train_acc": round(float(acc_tr), 4),
                     "test_acc": round(float(acc_te), 4)}
    return out


def _selected_tasks(tasks: tuple[str, ...] | list[str] | None = None) -> tuple[str, ...]:
    chosen = tuple(tasks or C.TASKS_TO_RUN)
    invalid = [task for task in chosen if task not in L.TASKS]
    if invalid:
        raise ValueError(f"Unknown task(s): {invalid}. Valid tasks: {tuple(L.TASKS)}")
    return chosen


def run_tuning(tasks: tuple[str, ...] | list[str] | None = None) -> dict:
    tasks = _selected_tasks(tasks)
    df = L.build_all_labels(data_io.load_data())
    summary = {}
    for task in tasks:
        print(f"\n=== 调参: {task} ===")
        cur, best_depth = depth_curve(df, task)
        plot_depth_curve(cur, best_depth, task)
        print(f"  决策树最优 max_depth = {best_depth}")
        g, best_rf = rf_grid(df, task)
        print(f"  随机森林最优 = n_estimators={best_rf['n_estimators']}, "
              f"max_depth={best_rf['max_depth']} (CV macroF1={best_rf['mean_f1']:.3f})")
        gap = holdout_gap(df, task, best_depth, best_rf)
        for m, v in gap.items():
            print(f"    {m}: 训练F1={v['train_macro_f1']} 测试F1={v['test_macro_f1']} "
                  f"差距={v['gap_macro_f1']}")
        lc = learning_curve_plot(df, task, model_kind="histgb")
        summary[task] = {"dt_best_depth": best_depth,
                         "rf_best": {k: best_rf[k] for k in ("n_estimators", "max_depth", "mean_f1")},
                         "holdout_gap": gap,
                         "learning_curve": lc}
    sp = C.TAB_DIR / "tuning_summary.json"
    merged = {}
    if sp.exists():
        try: merged = json.loads(sp.read_text(encoding="utf-8"))
        except Exception: merged = {}
    merged.update(summary)
    # 固定任务顺序
    ordered = {k: merged[k] for k in ("literacy", "risk", "resilience") if k in merged}
    sp.write_text(json.dumps(ordered, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n[tuning] 已保存 tuning_summary.json 与 T1_depth_*.png / tuning_*_*.csv")
    return summary

def learning_curve_plot(df, task, model_kind="histgb"):
    """训练集规模 vs 训练/验证 Macro-F1。曲线收敛=数据量已足够;若验证仍上升=训练不足。"""
    from sklearn.model_selection import learning_curve
    from sklearn.ensemble import HistGradientBoostingClassifier
    target, classes = L.TASKS[task]
    sub = _subsample(df, target, min(C.TUNE_MAX_ROWS, 15000))
    X, y, feats, pre = _xy(sub, task)
    if model_kind == "cart":
        clf = DecisionTreeClassifier(max_depth=6, min_samples_leaf=20,
                                     class_weight="balanced", random_state=C.RANDOM_SEED)
        mname = "决策树"
    else:
        clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.06,
                                             max_leaf_nodes=31, l2_regularization=1.0,
                                             class_weight="balanced", random_state=C.RANDOM_SEED)
        mname = "梯度提升"
    pipe = Pipeline([("pre", pre), ("clf", clf)])
    min_class = int(y.value_counts().min())
    cv = min(3, min_class)
    sizes, train_sc, val_sc = learning_curve(
        pipe, X, y, cv=cv, scoring="f1_macro", n_jobs=-1,
        train_sizes=np.linspace(0.1, 1.0, 6))
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(sizes, train_sc.mean(1), "o-", color=PALETTE[3], label="训练集")
    ax.fill_between(sizes, train_sc.mean(1)-train_sc.std(1), train_sc.mean(1)+train_sc.std(1),
                    color=PALETTE[3], alpha=.12)
    ax.plot(sizes, val_sc.mean(1), "s-", color=PALETTE[0], label="交叉验证")
    ax.fill_between(sizes, val_sc.mean(1)-val_sc.std(1), val_sc.mean(1)+val_sc.std(1),
                    color=PALETTE[0], alpha=.12)
    ax.set_xlabel("训练样本量", fontproperties=FT.FP)
    ax.set_ylabel("Macro-F1", fontproperties=FT.FP)
    FT.title(ax, f"学习曲线 · {CN.task_cn(task)}({mname})")
    ax.legend(prop=FT.FP)
    fig.tight_layout()
    p = C.FIG_DIR / f"T4_learning_{task}.png"
    fig.savefig(p, dpi=C.FIGURE_DPI, bbox_inches="tight"); plt.close(fig)
    gap = float(train_sc.mean(1)[-1] - val_sc.mean(1)[-1])
    slope = float(val_sc.mean(1)[-1] - val_sc.mean(1)[-2])
    print(f"  [fig] {p.name}  末端训练-验证差={gap:.3f}, 验证末段斜率={slope:.4f}")
    return {"final_train": float(train_sc.mean(1)[-1]), "final_val": float(val_sc.mean(1)[-1]),
            "end_slope": slope}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run tuning diagnostics for one or more NFCS tasks."
    )
    parser.add_argument(
        "tasks",
        nargs="*",
        choices=tuple(L.TASKS),
        help="Optional task subset to tune. Defaults to the tasks configured in src.config.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_tuning(tuple(args.tasks) or None)
