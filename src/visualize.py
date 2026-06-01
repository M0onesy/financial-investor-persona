"""Generate the 16 paper figures from the current NFCS pipeline outputs."""
from __future__ import annotations

import json
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import auc, precision_recall_curve, roc_curve
from sklearn.preprocessing import label_binarize

from . import config as C
from . import cn_font as FT
from . import cn_labels as CN

warnings.filterwarnings("ignore")
plt.rcParams["axes.unicode_minus"] = False

USE_CN = FT.HAS_CJK


def T(cn: str, en: str) -> str:
    return cn if USE_CN else en


PALETTE = list(C.PALETTE)


def _save(fig, name):
    path = C.FIG_DIR / name
    fig.tight_layout()
    fig.savefig(path, dpi=C.FIGURE_DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"  [fig] {name}")
    return path


def _num(s):
    return pd.to_numeric(s, errors="coerce")


def f1_concept():
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.axis("off")
    # 这组坐标只控制概念图布局，不属于用户常改的运行超参。
    boxes = [
        (0.02, 0.4, T("NFCS 全波次问卷\n2009-2024", "NFCS surveys\n2009-2024"), PALETTE[0]),
        (0.30, 0.72, T("金融素养模型", "Literacy model"), PALETTE[2]),
        (0.30, 0.40, T("风险偏好模型", "Risk model"), PALETTE[1]),
        (0.30, 0.08, T("财务韧性模型", "Resilience model"), PALETTE[5]),
        (0.62, 0.55, T("3x3 九宫格画像", "3x3 persona grid"), PALETTE[4]),
        (0.62, 0.18, T("0-100 韧性分", "0-100 resilience"), PALETTE[3]),
        (0.85, 0.4, T("可解释画像结果", "Explainable result"), "#444"),
    ]
    for x, y, txt, c in boxes:
        ax.add_patch(plt.Rectangle((x, y), 0.16, 0.2, fc=c, ec="white", alpha=.9))
        ax.text(x + 0.08, y + 0.1, txt, ha="center", va="center", color="white", fontsize=9)
    ax.set_title(T("图1 项目总体架构:全量 NFCS -> 三模型 -> 九宫格+韧性",
                   "Fig.1 Pipeline: full NFCS -> 3 models -> grid + resilience"))
    return _save(fig, "F1_concept.png")


def f2_big5(df):
    rates = {}
    for q, k in C.LIT_ANSWER_KEY.items():
        rates[q] = float((_num(df[q]) == k).mean())
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ax.bar(list(rates), [v * 100 for v in rates.values()], color=PALETTE[2])
    for i, v in enumerate(rates.values()):
        ax.text(i, v * 100 + 1, f"{v*100:.0f}%", ha="center", fontsize=9)
    ax.set_ylabel(T("正确率 %", "Correct %"))
    ax.set_title(T("图2 金融素养 Big-5 各题正确率", "Fig.2 Big-5 item correct rates"))
    ax.set_ylim(0, 100)
    return _save(fig, "F2_big5_correct.png")


def f3_risk(df):
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    gender = _num(df["A50a"])
    j2 = _num(df["J2"])
    for g, lab, c in [(1, T("男", "Male"), PALETTE[0]), (2, T("女", "Female"), PALETTE[1])]:
        sub = j2[gender == g].dropna()
        ax.hist(sub, bins=range(1, 12), alpha=0.6, label=lab, color=c, align="left")
    ax.set_xlabel(T("投资风险承受意愿(1–10)", "Risk willingness (1-10)"))
    ax.set_ylabel(T("人数", "Count"))
    ax.set_title(T("图3 风险承受意愿分布(按性别)", "Fig.3 Risk willingness by gender"))
    ax.legend()
    return _save(fig, "F3_risk_by_gender.png")


