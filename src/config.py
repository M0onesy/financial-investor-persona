"""全项目配置中控台。

使用建议
--------
1. 如果你主要在 PyCharm 中工作，优先直接修改本文件顶部的配置常量。
2. 如果你仍想用 PowerShell / 命令行临时覆盖某些配置，保留的环境变量会在这里生效。
3. 其他模块不应再直接读取环境变量；它们只应读取本文件导出的常量。

当前默认策略
------------
- 默认使用真实 NFCS raw 数据。
- 默认使用 2009-2024 State Tracking 全量口径。
- 默认每次运行都重建 processed、重训模型、重出图表。
- 默认适合在 PyCharm 中直接点击 `src/run_all.py` 一键跑完整流程。
"""
from __future__ import annotations

import os
from pathlib import Path


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "y", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


def _env_str(name: str, default: str) -> str:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip()


# =============================================================================
# 路径区
# -----------------------------------------------------------------------------
# 这些路径通常不需要频繁修改。只要仓库目录结构不变，它们就会自动指向正确位置。
# =============================================================================
ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
DATA_SYNTH = ROOT / "data" / "synthetic"
MODELS_DIR = ROOT / "models"
FIG_DIR = ROOT / "paper" / "figures"
TAB_DIR = ROOT / "paper" / "tables"

for _p in (DATA_PROCESSED, DATA_SYNTH, MODELS_DIR, FIG_DIR, TAB_DIR):
    _p.mkdir(parents=True, exist_ok=True)


# =============================================================================
# A. 一键运行主开关
# -----------------------------------------------------------------------------
# 这是你最常改的一组配置。默认值按“PyCharm 一键全流程”来设置：
# 真实数据 + tracking + 全量重建 + 全量重训 + 全量出图。
# 若设置了同名环境变量，则环境变量会覆盖这里的默认值。
# =============================================================================

# 是否使用真实 NFCS 数据。
# True: 从 data/raw 读取官方镜像。
# False: 走 data/synthetic 合成 fallback。
USE_REAL_DATA = _env_bool("USE_REAL_DATA", True)

# 真实数据口径。
# "tracking": 2009-2024 全量 State Tracking，适合论文主复现。
# "year": 单年主调查，通常配合 NFCS_YEAR 使用。
NFCS_SCOPE = _env_str("NFCS_SCOPE", "tracking").lower()

# 当 NFCS_SCOPE="year" 时使用的年份。
# 常见取值为 "2009" / "2012" / "2015" / "2018" / "2021" / "2024"。
NFCS_YEAR = _env_str("NFCS_YEAR", "2024")

# 是否强制重建 data/processed 缓存。
# True: 每次都从 raw 重新清洗和缓存。
# False: 优先复用现有 processed 文件，加快调试。
REBUILD_PROCESSED = _env_bool("REBUILD_PROCESSED", True)

# 是否强制重训 models/*.pkl。
# True: 每次运行都重训模型。
# False: 若已存在匹配当前数据签名的模型，则直接复用。
RETRAIN = _env_bool("RETRAIN", True)

# 仅用于本地烟测的最大抽样行数。
# 0 表示不抽样，跑全量；5000/3000 等常用于开发验证。
NFCS_MAX_ROWS = _env_int("NFCS_MAX_ROWS", 0)

# 是否启用 XGBoost 进入模型对比。
# 默认 False，因为 XGBoost 在不同版本下对中文字符串标签兼容性不够稳定。
ENABLE_XGBOOST = _env_bool("ENABLE_XGBOOST", True)

# 是否允许 LightGBM 进入模型对比和主模型优先级。
# 默认 True；若环境里没装 LightGBM，会自动回退，不会报错。
ENABLE_LIGHTGBM = _env_bool("ENABLE_LIGHTGBM", True)

# 本次运行需要训练/评估的任务列表。
# 一般保持默认三任务即可；如需只做某一任务，可改成 ("resilience",) 等。
TASKS_TO_RUN = ("literacy", "risk", "resilience")


# =============================================================================
# B. 阶段控制
# -----------------------------------------------------------------------------
# 用来控制 run_all.py 是否执行某个大阶段。
# 如果你只想验证数据构建或模型训练，而不想每次都出图，可以在这里关闭。
# =============================================================================

