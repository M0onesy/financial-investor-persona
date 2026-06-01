"""
合成 NFCS 数据生成器 (make_synthetic.py)
========================================
在【无法联网下载真实 NFCS】时,生成一份**忠于真实问卷 schema**的数据,
使整条流水线可端到端跑通并产出真实的训练结果与图表。

关键设计:用三个潜变量
    soph   金融老练度  -> 驱动 学历/收入/年龄/Big-5 正确率/自评知识
    risk   风险偏好    -> 驱动 J2 / B10 / 投资持有
    buffer 财务缓冲    -> 驱动 J20 / J5 / J4 / G20 / 收入
让"特征 -> 标签"存在**真实、非线性、含噪声**的关系(而非随机),
从而模型能学到东西,同时保留与文献一致的边际分布
(Big-5 满分率 ~10-15%、财务脆弱率 ~30-50% 等)。

字段名、取值范围、答案键均与 config.py / data_dictionary.md 中核实的
真实 NFCS 编码一致;团队接入真实数据后无需改动后续任何代码。
"""
from __future__ import annotations

if __package__ in {None, ""}:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import config as C
else:
    from . import config as C

import numpy as np
import pandas as pd


def _logistic(x):
    return 1.0 / (1.0 + np.exp(-x))


def _cat_from_latent(latent, thresholds, codes, noise, rng):
    """按潜变量 + 噪声映射到有序类别码。"""
    z = latent + rng.normal(0, noise, size=len(latent))
    idx = np.digitize(z, thresholds)
    return np.array(codes)[idx]