def f4_fragility(df):
    tmp = df.copy()
    tmp["A8_num"] = _num(tmp["A8"])
    tmp["J20_num"] = _num(tmp["J20"])
    tmp = tmp[tmp["J20_num"].isin([1, 2, 3, 4])]
    tab = pd.crosstab(tmp["A8_num"], tmp["J20_num"], normalize="index") * 100
    fig, ax = plt.subplots(figsize=(7, 3.8))
    bottom = np.zeros(len(tab))
    labels = {1: T("肯定能", "Certainly"), 2: T("可能能", "Probably"),
              3: T("可能不能", "Prob. not"), 4: T("肯定不能", "Certainly not")}
    for j, c in zip([1, 2, 3, 4], [PALETTE[2], "#9CCC65", PALETTE[1], PALETTE[3]]):
        if j in tab.columns:
            ax.bar(tab.index.astype(str), tab[j], bottom=bottom, label=labels[j], color=c)
            bottom += tab[j].values
    ax.set_xlabel(T("家庭年收入档(1=最低 → 10=最高)", "Income bracket (1=low→10=high)"))
    ax.set_ylabel("%")
    ax.set_title(T("图4 30天内能否凑出 $2,000(按收入)", "Fig.4 Can raise $2,000 in 30d (by income)"))
    ax.legend(fontsize=8, ncol=2)
    return _save(fig, "F4_fragility_by_income.png")


def f5_corr(df):
    cols = [c for c in ["A3a", "A5", "A8", "J1", "J2", "M4", "F1", "lit_score", "resilience_score"] if c in df.columns]
    corr = df[cols].apply(pd.to_numeric, errors="coerce").corr(method="spearman")
    fig, ax = plt.subplots(figsize=(6.2, 5.2))
    im = ax.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
    cn_cols = [CN.field_cn(c) for c in cols]
    ax.set_xticks(range(len(cols))); ax.set_xticklabels(cn_cols, rotation=40, ha="right", fontsize=8, fontproperties=FT.FP)
    ax.set_yticks(range(len(cols))); ax.set_yticklabels(cn_cols, fontsize=8, fontproperties=FT.FP)
    for i in range(len(cols)):
        for j in range(len(cols)):
            val = corr.iloc[i, j]
            ax.text(j, i, "" if pd.isna(val) else f"{val:.2f}", ha="center", va="center", fontsize=7)
    fig.colorbar(im, fraction=0.046, pad=0.04)
    ax.set_title(T("图5 关键变量 Spearman 相关性", "Fig.5 Spearman correlation"))
    return _save(fig, "F5_correlation.png")


def f6_missing(df):
    dk = {}
    for q in C.LIT_ITEMS:
        dk[q] = float(_num(df[q]).isin(C.DK_CODES).mean()) * 100
    miss_b10 = float(df["B10"].isna().mean()) * 100 if "B10" in df.columns else 0.0
    items = list(dk) + ["B10(NA)"]
    vals = list(dk.values()) + [miss_b10]
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    ax.bar(items, vals, color=PALETTE[1])
    ax.set_ylabel("%")
    ax.set_title(T("图6 Don't know / 投资者 B10 缺失比例", "Fig.6 Don't know / B10 missing rate"))
    for i, v in enumerate(vals):
        ax.text(i, v + 0.5, f"{v:.0f}%", ha="center", fontsize=8)
    return _save(fig, "F6_missing_dk.png")


def f7_model_comparison():
    frames = {}
    for t in ["literacy", "risk", "resilience"]:
        p = C.TAB_DIR / f"model_comparison_{t}.csv"
        if p.exists():
            frames[t] = pd.read_csv(p, index_col=0)["macro_f1"]
    if not frames:
        return None
    comp = pd.DataFrame(frames)
    fig, ax = plt.subplots(figsize=(8, 4))
    comp.plot(kind="bar", ax=ax, color=PALETTE[:3])
    ax.set_ylabel(T("宏 F1", "Macro F1"))
    ax.set_title(T("图7 各模型在三任务上的宏 F1", "Fig.7 Macro-F1 by model and task"))
    ax.legend(title=T("任务", "Task"))
    ax.set_xticklabels(comp.index, rotation=30, ha="right", fontsize=8)
    return _save(fig, "F7_model_comparison.png")


