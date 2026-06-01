"""中文标签字典 (cn_labels.py)

把 NFCS 原始变量代码(A8、J2、M6…)与取值,映射为图表与报告中可读的中文,
避免图里直接出现读者看不懂的字段名。供 visualize.py / tree_report.py / tuning.py 共用。
"""
from __future__ import annotations

# ── 字段代码 -> 中文名(用于坐标轴、重要性条形图标签)──
FIELD_CN: dict[str, str] = {
    # 人口学
    "A3a": "年龄",
    "A50a": "性别",
    "A4a": "种族",
    "A5": "受教育程度",
    "A6": "婚姻状况",
    "A7": "居住安排",
    "A11": "受抚养子女数",
    "A8": "家庭年收入档",
    "A9": "就业状态",
    "AM21": "军籍",
    # 住房
    "Ea_1": "是否拥房",
    "E7": "是否有住房抵押贷款",
    "E15": "抵押贷款迟付情况",
    # 行为/态度
    "J1": "财务满意度(1–10)",
    "J2": "风险承受意愿(1–10)",
    "J3": "收支结构",
    "J32": "信用记录自评",
    "M1_1": "自评:擅长日常理财",
    "M1_2": "自评:数学能力",
    "M4": "自评:总体金融知识",
    # 银行/退休/信用/借贷
    "B1": "有支票账户",
    "B2": "有储蓄账户",
    "B4": "近期透支",
    "B14": "持有非退休投资",
    "C1": "雇主退休计划",
    "C4": "自设退休账户(IRA)",
    "F1": "信用卡数量",
    "G25_1": "高息借贷(车辆抵押)频次",
    # 金融教育 / 代际财富
    "M20": "是否接受过金融教育",
    "P50": "父母曾代付大额支出",
    "P51": "曾收到大额赠与",
    "P52": "预期获得大额遗产",
    # 金融素养题
    "M6": "素养题·利息复利",
    "M7": "素养题·通货膨胀",
    "M8": "素养题·债券价格",
    "M9": "素养题·抵押年限",
    "M10": "素养题·分散投资",
    # 韧性题
    "J20": "30天内能否凑出$2000",
    "J5": "是否有3个月应急储蓄",
    "J4": "支付账单难易度",
    "G20": "是否有欠缴医疗账单",
    # 标签/派生
    "lit_score": "金融素养得分(0–5)",
    "lit_class": "金融素养等级",
    "risk_class": "风险偏好类型",
    "resilience_score": "财务韧性分(0–100)",
    "resilience_class": "财务韧性等级",
    "TRACK": "调查年份",
    "Year": "调查年份",
}

# ── 字段取值 -> 中文(用于分类坐标轴刻度、堆叠图图例)──
VALUE_CN: dict[str, dict] = {
    "A50a": {1: "男", 2: "女", 3: "其他"},
    "J20": {1: "肯定能", 2: "可能能", 3: "可能不能", 4: "肯定不能"},
    "J5": {1: "有", 2: "无"},
    "J4": {1: "很难", 2: "有点难", 3: "不难"},
    "G20": {1: "有", 2: "无"},
    "J3": {1: "支出<收入", 2: "支出>收入", 3: "收支持平"},
    "M20": {1: "有但未参与", 2: "有且参与", 3: "没有"},
    "A5": {1: "未完成高中", 2: "高中", 3: "GED", 4: "部分大学",
           5: "大专", 6: "本科", 7: "研究生"},
    "Ea_1": {1: "拥房", 2: "未拥房"},
    "B14": {1: "持有投资", 2: "未持有"},
    # 素养题:把作答码标成 正确/错误更直观由调用方处理;此处给字面
}

# 答案键(与 config 对齐),用于把素养题作答标注是否正确
LIT_ANSWER_KEY = {"M6": 1, "M7": 3, "M8": 2, "M9": 1, "M10": 2}


def field_cn(code: str) -> str:
    """字段代码 -> 中文名;未知则原样返回。"""
    return FIELD_CN.get(code, code)


def value_cn(field: str, value) -> str:
    """字段取值 -> 中文;未知则返回字符串化取值。"""
    try:
        v = int(float(value))
    except (TypeError, ValueError):
        return str(value)
    return VALUE_CN.get(field, {}).get(v, str(v))


def pretty_ohe_feature(name: str) -> str:
    """把 ColumnTransformer 独热后的特征名翻译成中文。

    例: 'num__A3a' -> '年龄'
        'cat__A5_6.0' -> '受教育程度=本科'
        'cat__J20_3.0' -> '30天内能否凑出$2000=可能不能'
    """
    raw = name
    for pref in ("num__", "cat__", "remainder__"):
        if raw.startswith(pref):
            raw = raw[len(pref):]
            break
    if "_" in raw:
        # 拆出 字段 与 取值(取值通常是末段)
        field, _, val = raw.rpartition("_")
        if field in FIELD_CN or field in VALUE_CN:
            return f"{field_cn(field)}={value_cn(field, val)}"
    return field_cn(raw)


def aggregate_importance_by_field(feature_names, importances) -> "list[tuple[str, float]]":
    """把选项级(独热)重要性按原始题目/字段汇总。返回 [(中文字段, 重要性)] 降序。"""
    agg: dict[str, float] = {}
    for name, imp in zip(feature_names, importances):
        raw = name
        for pref in ("num__", "cat__", "remainder__"):
            if raw.startswith(pref):
                raw = raw[len(pref):]
                break
        field = raw.rpartition("_")[0] if ("_" in raw and raw.rpartition("_")[0] in FIELD_CN) else raw
        agg[field] = agg.get(field, 0.0) + float(imp)
    rows = sorted(((field_cn(f), v) for f, v in agg.items()), key=lambda x: x[1], reverse=True)
    return rows


# 任务代码 -> 中文名
TASK_CN = {"literacy": "金融素养", "risk": "风险偏好", "resilience": "财务韧性"}

def task_cn(task: str) -> str:
    return TASK_CN.get(task, task)
