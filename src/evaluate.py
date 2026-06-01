"""
评估 (evaluate.py)
==================
统一计算分类指标。多分类用 OvR 宏平均 AUC;二分类额外算 Brier。
"""
from __future__ import annotations
import numpy as np
from sklearn.metrics import (f1_score, balanced_accuracy_score, accuracy_score,
                             roc_auc_score, average_precision_score,
                             brier_score_loss, confusion_matrix, cohen_kappa_score)
from sklearn.preprocessing import label_binarize


def compute_metrics(y_true, y_pred, y_proba, classes) -> dict:
    classes = list(classes)
    m = {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro")),
        "weighted_f1": float(f1_score(y_true, y_pred, average="weighted")),
        "cohen_kappa": float(cohen_kappa_score(y_true, y_pred)),
    }
    try:
        if len(classes) == 2:
            pos = classes[1]
            yb = (np.asarray(y_true) == pos).astype(int)
            p1 = y_proba[:, 1]
            m["roc_auc"] = float(roc_auc_score(yb, p1))
            m["pr_auc"] = float(average_precision_score(yb, p1))
            m["brier"] = float(brier_score_loss(yb, p1))
        else:
            Y = label_binarize(y_true, classes=classes)
            m["roc_auc"] = float(roc_auc_score(Y, y_proba, average="macro", multi_class="ovr"))
            m["pr_auc"] = float(average_precision_score(Y, y_proba, average="macro"))
    except Exception as e:  # 极端不平衡折中某类缺失时容错
        m["roc_auc"] = float("nan")
        m["pr_auc"] = float("nan")
        m["_auc_note"] = str(e)
    return m


def confusion(y_true, y_pred, classes):
    return confusion_matrix(y_true, y_pred, labels=list(classes))