def f8_roc_pr(model, X, y, classes, task="resilience"):
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))
    proba = model.predict_proba(X)
    if len(classes) == 2:
        pos = classes[1]
        yb = (y.values == pos).astype(int)
        p1 = proba[:, list(model.classes_).index(pos)]
        fpr, tpr, _ = roc_curve(yb, p1)
        axes[0].plot(fpr, tpr, color=PALETTE[0], label=f"AUC={auc(fpr,tpr):.3f}")
        prec, rec, _ = precision_recall_curve(yb, p1)
        axes[1].plot(rec, prec, color=PALETTE[3], label=f"AP={auc(rec,prec):.3f}")
    else:
        Y = label_binarize(y, classes=classes)
        for i, cl in enumerate(classes):
            fpr, tpr, _ = roc_curve(Y[:, i], proba[:, i])
            axes[0].plot(fpr, tpr, label=f"{cl} AUC={auc(fpr,tpr):.2f}")
            prec, rec, _ = precision_recall_curve(Y[:, i], proba[:, i])
            axes[1].plot(rec, prec, label=f"{cl} AP={auc(rec,prec):.2f}")
    axes[0].plot([0, 1], [0, 1], "k--", lw=.8)
    axes[0].set_xlabel("FPR"); axes[0].set_ylabel("TPR"); axes[0].set_title("ROC"); axes[0].legend(fontsize=8)
    axes[1].set_xlabel(T("召回", "Recall")); axes[1].set_ylabel(T("精确率", "Precision"))
    axes[1].set_title("PR"); axes[1].legend(fontsize=8)
    fig.suptitle(T(f"图8 {task} 任务 ROC 与 PR 曲线", f"Fig.8 ROC and PR ({task})"))
    return _save(fig, "F8_roc_pr.png")


def f9_confusion():
    metrics = json.loads((C.MODELS_DIR / "metrics.json").read_text(encoding="utf-8"))
    items = list(metrics.items())
    if not items:
        return None
    fig, axes = plt.subplots(1, len(items), figsize=(4 * len(items), 3.8))
    if len(items) == 1:
        axes = [axes]
    for ax, (task, info) in zip(axes, items):
        cm = np.array(info["confusion_matrix"])
        classes = info["classes"]
        ax.imshow(cm, cmap="Blues")
        ax.set_xticks(range(len(classes))); ax.set_xticklabels(classes, fontsize=8, rotation=30)
        ax.set_yticks(range(len(classes))); ax.set_yticklabels(classes, fontsize=8)
        for i in range(len(classes)):
            for j in range(len(classes)):
                ax.text(j, i, cm[i, j], ha="center", va="center",
                        color="white" if cm[i, j] > cm.max() * .6 else "black", fontsize=8)
        ax.set_title(task)
        ax.set_xlabel(T("预测", "Pred")); ax.set_ylabel(T("真实", "True"))
    fig.suptitle(T("图9 主模型混淆矩阵", "Fig.9 Confusion matrices"))
    return _save(fig, "F9_confusion.png")


def f10_calibration(model, X, y, classes):
    if len(classes) != 2:
        return None
    pos = classes[1]
    yb = (y.values == pos).astype(int)
    p1 = model.predict_proba(X)[:, list(model.classes_).index(pos)]
    frac, mean_pred = calibration_curve(yb, p1, n_bins=10, strategy="quantile")
    fig, ax = plt.subplots(figsize=(5, 4.2))
    ax.plot([0, 1], [0, 1], "k--", lw=.8, label=T("理想", "Ideal"))
    ax.plot(mean_pred, frac, "o-", color=PALETTE[0], label=T("校准后", "Calibrated"))
    ax.set_xlabel(T("预测概率", "Predicted prob")); ax.set_ylabel(T("实际频率", "Observed freq"))
    ax.set_title(T("图10 韧性模型校准曲线", "Fig.10 Reliability diagram"))
    ax.legend()
    return _save(fig, "F10_calibration.png")