# 是否执行训练阶段（或检查并复用已有模型）。
RUN_TRAINING = True

# 是否执行全局置换重要性分析，并输出 importance_*.csv。
RUN_GLOBAL_IMPORTANCE = True

# 是否执行单样本 what-if 局部解释，并输出 local_whatif_resilience.csv。
RUN_LOCAL_WHATIF = True

# 是否生成论文图表。
RUN_FIGURES = True

# 需要生成的图表编号。
# 默认全选 F1-F16；你也可以只保留某几张，例如 ("F7", "F8", "F9", "F16")。
FIGURES_TO_GENERATE = (
    "F1", "F2", "F3", "F4", "F5", "F6", "F7",
    "F8", "F9", "F10", "F11", "F12", "F13", "F14",
    "F15", "F16",
)

# 是否导出九宫格人格分布表 persona_grid_distribution.csv。
EXPORT_PERSONA_GRID_TABLE = True


# =============================================================================
# C. 训练与校准超参
# -----------------------------------------------------------------------------
# 这些参数会影响训练稳定性、速度和最终指标。
# 一般不需要频繁改，但做实验时很有用。
# =============================================================================

# 全项目随机种子。
# 会影响抽样、交叉验证打乱顺序、随机森林等模型的随机性。
RANDOM_SEED = 42

# 交叉验证折数上限。
# 实际训练时会自动和最小类别样本数取最小值，避免某折没有某类。
N_SPLITS = 5

# 概率校准时允许的最大 CV 折数。
# 当前用于 CalibratedClassifierCV 的 isotonic 校准。
CALIBRATION_MAX_CV = 3


# =============================================================================
# D. 模型库超参
# -----------------------------------------------------------------------------
# 这里集中放所有模型的默认超参，方便你在一个地方实验和比较。
# 每个字典都将直接传给对应模型构造函数。
# =============================================================================

# 逻辑回归参数。
LR_PARAMS = {
    "max_iter": 2000,
    "class_weight": "balanced",
}

# 决策树参数。
CART_PARAMS = {
    "max_depth": 6,
    "class_weight": "balanced",
    "random_state": RANDOM_SEED,
}

# 随机森林参数。
RF_PARAMS = {
    "n_estimators": 120,
    "min_samples_leaf": 12,
    "max_features": "sqrt",
    "class_weight": "balanced",
    "n_jobs": -1,
    "random_state": RANDOM_SEED,
}

# LightGBM 参数。
LGBM_PARAMS = {
    "n_estimators": 500,
    "learning_rate": 0.05,
    "max_depth": -1,
    "num_leaves": 31,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "class_weight": "balanced",
    "random_state": RANDOM_SEED,
    "verbose": -1,
}

# XGBoost 参数。
XGB_PARAMS = {
    "n_estimators": 500,
    "learning_rate": 0.05,
    "max_depth": 5,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "eval_metric": "mlogloss",
    "tree_method": "hist",
    "random_state": RANDOM_SEED,
}

# sklearn HistGradientBoosting 参数。
HISTGB_PARAMS = {
    "max_iter": 300,
    "learning_rate": 0.06,
    "max_leaf_nodes": 31,
    "l2_regularization": 1.0,
    "class_weight": "balanced",
    "random_state": RANDOM_SEED,
}

# 主模型优先级。
# 会先按这个顺序尝试选主模型；若某模型未成功训练，再退回 macro-F1 最优者。
PRIMARY_MODEL_PRIORITY = ("LightGBM", "梯度提升 (HistGB)", "XGBoost")


# =============================================================================
# E. 解释分析超参
# -----------------------------------------------------------------------------
# 这些参数控制置换重要性和单样本 what-if 的抽样规模与输出深度。
# 抽样越大、重复次数越多，结果更稳，但运行越慢。
# =============================================================================

# 做全局置换重要性时，最多抽多少条样本参与。
IMPORTANCE_SAMPLE_SIZE = 2500

# 置换重要性重复打乱次数。
IMPORTANCE_N_REPEATS = 6

# 导出的全局重要性表保留前多少个特征。
IMPORTANCE_TOP_K = 12

# 局部 what-if 解释保留前多少个影响最大的特征。
LOCAL_WHATIF_TOP_K = 5