def make_synthetic(n: int = C.N_SYNTH_SXS,
                   seed: int = C.RANDOM_SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    # ---------------- 潜变量 ----------------
    soph = rng.normal(0, 1, n)          # 金融老练度
    risk = rng.normal(0, 1, n)          # 风险偏好
    buffer = rng.normal(0, 1, n) + 0.35 * soph   # 财务缓冲与老练度正相关
    risk = risk + 0.15 * soph                     # 老练者略偏风险中性偏高

    df = pd.DataFrame(index=range(n))
    df["NFCSID"] = np.arange(1, n + 1)

    # ---------------- 人口学 ----------------
    # 年龄 18-95,与老练度弱正相关
    df["A3a"] = np.clip((rng.normal(48, 16, n) + 4 * soph).round(), 18, 95).astype(int)
    df["A50a"] = rng.integers(1, 3, n)                       # 1=男 2=女
    df["A4a"] = rng.choice([1, 2, 3, 4, 5], n, p=[.63, .12, .16, .06, .03])
    # 学历 1-7,随老练度上升
    df["A5"] = _cat_from_latent(soph, [-1.2, -0.5, 0.0, 0.4, 0.9, 1.5],
                                [1, 2, 4, 5, 6, 7, 7], 0.5, rng)
    df["A6"] = rng.choice([1, 2, 3, 4, 5], n, p=[.52, .30, .04, .10, .04])  # 婚姻
    df["A7"] = rng.choice([1, 2, 3, 4], n, p=[.22, .50, .16, .12])          # 居住
    df["A11"] = rng.choice([1, 2, 3, 4, 5, 6], n, p=[.14, .12, .06, .04, .24, .40])  # 子女数
    # 收入 1-10 档,与 buffer/soph 正相关
    inc_lat = 0.6 * buffer + 0.5 * soph
    df["A8"] = _cat_from_latent(inc_lat, [-1.3, -0.7, -0.3, 0.1, 0.4, 0.7, 1.0, 1.4, 1.9],
                                [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 0.5, rng)
    df["A9"] = rng.choice([1, 2, 3, 4, 5, 6, 7, 8], n,
                          p=[.07, .42, .12, .07, .05, .04, .05, .18])       # 就业
    df["AM21"] = rng.choice([1, 2, 3], n, p=[.04, .14, .82])                # 军籍

    # ---------------- 住房 ----------------
    own_p = _logistic(0.8 * buffer + 0.3 * (df["A3a"].values - 48) / 16)
    df["Ea_1"] = np.where(rng.random(n) < own_p, 1, 2)
    df["E7"] = np.where((df["Ea_1"] == 1) & (rng.random(n) < 0.6), 1, 2)    # 有抵押
    df["E15"] = np.where(rng.random(n) < _logistic(-0.8 * buffer), 
                         rng.choice([2, 3], n), 1)                          # 迟付次数 1从未

    # ---------------- 行为/态度 ----------------
    df["J1"] = np.clip((rng.normal(6, 2, n) + 1.2 * buffer).round(), 1, 10).astype(int)  # 财务满意度
    df["J2"] = np.clip((rng.normal(5, 2.2, n) + 1.8 * risk + 0.3 * soph).round(), 1, 10).astype(int)  # 风险意愿
    df["J3"] = _cat_from_latent(buffer, [-0.4, 0.4], [2, 3, 1], 0.5, rng)   # 收支 1less 2more 3equal
    df["J32"] = np.clip((rng.normal(3, 1.1, n) + 0.6 * buffer).round(), 1, 5).astype(int)  # 信用自评
    df["M1_1"] = np.clip((rng.normal(5, 1.4, n) + 1.0 * soph).round(), 1, 7).astype(int)
    df["M1_2"] = np.clip((rng.normal(5, 1.4, n) + 0.9 * soph).round(), 1, 7).astype(int)
    df["M4"] = np.clip((rng.normal(5, 1.3, n) + 1.1 * soph).round(), 1, 7).astype(int)   # 知识自评

    # ---------------- 银行/退休/信用/借贷 ----------------
    df["B1"] = np.where(rng.random(n) < _logistic(1.0 + 0.8 * buffer), 1, 2)   # 支票账户
    df["B2"] = np.where(rng.random(n) < _logistic(0.4 + 1.0 * buffer), 1, 2)   # 储蓄账户
    df["B4"] = np.where((df["B1"] == 1) & (rng.random(n) < _logistic(-0.6 * buffer)), 1, 2)  # 透支
    invest_p = _logistic(-0.4 + 0.9 * soph + 0.7 * buffer + 0.3 * risk)
    df["B14"] = np.where(rng.random(n) < invest_p, 1, 2)                       # 持有非退休投资
    df["C1"] = np.where(rng.random(n) < _logistic(0.2 + 0.7 * soph + 0.5 * buffer), 1, 2)
    df["C4"] = np.where(rng.random(n) < _logistic(-0.5 + 0.8 * soph), 1, 2)
    df["F1"] = np.clip((rng.poisson(2 + 1.2 * _logistic(soph), n)).astype(int), 0, 8)  # 信用卡数
    df["G25_1"] = np.where(rng.random(n) < _logistic(-1.0 * buffer),
                           rng.choice([2, 3, 4, 5], n), 1)                     # auto title loan 1从未

    # ---------------- 金融教育 / 代际财富 ----------------
    df["M20"] = rng.choice([1, 2, 3], n, p=[.18, .22, .60])                    # 1有未参与 2有且参与 3没有
    df["P50"] = np.where(rng.random(n) < _logistic(-0.3 + 0.5 * buffer), 1, 2)
    df["P51"] = np.where(rng.random(n) < _logistic(-0.8 + 0.6 * buffer), 1, 2)
    df["P52"] = np.where(rng.random(n) < _logistic(-0.7 + 0.5 * buffer), 1, 2)

    # ---------------- Big-5 金融素养题(存原始作答码) ----------------
    # 正确概率随 soph 上升;否则在错误项或 DK 间分布
    for q in C.LIT_ITEMS:
        key = C.LIT_ANSWER_KEY[q]
        p_correct = _logistic(0.15 + 1.15 * soph + rng.normal(0, 0.25, n))
        # DK 概率随 soph 下降(对应文献:低素养者更多选 Don't know)
        p_dk = _logistic(-0.6 - 0.9 * soph) * 0.5
        u = rng.random(n)
        ans = np.full(n, key)                       # 默认正确
        wrong_mask = u > p_correct
        # 错误者中一部分选 DK
        dk_mask = wrong_mask & (rng.random(n) < (p_dk / np.clip(1 - p_correct, 1e-3, 1)))
        # 其余错误者选一个非正确的有效码(题型不同,这里用 1..4 里的非 key 值)
        valid_codes = {"M6": [1, 2, 3], "M7": [1, 2, 3], "M8": [1, 2, 3, 4],
                       "M9": [1, 2], "M10": [1, 2]}[q]
        other = np.array([c for c in valid_codes if c != key])
        rand_wrong = other[rng.integers(0, len(other), n)]
        ans = np.where(wrong_mask & ~dk_mask, rand_wrong, ans)
        ans = np.where(dk_mask, C.DK_CODE, ans)
        df[q] = ans.astype(int)

    # ---------------- 风险偏好补充:Investor B10(仅投资者有效) ----------------
    b10_lat = 1.6 * risk + 0.2 * soph
    df["B10"] = _cat_from_latent(-b10_lat, [-1.0, 0.0, 1.0], [1, 2, 3, 4], 0.5, rng)
    df.loc[df["B14"] != 1, "B10"] = np.nan        # 非投资者缺失

    # ---------------- 财务韧性题 ----------------
    # J20 1肯定能..4肯定不能(buffer 越高越能)
    df["J20"] = _cat_from_latent(-buffer, [-0.8, 0.0, 0.9], [1, 2, 3, 4], 0.5, rng)
    df["J5"] = np.where(rng.random(n) < _logistic(0.1 + 1.2 * buffer), 1, 2)    # 应急储蓄
    df["J4"] = _cat_from_latent(buffer, [-0.5, 0.5], [1, 2, 3], 0.5, rng)       # 1很难..3不难
    df["G20"] = np.where(rng.random(n) < _logistic(-0.7 * buffer), 1, 2)        # 1有欠款医疗

    return df


def main():
    df = make_synthetic()
    out = C.DATA_SYNTH / "nfcs_synthetic.csv"
    df.to_csv(out, index=False)
    n_inv = int((df["B14"] == 1).sum())
    print(f"[make_synthetic] 生成 {len(df):,} 行 (含投资者子样本 {n_inv:,}) -> {out}")
    # 快速合理性检查
    keyok = sum((df[q] == k).mean() for q, k in C.LIT_ANSWER_KEY.items())
    print(f"[check] Big-5 平均正确题数 ≈ {keyok:.2f} / 5")
    return df


if __name__ == "__main__":
    main()