def f11_importance(imp_dict):
    items = list(imp_dict.items())
    if not items:
        return None
    fig, axes = plt.subplots(1, len(items), figsize=(4.2 * len(items), 4.2))
    if len(items) == 1:
        axes = [axes]
    for ax, (task, imp) in zip(axes, items):
        imp = imp.iloc[::-1]
        names = [CN.pretty_ohe_feature(str(f)) for f in imp["feature"]]
        ax.barh(names, imp["importance"], color=PALETTE[2])
        ax.set_title(CN.task_cn(task), fontproperties=FT.FP_BOLD)
        for lab in ax.get_yticklabels(): lab.set_fontproperties(FT.FP); lab.set_fontsize(8)
    fig.suptitle(T("图11 全局特征重要性(置换重要性)", "Fig.11 Global permutation importance"))
    return _save(fig, "F11_importance.png")


def f12_pdp(model, X, classes, task="resilience"):
    from sklearn.inspection import PartialDependenceDisplay

    feats = [f for f in C.PDP_FEATURES if f in X.columns and f in C.NUMERIC_FEATURES][:2]
    if not feats:
        return None
    Xs = X.sample(min(C.PDP_SAMPLE_SIZE, len(X)), random_state=C.RANDOM_SEED).copy()
    for f in feats:
        Xs[f] = pd.to_numeric(Xs[f], errors="coerce").astype("float64")
    fig, ax = plt.subplots(1, len(feats), figsize=(5 * len(feats), 3.8))
    if len(feats) == 1:
        ax = [ax]
    try:
        target = classes[1] if len(classes) == 2 else classes[-1]
        PartialDependenceDisplay.from_estimator(
            model,
            Xs,
            feats,
            target=target,
            ax=ax,
            kind="average",
            grid_resolution=C.PDP_GRID_RESOLUTION,
        )
        fig.suptitle(T(f"图12 部分依赖图 PDP({CN.task_cn(task)})", f"Fig.12 PDP ({task})"))
        for a, f in zip(ax, feats):
            a.set_xlabel(CN.field_cn(f), fontproperties=FT.FP)
        return _save(fig, "F12_pdp.png")
    except Exception as e:
        print(f"  [fig] F12 PDP skipped: {e}")
        plt.close(fig)
        return None


def f13_trend(df=None):
    from . import data_io, labels

    track = None
    # 优先用已加载的 processed 数据(含 TRACK 与全部年份),无需 raw
    if df is not None and "TRACK" in df.columns:
        yrs = pd.to_numeric(df["TRACK"], errors="coerce").dropna().unique()
        if len(yrs) >= 2:
            track = df.copy()
    if track is None:
        track = data_io.load_state_tracking("2024")
        if track is None or not {"TRACK", "J20", *C.LIT_ITEMS}.issubset(track.columns):
            raise ValueError("State Tracking data missing required columns")
        track = labels.build_all_labels(track)
    if "lit_score" not in track.columns:
        track = labels.build_all_labels(track)
    track["TRACK"] = _num(track["TRACK"]).astype("Int64")
    g = track.dropna(subset=["TRACK"]).groupby("TRACK")
    years = [int(y) for y in sorted(g.groups)]
    big5_mean = [float(g.get_group(y)["lit_score"].mean()) for y in years]
    fragile_pct = []
    for y in years:
        valid_res = g.get_group(y)["resilience_class"].dropna()
        fragile_pct.append(float((valid_res == "脆弱").mean() * 100) if len(valid_res) else np.nan)
    fig, ax1 = plt.subplots(figsize=(7, 4))
    ax1.plot(years, big5_mean, "o-", color=PALETTE[2], label=T("Big-5 平均分", "Big-5 mean"))
    ax1.set_ylabel(T("Big-5 平均正确题数", "Big-5 mean correct"), color=PALETTE[2])
    ax1.set_ylim(max(0, min(big5_mean) - .2), min(5, max(big5_mean) + .2))
    ax2 = ax1.twinx()
    ax2.plot(years, fragile_pct, "s--", color=PALETTE[3], label=T("财务脆弱率", "Fragile %"))
    ax2.set_ylabel(T("财务脆弱率 %", "Financially fragile %"), color=PALETTE[3])
    ax1.set_title(T("图13 NFCS 2009-2024 真实跨年份趋势", "Fig.13 Real NFCS trends, 2009-2024"))
    ax1.set_xlabel(T("年份", "Year"))
    return _save(fig, "F13_trend.png")