# 局部 what-if 默认解释的目标类别。
# 当前主要用于韧性任务，因此默认是“韧性充足”。
LOCAL_WHATIF_TARGET_CLASS = "韧性充足"

# 局部 what-if 默认解释哪一条样本。
# 0 表示使用当前数据中的第一条样本。
LOCAL_WHATIF_SAMPLE_INDEX = 0


# =============================================================================
# F. 图表生成超参
# -----------------------------------------------------------------------------
# 控制论文图表的输出质量、PDP 采样规模、中文字体候选与统一配色。
# 这些配置主要影响 paper/figures 下的产物。
# =============================================================================

# 图表保存 DPI。
FIGURE_DPI = 140

# PDP 默认关注的数值特征顺序。
# 会按顺序取其中实际存在于当前数据中的前几个特征绘图。
PDP_FEATURES = ("A3a", "J1", "M4")

# PDP 抽样规模上限。
PDP_SAMPLE_SIZE = 1200

# PDP 网格分辨率。
PDP_GRID_RESOLUTION = 20

# 中文字体候选列表。
# visualize.py 会按顺序查找本机可用字体，以尽量避免图中中文乱码。
FONT_CANDIDATES = (
    "Noto Sans CJK SC",
    "Source Han Sans SC",
    "SimHei",
    "Microsoft YaHei",
    "Arial Unicode MS",
)

# 全项目默认配色板。
PALETTE = ["#2E5EAA", "#E08D2F", "#3FA34D", "#C03A2B", "#6A4C93", "#1B998B"]


# =============================================================================
# G. 合成 fallback、标签定义与固定问卷规则
# -----------------------------------------------------------------------------
# 这一部分是研究定义本身，不是“运行开关”。
# 改这里通常意味着标签口径、特征池或问卷语义发生变化，需要同步论文和文档。
# =============================================================================

TRACKING_YEARS = [2009, 2012, 2015, 2018, 2021, 2024]

# 合成 fallback 数据规模与投资者子样本比例。
N_SYNTH_SXS = 8000
SYNTH_INVESTOR_RATE = 0.24

# 兼容旧说明文档保留的常量，不再作为真实数据主入口。
REAL_SXS_FILE = "NFCS_2021_SxS.csv"
REAL_INVESTOR_FILE = "NFCS_2021_INV.csv"

# Big-5 金融素养题答案键。
# 规则：无效值 / DK / 空值一律按答错处理。
LIT_ITEMS = ["M6", "M7", "M8", "M9", "M10"]
LIT_ANSWER_KEY = {"M6": 1, "M7": 3, "M8": 2, "M9": 1, "M10": 2}
DK_CODES = {98, 99}
DK_CODE = 99


def lit_bucket(score: int) -> str:
    """把 Big-5 正确题数映射到三分类标签。"""
    if score <= 2:
        return "低"
    if score == 3:
        return "中"
    return "高"


LIT_CLASSES = ["低", "中", "高"]

# 风险偏好主标签变量：State-by-State 问卷中的 J2。
RISK_VAR_SXS = "J2"


def risk_bucket(j2: int) -> str:
    """把 J2 的 1-10 风险意愿映射到三分类标签。"""
    if j2 <= 3:
        return "保守"
    if j2 <= 7:
        return "平衡"
    return "进取"


RISK_CLASSES = ["保守", "平衡", "进取"]

# Investor 问卷 B10 到风险类别的稳健性映射。
B10_TO_RISK = {1: "进取", 2: "进取", 3: "平衡", 4: "保守"}

# 韧性标签组件与二分类阈值。
RES_VARS = ["J20", "J5", "J4", "G20"]
RES_BINARY_CUTOFF = 50.0
RES_CLASSES = ["脆弱", "韧性充足"]

# 候选特征池。
# 每个任务会通过 LEAK_GUARD 自动剔除自身标签源，避免标签泄漏。
DEMOGRAPHIC = ["A3a", "A50a", "A4a", "A5", "A6", "A7", "A11", "A8", "A9", "AM21"]
HOUSING = ["Ea_1", "E7", "E15"]
BEHAVIOR = ["J1", "J3", "J32", "M1_1", "M1_2", "M4"]
BANKING = ["B1", "B2", "B4", "B14"]
RETIRE = ["C1", "C4"]
CREDIT = ["F1"]
BORROW = ["G25_1"]
EDU = ["M20"]
WEALTH = ["P50", "P51", "P52"]

