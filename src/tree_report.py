"""决策树可视化与特征重要性 (tree_report.py)

镜像参考范例的"模型可解释性"章节,但全部使用中文字段标签:
  1) 训练一棵选定深度的 CART(主任务,默认金融素养),输出前 3 层决策树结构图;
  2) 决策树/随机森林的特征重要性 —— 同时给出"按选项(独热)"与"按题目汇总"两种视角;
  3) 决策树规则可直接转成网页端 if-else,适合轻量部署。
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
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.tree import DecisionTreeClassifier, plot_tree
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline

PALETTE = C.PALETTE


def _fit_on_subsample(df, task, model, n=40000):
    target, classes = L.TASKS[task]
    sub = df.dropna(subset=[target])
    if len(sub) > n:
        sub = sub.groupby(target, group_keys=False, observed=True).sample(
            frac=n / len(sub), random_state=C.RANDOM_SEED)
    X, y, feats = F.get_xy(sub, task)
    pre = F.make_preprocessor(feats)
    pipe = Pipeline([("pre", pre), ("clf", model)])
    pipe.fit(X, y)
    feat_names = pipe.named_steps["pre"].get_feature_names_out()
    return pipe, X, y, feat_names, classes


def tree_visualization(df, task=None, depth_for_viz=3):
    """前 depth_for_viz 层决策树结构图(中文特征名)。"""
    task = task or C.TREE_VIZ_TASK
    bd = _best_depth(task)
    clf = DecisionTreeClassifier(max_depth=bd, min_samples_leaf=20,
                                 class_weight="balanced", random_state=C.RANDOM_SEED)
    pipe, X, y, feat_names, classes = _fit_on_subsample(df, task, clf)
    tree = pipe.named_steps["clf"]
    cn_names = [CN.pretty_ohe_feature(f) for f in feat_names]

    fig, ax = plt.subplots(figsize=(16, 8))
    plot_tree(tree, max_depth=depth_for_viz, feature_names=cn_names,
              class_names=[str(c) for c in tree.classes_], filled=True, rounded=True,
              fontsize=9, ax=ax, impurity=False, proportion=True)
    # 套用中文字体到所有文本
    for t in ax.texts:
        t.set_fontproperties(FT.FP)
    FT.title(ax, f"决策树结构(前 {depth_for_viz} 层)· {CN.task_cn(task)}任务", fontsize=15)
    fig.tight_layout()
    p = C.FIG_DIR / f"T2_tree_{task}.png"
    fig.savefig(p, dpi=C.FIGURE_DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"  [fig] {p.name}  (深度={tree.get_depth()}, 叶节点={tree.get_n_leaves()})")
    return tree


def importance_views(df, task=None, model_kind="rf"):
    """特征重要性:按选项(Top15)+ 按题目汇总。model_kind in {'rf','cart'}。"""
    task = task or C.TREE_VIZ_TASK
    if model_kind == "cart":
        model = DecisionTreeClassifier(max_depth=6, min_samples_leaf=20,
                                       class_weight="balanced", random_state=C.RANDOM_SEED)
        tag = "决策树"
    else:
        model = RandomForestClassifier(n_estimators=300, max_depth=12, min_samples_leaf=12,
                                       max_features="sqrt", class_weight="balanced",
                                       n_jobs=-1, random_state=C.RANDOM_SEED)
        tag = "随机森林"
    pipe, X, y, feat_names, classes = _fit_on_subsample(df, task, model)
    imp = pipe.named_steps["clf"].feature_importances_

    # 按选项
    opt = pd.DataFrame({"feature": [CN.pretty_ohe_feature(f) for f in feat_names],
                        "importance": imp}).sort_values("importance", ascending=False)
    opt.to_csv(C.TAB_DIR / f"importance_option_{tag}_{task}.csv", index=False)
    # 按题目汇总
    agg = CN.aggregate_importance_by_field(feat_names, imp)
    field_df = pd.DataFrame(agg, columns=["题目", "importance"])
    field_df.to_csv(C.TAB_DIR / f"importance_field_{tag}_{task}.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))
    top_opt = opt.head(15).iloc[::-1]
    axes[0].barh(range(len(top_opt)), top_opt["importance"], color=PALETTE[0])
    axes[0].set_yticks(range(len(top_opt)))
    axes[0].set_yticklabels(top_opt["feature"], fontproperties=FT.FP, fontsize=9)
    FT.title(axes[0], f"{tag}·按选项的重要性(Top15)")
    top_field = field_df.head(12).iloc[::-1]
    axes[1].barh(range(len(top_field)), top_field["importance"], color=PALETTE[2])
    axes[1].set_yticks(range(len(top_field)))
    axes[1].set_yticklabels(top_field["题目"], fontproperties=FT.FP, fontsize=10)
    FT.title(axes[1], f"{tag}·按题目汇总的重要性")
    fig.tight_layout()
    p = C.FIG_DIR / f"T3_importance_{tag}_{task}.png"
    fig.savefig(p, dpi=C.FIGURE_DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"  [fig] {p.name}  按题目Top3: {[r[0] for r in agg[:3]]}")
    return field_df


def _selected_tasks(tasks: tuple[str, ...] | list[str] | None = None) -> tuple[str, ...]:
    chosen = tuple(tasks or C.TASKS_TO_RUN)
    invalid = [task for task in chosen if task not in L.TASKS]
    if invalid:
        raise ValueError(f"Unknown task(s): {invalid}. Valid tasks: {tuple(L.TASKS)}")
    return chosen


def run_tree_report(tasks: tuple[str, ...] | list[str] | None = None, full=True):
    """tasks=None 时对配置中的任务各出一套;full=True 额外出各类别报告与规则导出。"""
    tasks = _selected_tasks(tasks)
    df = L.build_all_labels(data_io.load_data())
    for tk in tasks:
        print(f"=== 决策树报告 · {CN.task_cn(tk)} ===")
        tree_visualization(df, tk, depth_for_viz=3)
        importance_views(df, tk, model_kind="cart")
        importance_views(df, tk, model_kind="rf")
        if full:
            perclass_report(df, tk)
            export_rules(df, tk)
    print("[tree_report] 完成 T2/T3/T5 与 decision_rules_*.txt")





def _best_depth(task, default=6):
    import json
    p = C.TAB_DIR / "tuning_summary.json"
    if p.exists():
        try:
            d = json.loads(p.read_text(encoding="utf-8")).get(task, {})
            bd = d.get("dt_best_depth", default)
            return None if bd in ("无限制", None) else int(bd)
        except Exception:
            pass
    return default


def perclass_report(df, task):
    """75/25 留出集上 决策树/随机森林/梯度提升 的各类别 precision/recall/F1。"""
    from sklearn.model_selection import train_test_split
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import classification_report
    target, classes = L.TASKS[task]
    sub = df.dropna(subset=[target])
    if len(sub) > 40000:
        sub = sub.groupby(target, group_keys=False, observed=True).sample(
            frac=40000 / len(sub), random_state=C.RANDOM_SEED)
    X, y, feats = F.get_xy(sub, task)
    pre = F.make_preprocessor(feats)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25,
                                          random_state=C.RANDOM_SEED, stratify=y)
    bd = _best_depth(task)
    models = {
        "决策树": DecisionTreeClassifier(max_depth=bd, min_samples_leaf=20,
                                       class_weight="balanced", random_state=C.RANDOM_SEED),
        "随机森林": RandomForestClassifier(n_estimators=300, max_depth=None, min_samples_leaf=12,
                                        max_features="sqrt", class_weight="balanced",
                                        n_jobs=-1, random_state=C.RANDOM_SEED),
        "梯度提升": HistGradientBoostingClassifier(max_iter=300, learning_rate=0.06,
                                                max_leaf_nodes=31, l2_regularization=1.0,
                                                class_weight="balanced", random_state=C.RANDOM_SEED),
    }
    rows = []
    f1_by_model = {}
    for mname, clf in models.items():
        pipe = Pipeline([("pre", pre), ("clf", clf)])
        pipe.fit(Xtr, ytr)
        rep = classification_report(yte, pipe.predict(Xte), labels=classes,
                                    target_names=[str(c) for c in classes],
                                    output_dict=True, zero_division=0)
        f1_by_model[mname] = [rep[str(c)]["f1-score"] for c in classes]
        for c in classes:
            rows.append({"模型": mname, "类别": str(c),
                         "precision": round(rep[str(c)]["precision"], 3),
                         "recall": round(rep[str(c)]["recall"], 3),
                         "f1": round(rep[str(c)]["f1-score"], 3),
                         "support": int(rep[str(c)]["support"])})
    pd.DataFrame(rows).to_csv(C.TAB_DIR / f"perclass_report_{task}.csv", index=False)

    # 各类别 F1 分组柱状图
    fig, ax = plt.subplots(figsize=(7.5, 4))
    x = np.arange(len(classes)); w = 0.26
    for i, (mname, vals) in enumerate(f1_by_model.items()):
        ax.bar(x + (i - 1) * w, vals, w, label=mname, color=PALETTE[i])
        for xi, v in zip(x + (i - 1) * w, vals):
            ax.text(xi, v + 0.01, f"{v:.2f}", ha="center", fontsize=7, fontproperties=FT.FP)
    ax.set_xticks(x); ax.set_xticklabels([str(c) for c in classes], fontproperties=FT.FP)
    ax.set_ylabel("各类别 F1(测试集)", fontproperties=FT.FP); ax.set_ylim(0, 1.05)
    FT.title(ax, f"各类别分类指标对比 · {CN.task_cn(task)}")
    ax.legend(prop=FT.FP)
    fig.tight_layout()
    p = C.FIG_DIR / f"T5_perclass_{task}.png"
    fig.savefig(p, dpi=C.FIGURE_DPI, bbox_inches="tight"); plt.close(fig)
    print(f"  [fig] {p.name}")
    return f1_by_model


def export_rules(df, task, depth=3):
    """导出决策树前若干层的 if-else 规则文本(支撑'可转网页 if-else 部署')。"""
    from sklearn.tree import export_text
    clf = DecisionTreeClassifier(max_depth=depth, min_samples_leaf=50,
                                 class_weight="balanced", random_state=C.RANDOM_SEED)
    pipe, X, y, feat_names, classes = _fit_on_subsample(df, task, clf)
    cn_names = [CN.pretty_ohe_feature(f) for f in feat_names]
    txt = export_text(pipe.named_steps["clf"], feature_names=list(cn_names), max_depth=depth)
    p = C.TAB_DIR / f"decision_rules_{task}.txt"
    p.write_text(f"# {CN.task_cn(task)} 决策树规则(前 {depth} 层,可转 if-else)\n\n" + txt,
                 encoding="utf-8")
    print(f"  [rules] {p.name} ({len(txt.splitlines())} 行)")
    return txt


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate tree-model visuals and reports for one or more NFCS tasks."
    )
    parser.add_argument(
        "tasks",
        nargs="*",
        choices=tuple(L.TASKS),
        help="Optional task subset to report. Defaults to the tasks configured in src.config.",
    )
    parser.add_argument(
        "--no-full",
        action="store_true",
        help="Skip per-class reports and rule exports; only generate tree and importance figures.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_tree_report(tuple(args.tasks) or None, full=not args.no_full)