def f14_grid(df):
    from . import persona

    base = df.dropna(subset=["lit_class", "risk_class"])
    pivot = (
        base.pivot_table(index="lit_class", columns="risk_class", values="lit_score", aggfunc="count", observed=True)
        .reindex(index=C.LIT_CLASSES, columns=C.RISK_CLASSES)
        .fillna(0)
    )
    pivot = pivot / pivot.values.sum() * 100
    fig, ax = plt.subplots(figsize=(6, 4.6))
    ax.imshow(pivot.values, cmap="YlGnBu")
    ax.set_xticks(range(3)); ax.set_xticklabels(C.RISK_CLASSES)
    ax.set_yticks(range(3)); ax.set_yticklabels(C.LIT_CLASSES)
    max_val = np.nanmax(pivot.values)
    for i, lit in enumerate(C.LIT_CLASSES):
        for j, rk in enumerate(C.RISK_CLASSES):
            name = persona.PERSONA_GRID[(lit, rk)][0]
            val = pivot.values[i, j]
            ax.text(j, i, f"{name}\n{val:.1f}%", ha="center", va="center", fontsize=8,
                    color="white" if val > max_val * .6 else "black")
    ax.set_xlabel(T("风险偏好", "Risk")); ax.set_ylabel(T("金融素养", "Literacy"))
    ax.set_title(T("图14 九宫格人格分布(真实全量样本)", "Fig.14 Persona grid distribution"))
    return _save(fig, "F14_persona_grid.png")


def f15_class_distribution(df):
    """图15 三个任务的类别分布(占比),支撑标签构造与类别不均衡讨论。"""
    from . import labels as _L
    specs = [("lit_class", C.LIT_CLASSES, "金融素养"),
             ("risk_class", C.RISK_CLASSES, "风险偏好"),
             ("resilience_class", C.RES_CLASSES, "财务韧性")]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, (col, order, name) in zip(axes, specs):
        if col not in df.columns:
            continue
        vc = df[col].value_counts(normalize=True).reindex(order).fillna(0) * 100
        bars = ax.bar([str(o) for o in order], vc.values,
                      color=[PALETTE[i % len(PALETTE)] for i in range(len(order))])
        for b, v in zip(bars, vc.values):
            ax.text(b.get_x()+b.get_width()/2, v+0.6, f"{v:.1f}%", ha="center",
                    fontproperties=FT.FP, fontsize=9)
        for lab in ax.get_xticklabels():
            lab.set_fontproperties(FT.FP)
        ax.set_ylim(0, max(vc.values)*1.18)
        ax.set_ylabel("占比 %", fontproperties=FT.FP)
        FT.title(ax, f"{name}({col})")
    fig.suptitle(T("图15 三任务标签类别分布(真实样本)", "Fig.15 Label class distribution"),
                 fontproperties=FT.FP_BOLD)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    return _save(fig, "F15_class_distribution.png")


def f16_resilience_score(df):
    """图16 财务韧性 0–100 分布与 >=50 判定阈值,支撑韧性标签构造依据。"""
    if "resilience_score" not in df.columns:
        raise ValueError("resilience_score missing")
    s = pd.to_numeric(df["resilience_score"], errors="coerce").dropna()
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.hist(s, bins=30, color=PALETTE[2], alpha=.85, edgecolor="white")
    ax.axvline(C.RES_BINARY_CUTOFF, color=PALETTE[3], ls="--", lw=2,
               label=f"判定阈值 = {C.RES_BINARY_CUTOFF}(≥ 即'韧性充足')")
    frag = (s < C.RES_BINARY_CUTOFF).mean()*100
    ax.set_xlabel("财务韧性分(0–100)", fontproperties=FT.FP)
    ax.set_ylabel("人数", fontproperties=FT.FP)
    FT.title(ax, f"财务韧性分布 · 脆弱占比 {frag:.1f}%(分<{C.RES_BINARY_CUTOFF})")
    ax.legend(prop=FT.FP)
    fig.tight_layout()
    return _save(fig, "F16_resilience_score.png")