ALL_FEATURE_POOL = (
    DEMOGRAPHIC + HOUSING + BEHAVIOR + BANKING + RETIRE + CREDIT + BORROW + EDU + WEALTH
)

# 数值特征与类别特征划分。
NUMERIC_FEATURES = ["A3a", "J1", "M1_1", "M1_2", "M4", "F1"]
CATEGORICAL_FEATURES = [c for c in ALL_FEATURE_POOL if c not in NUMERIC_FEATURES]

# 标签泄漏保护：每个任务都要移除自己的标签源题。
LEAK_GUARD = {
    "literacy": set(LIT_ITEMS),
    "risk": {RISK_VAR_SXS},
    "resilience": set(RES_VARS),
}


def features_for(task: str) -> list[str]:
    """返回指定任务可用的候选特征列表（已去除标签源）。"""
    guard = LEAK_GUARD.get(task, set())
    return [c for c in ALL_FEATURE_POOL if c not in guard]


def selected_figures() -> tuple[str, ...]:
    """返回标准化后的图编号元组，例如 ('F1', 'F2', ..., 'F16')。"""
    return tuple(str(fid).upper() for fid in FIGURES_TO_GENERATE)


def runtime_summary() -> dict[str, object]:
    """返回运行摘要，便于 run_all / train 在启动时打印。"""
    return {
        "USE_REAL_DATA": USE_REAL_DATA,
        "NFCS_SCOPE": NFCS_SCOPE,
        "NFCS_YEAR": NFCS_YEAR,
        "REBUILD_PROCESSED": REBUILD_PROCESSED,
        "RETRAIN": RETRAIN,
        "NFCS_MAX_ROWS": NFCS_MAX_ROWS,
        "ENABLE_LIGHTGBM": ENABLE_LIGHTGBM,
        "ENABLE_XGBOOST": ENABLE_XGBOOST,
        "TASKS_TO_RUN": TASKS_TO_RUN,
        "RUN_TRAINING": RUN_TRAINING,
        "RUN_GLOBAL_IMPORTANCE": RUN_GLOBAL_IMPORTANCE,
        "RUN_LOCAL_WHATIF": RUN_LOCAL_WHATIF,
        "RUN_FIGURES": RUN_FIGURES,
        "FIGURES_TO_GENERATE": selected_figures(),
        "EXPORT_PERSONA_GRID_TABLE": EXPORT_PERSONA_GRID_TABLE,
    }


# =============================================================================
# H. 计算规模控制(大样本 + 单核环境下的子采样)
# -----------------------------------------------------------------------------
# 真实 tracking 数据约 16 万行。在单核机器上对全量做交叉验证+校准会很慢。
# 下列开关让"训练/调参"步骤可在分层子样本上进行;经验证 4 万样本的指标
# 与全量几乎一致(±0.003 macro-F1)。默认 0 = 用全量(供你在本机重跑)。
# 仓库内随附的图表/模型是用 FIT_MAX_ROWS≈50000 生成的,便于快速预览。
# =============================================================================
FIT_MAX_ROWS = _env_int("FIT_MAX_ROWS", 0)        # 0=全量;>0 时训练用分层子样本
TUNE_MAX_ROWS = _env_int("TUNE_MAX_ROWS", 25000)  # 调参(深度曲线/网格)用的子样本
TREE_VIZ_TASK = _env_str("TREE_VIZ_TASK", "literacy")  # 决策树可视化与按题汇总重要性的主任务

# 决策树 max_depth 候选(交叉验证选择)
DT_DEPTH_GRID = tuple(list(range(3, 16)) + [None])
# 随机森林网格(在子样本上做 CV 搜索,以 macro-F1 选优)
RF_GRID = {"n_estimators": (150, 300), "max_depth": (8, 12, None)}


# 新增分析阶段开关(超参选择 / 决策树报告 / 人格图鉴);默认随主流程一起跑
RUN_TUNING = _env_bool("RUN_TUNING", True)
RUN_TREE_REPORT = _env_bool("RUN_TREE_REPORT", True)
RUN_PERSONA_ASSETS = _env_bool("RUN_PERSONA_ASSETS", True)
