"""Persona prediction from either a questionnaire workbook or a stable CSV template."""
from __future__ import annotations

if __package__ in {None, ""}:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import config as C
    from src.persona import PersonaEngine
else:
    from pathlib import Path

    from . import config as C
    from .persona import PersonaEngine

import argparse
import json
from typing import Any

import pandas as pd

QUESTIONNAIRE_SHEET = "问卷填写"
INSTRUCTIONS_SHEET = "填写说明"
OPTIONS_SHEET = "选项字典"
MAPPING_SHEET = "开发映射"
RESULT_SHEET = "预测结果"
MAX_TEMPLATE_ROWS = 501

REQUIRED_MODEL_FILES = [
    C.MODELS_DIR / "literacy_main.pkl",
    C.MODELS_DIR / "risk_main.pkl",
    C.MODELS_DIR / "resilience_main.pkl",
    C.MODELS_DIR / "metrics.json",
]

FIELD_SPECS: list[dict[str, Any]] = [
    {
        "field_key": "respondent_id",
        "legacy_column": "姓名或编号",
        "question_no": "Q01",
        "section": "基础信息",
        "prompt": "受试者姓名或编号",
        "example": "demo_001",
        "feature": None,
        "description": "测试对象标识，可填姓名、昵称、学号或编号。",
        "required": True,
        "kind": "text",
    },
    {
        "field_key": "age",
        "legacy_column": "年龄",
        "question_no": "Q02",
        "section": "基础信息",
        "prompt": "年龄（填写实际年龄）",
        "example": 32,
        "feature": "A3a",
        "description": "填写实际年龄，脚本会自动映射到模型年龄分组。",
        "required": False,
        "kind": "age",
    },
    {
        "field_key": "gender",
        "legacy_column": "性别",
        "question_no": "Q03",
        "section": "基础信息",
        "prompt": "性别",
        "example": "女",
        "feature": "A50a",
        "description": "请选择男或女。",
        "required": False,
        "kind": "choice",
        "mapping": {"男": 1, "女": 2},
    },
    {
        "field_key": "ethnicity_group",
        "legacy_column": "族裔",
        "question_no": "Q04",
        "section": "基础信息",
        "prompt": "族裔分类",
        "example": "非白人",
        "feature": "A4a",
        "description": "当前模型口径仅区分白人非西语裔与非白人两类。",
        "required": False,
        "kind": "choice",
        "mapping": {"白人非西语裔": 1, "非白人": 2},
    },
    {
        "field_key": "education",
        "legacy_column": "最高学历",
        "question_no": "Q05",
        "section": "基础信息",
        "prompt": "最高学历",
        "example": "学士",
        "feature": "A5",
        "description": "按最高完成学历填写。",
        "required": False,
        "kind": "choice",
        "mapping": {
            "未完成高中": 1,
            "高中毕业": 2,
            "GED或同等学历": 3,
            "大学未毕业": 4,
            "副学士": 5,
            "学士": 6,
            "研究生及以上": 7,
        },
    },
    {
        "field_key": "marital_status",
        "legacy_column": "婚姻状态",
        "question_no": "Q06",
        "section": "基础信息",
        "prompt": "婚姻状态",
        "example": "已婚",
        "feature": "A6",
        "description": "按当前婚姻状态选择。",
        "required": False,
        "kind": "choice",
        "mapping": {"已婚": 1, "单身": 2, "分居": 3, "离婚": 4, "丧偶": 5},
    },
    {
        "field_key": "living_arrangement",
        "legacy_column": "居住安排",
        "question_no": "Q07",
        "section": "基础信息",
        "prompt": "当前居住安排",
        "example": "与伴侣同住",
        "feature": "A7",
        "description": "按当前主要居住状态选择。",
        "required": False,
        "kind": "choice",
        "mapping": {
            "独居": 1,
            "与伴侣同住": 2,
            "住在父母家": 3,
            "与其他家人朋友或室友同住": 4,
        },
    },
    {
        "field_key": "dependent_children",
        "legacy_column": "经济依赖子女数量",
        "question_no": "Q08",
        "section": "基础信息",
        "prompt": "经济上依赖你的子女数量",
        "example": "1",
        "feature": "A11",
        "description": "没有子女和有子女但不再经济依赖要分开填。",
        "required": False,
        "kind": "choice",
        "mapping": {
            "1": 1,
            "2": 2,
            "3": 3,
            "4个及以上": 4,
            "没有经济依赖子女": 5,
            "没有子女": 6,
        },
    },
    {
        "field_key": "income_band",
        "legacy_column": "年收入区间",
        "question_no": "Q09",
        "section": "基础信息",
        "prompt": "家庭年收入区间",
        "example": "75000-99999",
        "feature": "A8",
        "description": "按问卷预设区间选择，不填精确金额。",
        "required": False,
        "kind": "choice",
        "mapping": {
            "<15000": 1,
            "15000-24999": 2,
            "25000-34999": 3,
            "35000-49999": 4,
            "50000-74999": 5,
            "75000-99999": 6,
            "100000-149999": 7,
            "150000-199999": 8,
            "200000-299999": 9,
            "300000+": 10,
        },
    },
    {
        "field_key": "military_service",
        "legacy_column": "军旅经历",
        "question_no": "Q10",
        "section": "基础信息",
        "prompt": "军旅经历",
        "example": "从未服役",
        "feature": "AM21",
        "description": "按是否现役、曾服役或从未服役选择。",
        "required": False,
        "kind": "choice",
        "mapping": {"现役": 1, "曾服役": 2, "从未服役": 3},
    },
    {
        "field_key": "employment_status",
        "legacy_column": "当前工作状态",
        "question_no": "Q11",
        "section": "基础信息",
        "prompt": "当前工作状态",
        "example": "全职受雇",
        "feature": "A9",
        "description": "按当前主要工作状态选择。",
        "required": False,
        "kind": "choice",
        "mapping": {
            "自雇": 1,
            "全职受雇": 2,
            "兼职受雇": 3,
            "全职家务": 4,
            "全日制学生": 5,
            "因病或残障无法工作": 6,
            "失业或暂时下岗": 7,
            "退休": 8,
        },
    },
    {
        "field_key": "owns_home",
        "legacy_column": "是否自有住房",
        "question_no": "Q12",
        "section": "财务状态",
        "prompt": "你是否拥有自住房",
        "example": "是",
        "feature": "Ea_1",
        "description": "按是否拥有自住房填写。",
        "required": False,
        "kind": "choice",
        "mapping": {"是": 1, "否": 2},
    },
    {
        "field_key": "has_mortgage",
        "legacy_column": "是否有房贷",
        "question_no": "Q13",
        "section": "财务状态",
        "prompt": "你是否仍有住房按揭或房贷",
        "example": "是",
        "feature": "E7",
        "description": "按是否存在住房按揭或房贷填写。",
        "required": False,
        "kind": "choice",
        "mapping": {"是": 1, "否": 2},
    },
    {
        "field_key": "mortgage_late_count",
        "legacy_column": "过去12个月房贷逾期次数",
        "question_no": "Q14",
        "section": "财务状态",
        "prompt": "过去12个月房贷逾期次数",
        "example": "从不",
        "feature": "E15",
        "description": "按过去12个月逾期次数选择。",
        "required": False,
        "kind": "choice",
        "mapping": {"从不": 1, "1次": 2, "多于1次": 3},
    },
    {
        "field_key": "financial_satisfaction",
        "legacy_column": "财务满意度",
        "question_no": "Q15",
        "section": "财务状态",
        "prompt": "你对当前个人财务状况的满意度（1-10）",
        "example": 7,
        "feature": "J1",
        "description": "1 代表非常不满意，10 代表非常满意。",
        "required": False,
        "kind": "int_range",
        "min": 1,
        "max": 10,
    },
    {
        "field_key": "spending_balance",
        "legacy_column": "收支情况",
        "question_no": "Q16",
        "section": "财务状态",
        "prompt": "通常情况下你的支出与收入关系",
        "example": "支出少于收入",
        "feature": "J3",
        "description": "按最符合的收支状态选择。",
        "required": False,
        "kind": "choice",
        "mapping": {"支出少于收入": 1, "支出多于收入": 2, "支出约等于收入": 3},
    },
    {
        "field_key": "credit_record_self_rating",
        "legacy_column": "当前信用记录自评",
        "question_no": "Q17",
        "section": "财务状态",
        "prompt": "你对自己当前信用记录的自我评价",
        "example": "较好",
        "feature": "J32",
        "description": "按从很差到很好的五级主观评价填写。",
        "required": False,
        "kind": "choice",
        "mapping": {"很差": 1, "较差": 2, "一般": 3, "较好": 4, "很好": 5},
    },
    {
        "field_key": "daily_finance_confidence",
        "legacy_column": "自评日常财务处理能力",
        "question_no": "Q18",
        "section": "财务状态",
        "prompt": "我有信心处理日常财务事务（1-7）",
        "example": 6,
        "feature": "M1_1",
        "description": "1 代表强烈不同意，7 代表强烈同意。",
        "required": False,
        "kind": "int_range",
        "min": 1,
        "max": 7,
    },
    {
        "field_key": "finance_knowledge_self_rating",
        "legacy_column": "自评整体金融知识",
        "question_no": "Q19",
        "section": "财务状态",
        "prompt": "你对自己整体金融知识的自评（1-7）",
        "example": 5,
        "feature": "M4",
        "description": "1 代表非常低，7 代表非常高。",
        "required": False,
        "kind": "int_range",
        "min": 1,
        "max": 7,
    },
    {
        "field_key": "has_checking_account",
        "legacy_column": "是否有支票账户",
        "question_no": "Q20",
        "section": "账户与投资",
        "prompt": "你是否拥有支票账户",
        "example": "是",
        "feature": "B1",
        "description": "按是否拥有支票账户填写。",
        "required": False,
        "kind": "choice",
        "mapping": {"是": 1, "否": 2},
    },
    {
        "field_key": "has_savings_account",
        "legacy_column": "是否有储蓄账户或定存",
        "question_no": "Q21",
        "section": "账户与投资",
        "prompt": "你是否拥有储蓄账户或定期存款",
        "example": "是",
        "feature": "B2",
        "description": "按是否拥有储蓄账户或定存填写。",
        "required": False,
        "kind": "choice",
        "mapping": {"是": 1, "否": 2},
    },
    {
        "field_key": "overdrafts_checking",
        "legacy_column": "是否偶尔透支支票账户",
        "question_no": "Q22",
        "section": "账户与投资",
        "prompt": "你是否会偶尔透支支票账户",
        "example": "否",
        "feature": "B4",
        "description": "按是否会出现偶尔透支填写。",
        "required": False,
        "kind": "choice",
        "mapping": {"是": 1, "否": 2},
    },
    {
        "field_key": "has_non_retirement_investment",
        "legacy_column": "是否持有非退休投资",
        "question_no": "Q23",
        "section": "账户与投资",
        "prompt": "你是否持有非退休类投资资产",
        "example": "是",
        "feature": "B14",
        "description": "包括股票、债券、基金等非退休投资。",
        "required": False,
        "kind": "choice",
        "mapping": {"是": 1, "否": 2},
    },
    {
        "field_key": "has_employer_retirement_plan",
        "legacy_column": "是否有雇主退休计划",
        "question_no": "Q24",
        "section": "账户与投资",
        "prompt": "你是否参加雇主提供的退休计划",
        "example": "是",
        "feature": "C1",
        "description": "按是否拥有雇主退休计划填写。",
        "required": False,
        "kind": "choice",
        "mapping": {"是": 1, "否": 2},
    },
    {
        "field_key": "has_individual_retirement_account",
        "legacy_column": "是否有个人退休账户",
        "question_no": "Q25",
        "section": "账户与投资",
        "prompt": "你是否拥有个人退休账户",
        "example": "否",
        "feature": "C4",
        "description": "按是否拥有 IRA 等个人退休账户填写。",
        "required": False,
        "kind": "choice",
        "mapping": {"是": 1, "否": 2},
    },
    {
        "field_key": "credit_card_count",
        "legacy_column": "信用卡数量",
        "question_no": "Q26",
        "section": "信贷与教育",
        "prompt": "你名下大约有多少张信用卡",
        "example": 3,
        "feature": "F1",
        "description": "填写实际张数，脚本会自动映射到问卷分档。",
        "required": False,
        "kind": "credit_cards",
    },
    {
        "field_key": "auto_loan_count_5y",
        "legacy_column": "过去5年汽车抵押贷款次数",
        "question_no": "Q27",
        "section": "信贷与教育",
        "prompt": "过去5年你办过几次汽车抵押贷款",
        "example": "从不",
        "feature": "G25_1",
        "description": "按近 5 年的汽车抵押贷款次数选择。",
        "required": False,
        "kind": "choice",
        "mapping": {"从不": 1, "1次": 2, "2次": 3, "3次": 4, "4次及以上": 5},
    },
    {
        "field_key": "financial_education",
        "legacy_column": "是否获得过金融教育",
        "question_no": "Q28",
        "section": "信贷与教育",
        "prompt": "你是否接受过金融教育课程",
        "example": "有且参加",
        "feature": "M20",
        "description": "区分有课程但未参加、有且参加、完全没有三种情况。",
        "required": False,
        "kind": "choice",
        "mapping": {"有但未参加": 1, "有且参加": 2, "没有": 3},
    },
    {
        "field_key": "large_family_gift",
        "legacy_column": "是否收过父母祖辈约7万元人民币以上赠与",
        "question_no": "Q29",
        "section": "信贷与教育",
        "prompt": "是否收过父母或祖辈约 7 万元人民币以上赠与",
        "example": "否",
        "feature": "P51",
        "description": "按是否收到过大额家庭赠与填写；这是对原始 NFCS “10,000 USD” 口径的人民币本地化表达，不代表实时汇率换算。",
        "required": False,
        "kind": "choice",
        "mapping": {"是": 1, "否": 2},
    },
]

_ENGINE: PersonaEngine | None = None
_EXPECTED_FEATURES: list[str] | None = None

SECTION_STYLES = {
    "基础信息": "FDE68A",
    "财务状态": "BFDBFE",
    "账户与投资": "C7F9CC",
    "信贷与教育": "FBCFE8",
}


def questionnaire_column(spec: dict[str, Any]) -> str:
    suffix = "（必填）" if spec["required"] else ""
    return f"{spec['question_no']} {spec['prompt']}{suffix}"


def _template_columns() -> list[str]:
    return [spec["legacy_column"] for spec in FIELD_SPECS]


def _accepted_columns(spec: dict[str, Any]) -> list[str]:
    aliases = [spec["legacy_column"], questionnaire_column(spec), spec["field_key"], spec["question_no"]]
    # Preserve order while removing duplicates.
    return list(dict.fromkeys(aliases))


def _allowed_values_text(spec: dict[str, Any]) -> str:
    if spec["kind"] == "choice":
        return " / ".join(spec["mapping"].keys())
    if spec["kind"] == "int_range":
        return f"{spec['min']} 到 {spec['max']} 的整数"
    if spec["kind"] == "age":
        return "18 岁及以上整数年龄"
    if spec["kind"] == "credit_cards":
        return "0 及以上整数张数"
    return "自由填写"


def _coding_rule_text(spec: dict[str, Any]) -> str:
    if spec["kind"] == "choice":
        return "；".join(f"{label}->{code}" for label, code in spec["mapping"].items())
    if spec["kind"] == "int_range":
        return f"数值原样保留，允许范围 {spec['min']}-{spec['max']}"
    if spec["kind"] == "age":
        return "18-24->1；25-34->2；35-44->3；45-54->4；55-64->5；65+->6"
    if spec["kind"] == "credit_cards":
        return "0->7；1->1；2-3->2；4-8->3；9-12->4；13-20->5；21+->6"
    return "不做编码转换"


def _question_label(spec: dict[str, Any]) -> str:
    return f"{spec['question_no']} {spec['legacy_column']}"


def _code_from_age(value: object) -> int | None:
    if value is None or pd.isna(value) or str(value).strip() == "":
        return None
    age = int(float(value))
    if age < 18:
        raise ValueError("年龄必须至少为 18 岁。")
    if age <= 24:
        return 1
    if age <= 34:
        return 2
    if age <= 44:
        return 3
    if age <= 54:
        return 4
    if age <= 64:
        return 5
    return 6


def _code_from_credit_cards(value: object) -> int | None:
    if value is None or pd.isna(value) or str(value).strip() == "":
        return None
    count = int(float(value))
    if count < 0:
        raise ValueError("信用卡数量不能为负数。")
    if count == 0:
        return 7
    if count == 1:
        return 1
    if count <= 3:
        return 2
    if count <= 8:
        return 3
    if count <= 12:
        return 4
    if count <= 20:
        return 5
    return 6


def _choice_to_code(value: object, mapping: dict[str, int], spec: dict[str, Any]) -> int | None:
    if value is None or pd.isna(value) or str(value).strip() == "":
        return None
    if isinstance(value, (int, float)) and not pd.isna(value):
        numeric = int(value)
        if numeric in mapping.values():
            return numeric
    text = str(value).strip()
    if text in mapping:
        return mapping[text]
    if text.isdigit():
        numeric = int(text)
        if numeric in mapping.values():
            return numeric
    allowed = _allowed_values_text(spec)
    raise ValueError(f"{_question_label(spec)} 的取值 '{text}' 不在允许选项中，可填写: {allowed}。")


def _int_in_range(value: object, minimum: int, maximum: int, spec: dict[str, Any]) -> int | None:
    if value is None or pd.isna(value) or str(value).strip() == "":
        return None
    number = int(float(value))
    if number < minimum or number > maximum:
        raise ValueError(f"{_question_label(spec)} 必须在 {minimum} 到 {maximum} 之间。")
    return number


def _load_expected_features() -> list[str]:
    global _EXPECTED_FEATURES
    if _EXPECTED_FEATURES is None:
        metrics = json.loads((C.MODELS_DIR / "metrics.json").read_text(encoding="utf-8"))
        _EXPECTED_FEATURES = metrics["literacy"]["features"]
    return list(_EXPECTED_FEATURES)


def _ensure_models_exist() -> None:
    missing = [str(path) for path in REQUIRED_MODEL_FILES if not path.exists()]
    if missing:
        joined = "\n".join(missing)
        raise FileNotFoundError(
            "缺少已训练模型或指标文件，请先运行 `python -m src.run_all` 生成论文默认模型产物。\n"
            f"缺失文件:\n{joined}"
        )


def _get_engine() -> PersonaEngine:
    global _ENGINE
    if _ENGINE is None:
        _ENGINE = PersonaEngine()
    return _ENGINE


def build_template_frame() -> pd.DataFrame:
    sample = {spec["legacy_column"]: spec["example"] for spec in FIELD_SPECS}
    return pd.DataFrame([sample], columns=_template_columns())


def build_template_readme() -> pd.DataFrame:
    rows = []
    for spec in FIELD_SPECS:
        rows.append({
            "字段键": spec["field_key"],
            "旧版CSV列名": spec["legacy_column"],
            "问卷列名": questionnaire_column(spec),
            "题号": spec["question_no"],
            "所属部分": spec["section"],
            "对应模型字段": spec["feature"] or "(仅标识列)",
            "是否必填": "是" if spec["required"] else "否",
            "填写说明": spec["description"],
            "允许选项或范围": _allowed_values_text(spec),
            "编码规则": _coding_rule_text(spec),
            "示例值": spec["example"],
        })
    return pd.DataFrame(rows)


def build_questionnaire_frame() -> pd.DataFrame:
    sample = {questionnaire_column(spec): spec["example"] for spec in FIELD_SPECS}
    return pd.DataFrame([sample], columns=[questionnaire_column(spec) for spec in FIELD_SPECS])


def build_questionnaire_dictionary() -> pd.DataFrame:
    rows = []
    for spec in FIELD_SPECS:
        rows.append({
            "题号": spec["question_no"],
            "所属部分": spec["section"],
            "问卷列名": questionnaire_column(spec),
            "允许填写值": _allowed_values_text(spec),
            "示例值": spec["example"],
            "对应NFCS特征": spec["feature"] or "(仅标识列)",
            "编码规则": _coding_rule_text(spec),
            "填写说明": spec["description"],
        })
    return pd.DataFrame(rows)


def build_developer_mapping() -> pd.DataFrame:
    rows = []
    for spec in FIELD_SPECS:
        rows.append({
            "question_no": spec["question_no"],
            "section": spec["section"],
            "field_key": spec["field_key"],
            "questionnaire_column": questionnaire_column(spec),
            "legacy_column": spec["legacy_column"],
            "model_feature": spec["feature"] or "",
            "kind": spec["kind"],
            "required": spec["required"],
            "allowed_values": _allowed_values_text(spec),
            "coding_rule": _coding_rule_text(spec),
        })
    return pd.DataFrame(rows)


def _find_source_column(df: pd.DataFrame, spec: dict[str, Any]) -> str | None:
    for alias in _accepted_columns(spec):
        if alias in df.columns:
            return alias
    return None


def _empty_series(df: pd.DataFrame) -> pd.Series:
    return pd.Series([pd.NA] * len(df), index=df.index, dtype="object")


def _to_model_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    if df.empty:
        raise ValueError("输入文件没有可预测的行。")

    out = pd.DataFrame(index=df.index)
    audit = pd.DataFrame(index=df.index)
    missing_required_columns: list[str] = []

    for spec in FIELD_SPECS:
        source_col = _find_source_column(df, spec)
        if source_col is None:
            if spec["required"]:
                missing_required_columns.append(questionnaire_column(spec))
            series = _empty_series(df)
        else:
            series = df[source_col]

        if spec["required"]:
            if source_col is None:
                continue
            blanks = series.fillna("").astype(str).str.strip().eq("")
            if blanks.any():
                first_row = int(blanks[blanks].index[0]) + 2
                raise ValueError(f"第 {first_row} 行缺少必填题 {_question_label(spec)}。")

        audit[spec["legacy_column"]] = series
        if spec["feature"] is None:
            continue

        values = []
        for idx, value in series.items():
            try:
                if spec["kind"] == "choice":
                    code = _choice_to_code(value, spec["mapping"], spec)
                elif spec["kind"] == "age":
                    code = _code_from_age(value)
                elif spec["kind"] == "credit_cards":
                    code = _code_from_credit_cards(value)
                elif spec["kind"] == "int_range":
                    code = _int_in_range(value, spec["min"], spec["max"], spec)
                else:
                    code = value
            except ValueError as exc:
                row_no = int(idx) + 2
                raise ValueError(f"第 {row_no} 行 {exc}") from exc
            values.append(code)
        out[spec["feature"]] = values

    if missing_required_columns:
        joined = "；".join(missing_required_columns)
        raise ValueError(f"输入文件缺少必填列: {joined}")

    return out, audit


def _result_explanation(row: pd.Series) -> str:
    score = int(row["resilience_score"])
    if score >= 80:
        resilience_note = "财务韧性较强。"
    elif score >= 60:
        resilience_note = "财务韧性中等偏稳。"
    elif score >= 40:
        resilience_note = "财务韧性一般，建议补足缓冲。"
    else:
        resilience_note = "财务韧性偏弱，建议优先补应急能力。"
    return f"{row['name_cn']}：{row['desc']} 当前韧性分 {score}，{resilience_note}"


def predict_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    _ensure_models_exist()
    X, audit = _to_model_frame(df)
    expected = _load_expected_features()
    missing_features = [col for col in expected if col not in X.columns]
    if missing_features:
        raise ValueError(f"内部模板缺少模型特征列: {missing_features}")
    X = X.reindex(columns=expected)

    engine = _get_engine()
    rows: list[dict[str, Any]] = []
    for idx in X.index:
        x_row = X.loc[[idx]]
        bundle = engine.predict_proba_bundle(x_row)
        record = audit.loc[idx].to_dict()
        for feature in expected:
            record[f"model_{feature}"] = x_row.iloc[0][feature]
        record.update({
            "lit_class": bundle["lit_class"],
            "risk_class": bundle["risk_class"],
            "resilience_class": bundle["resilience_class"],
            "resilience_score": bundle["resilience_score"],
            "persona_name_cn": bundle["name_cn"],
            "persona_name_en": bundle["name_en"],
            "persona_desc": bundle["desc"],
        })
        for label, score in bundle["literacy_probs"].items():
            record[f"prob_lit_{label}"] = round(score, 6)
        for label, score in bundle["risk_probs"].items():
            record[f"prob_risk_{label}"] = round(score, 6)
        for label, score in bundle["resilience_probs"].items():
            record[f"prob_res_{label}"] = round(score, 6)
        record["result_summary"] = _result_explanation(pd.Series({
            "name_cn": bundle["name_cn"],
            "desc": bundle["desc"],
            "resilience_score": bundle["resilience_score"],
        }))
        rows.append(record)
    return pd.DataFrame(rows)


def _require_openpyxl():
    try:
        from openpyxl import Workbook, load_workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
        from openpyxl.worksheet.datavalidation import DataValidation
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise RuntimeError(
            "当前环境缺少 openpyxl，无法读写 Excel 问卷。请先执行 `pip install -r requirements.txt`。"
        ) from exc
    return Workbook, load_workbook, Alignment, Font, PatternFill, get_column_letter, DataValidation


def _set_column_widths(ws, get_column_letter) -> None:
    for idx, column_cells in enumerate(ws.columns, start=1):
        values = [str(cell.value) for cell in column_cells if cell.value is not None]
        max_len = max((len(value) for value in values), default=10)
        ws.column_dimensions[get_column_letter(idx)].width = min(max(max_len + 2, 12), 42)


def _style_header(ws, PatternFill, Font, Alignment) -> None:
    header_font = Font(bold=True, color="111827")
    for idx, spec in enumerate(FIELD_SPECS, start=1):
        fill = PatternFill("solid", fgColor=SECTION_STYLES.get(spec["section"], "E5E7EB"))
        cell = ws.cell(row=1, column=idx)
        cell.font = header_font
        cell.fill = fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.auto_filter.ref = ws.dimensions
    ws.freeze_panes = "A2"


def _write_instructions_sheet(ws) -> None:
    _, _, Alignment, Font, PatternFill, _, _ = _require_openpyxl()
    rows = [
        ("项目", "内容"),
        ("这份文件用来做什么", "给任意 1 人或多人填写问卷，然后直接调用当前仓库已训练模型输出人格画像结果。"),
        ("在哪填写问卷", f"请打开 `{QUESTIONNAIRE_SHEET}` sheet，每一行代表 1 个受试者。"),
        ("从哪一行开始填", "第 2 行是一条演示样例，你可以直接覆盖它，也可以保留它并从第 3 行开始新增。"),
        ("哪些题目必填", "标题里带“（必填）”的列必须填写；其余可留空。"),
        ("运行哪个入口", "终端运行：python -m src.predict_persona --input <问卷xlsx> --output <结果xlsx>"),
        ("如果使用 IDE", "请运行模块 `src.predict_persona` 的 `main` 入口，不建议直接裸跑文件路径。"),
        ("结果输出到哪", f"脚本会把结果保存到你在 `--output` 中指定的路径，建议放在 `notes/examples/persona_test_result.xlsx`。"),
        ("输出里有什么", "会包含三任务预测类别、韧性分、九宫格人格名、中英文描述、各类别概率，以及标准化模型输入回显列 `model_*`。"),
        ("批量 CSV 路线", "如果要走程序化批处理，可运行 `python -m src.predict_persona --write-template notes/examples/persona_test_template.csv` 生成稳定 CSV 模板。"),
    ]
    for row in rows:
        ws.append(row)
    title_fill = PatternFill("solid", fgColor="D9EAF7")
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = title_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
    for column in ("A", "B"):
        ws.column_dimensions[column].width = 28 if column == "A" else 90
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=1, max_col=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    ws.freeze_panes = "A2"


def _write_questionnaire_sheet(ws) -> None:
    _, _, Alignment, Font, PatternFill, get_column_letter, DataValidation = _require_openpyxl()
    form_df = build_questionnaire_frame()
    ws.append(form_df.columns.tolist())
    ws.append(form_df.iloc[0].tolist())
    _style_header(ws, PatternFill, Font, Alignment)

    for idx, spec in enumerate(FIELD_SPECS, start=1):
        col = get_column_letter(idx)
        if spec["kind"] == "choice":
            options = ",".join(spec["mapping"].keys())
            dv = DataValidation(type="list", formula1=f'"{options}"', allow_blank=not spec["required"])
        elif spec["kind"] == "int_range":
            dv = DataValidation(
                type="whole",
                operator="between",
                formula1=str(spec["min"]),
                formula2=str(spec["max"]),
                allow_blank=not spec["required"],
            )
        elif spec["kind"] == "age":
            dv = DataValidation(
                type="whole",
                operator="between",
                formula1="18",
                formula2="120",
                allow_blank=not spec["required"],
            )
        elif spec["kind"] == "credit_cards":
            dv = DataValidation(
                type="whole",
                operator="between",
                formula1="0",
                formula2="99",
                allow_blank=not spec["required"],
            )
        else:
            dv = None
        if dv is not None:
            dv.promptTitle = _question_label(spec)
            dv.prompt = spec["description"]
            dv.errorTitle = "输入值不符合问卷要求"
            dv.error = f"{_question_label(spec)} 可填写: {_allowed_values_text(spec)}"
            ws.add_data_validation(dv)
            dv.add(f"{col}2:{col}{MAX_TEMPLATE_ROWS}")
        ws.cell(row=2, column=idx).alignment = Alignment(vertical="top", wrap_text=True)

    _set_column_widths(ws, get_column_letter)


def _write_dictionary_sheet(ws) -> None:
    _, _, Alignment, Font, PatternFill, get_column_letter, _ = _require_openpyxl()
    df = build_questionnaire_dictionary()
    ws.append(df.columns.tolist())
    for row in df.itertuples(index=False):
        ws.append(list(row))
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="E5E7EB")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    ws.freeze_panes = "A2"
    _set_column_widths(ws, get_column_letter)


def _write_mapping_sheet(ws) -> None:
    _, _, Alignment, Font, PatternFill, get_column_letter, _ = _require_openpyxl()
    df = build_developer_mapping()
    ws.append(df.columns.tolist())
    for row in df.itertuples(index=False):
        ws.append(list(row))
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="E5E7EB")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    ws.freeze_panes = "A2"
    _set_column_widths(ws, get_column_letter)


def write_questionnaire(path: Path) -> None:
    Workbook, _, _, _, _, _, _ = _require_openpyxl()
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    default_ws = wb.active
    wb.remove(default_ws)
    ws_info = wb.create_sheet(INSTRUCTIONS_SHEET)
    ws_form = wb.create_sheet(QUESTIONNAIRE_SHEET)
    ws_dict = wb.create_sheet(OPTIONS_SHEET)
    ws_map = wb.create_sheet(MAPPING_SHEET)
    _write_instructions_sheet(ws_info)
    _write_questionnaire_sheet(ws_form)
    _write_dictionary_sheet(ws_dict)
    _write_mapping_sheet(ws_map)
    wb.save(path)


def _read_input_frame(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path, encoding="utf-8-sig")
    if suffix in {".xlsx", ".xlsm", ".xls"}:
        _require_openpyxl()
        workbook = pd.ExcelFile(path)
        sheet_name = QUESTIONNAIRE_SHEET if QUESTIONNAIRE_SHEET in workbook.sheet_names else workbook.sheet_names[0]
        return pd.read_excel(path, sheet_name=sheet_name, dtype=object)
    raise ValueError(f"暂不支持的输入格式: {path.suffix}")


def _write_output_frame(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        df.to_csv(path, index=False, encoding="utf-8-sig")
        return
    if suffix not in {".xlsx", ".xlsm"}:
        raise ValueError(f"暂不支持的输出格式: {path.suffix}")

    _, load_workbook, Alignment, Font, PatternFill, get_column_letter, _ = _require_openpyxl()
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=RESULT_SHEET)
    wb = load_workbook(path)
    ws = wb[RESULT_SHEET]
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="D9EAF7")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    _set_column_widths(ws, get_column_letter)
    wb.save(path)


def predict_file(input_path: Path, output_path: Path) -> pd.DataFrame:
    input_df = _read_input_frame(input_path)
    result = predict_dataframe(input_df)
    _write_output_frame(result, output_path)
    return result


def write_template(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    build_template_frame().to_csv(path, index=False, encoding="utf-8-sig")
    info_path = path.with_name(path.stem + "_README.csv")
    build_template_readme().to_csv(info_path, index=False, encoding="utf-8-sig")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Predict persona results from a questionnaire workbook or CSV template.")
    parser.add_argument("--input", type=Path, help="Path to the filled questionnaire file (.csv or .xlsx).")
    parser.add_argument("--output", type=Path, help="Path to save prediction results (.csv or .xlsx).")
    parser.add_argument(
        "--write-template",
        type=Path,
        help="Write a stable CSV template and matching README CSV, then exit.",
    )
    parser.add_argument(
        "--write-questionnaire",
        type=Path,
        help="Write a human-friendly Excel questionnaire workbook, then exit.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.write_template:
        write_template(args.write_template)
        print(f"[predict_persona] CSV template written to {args.write_template}")
        print(f"[predict_persona] field guide written to {args.write_template.with_name(args.write_template.stem + '_README.csv')}")
        return

    if args.write_questionnaire:
        write_questionnaire(args.write_questionnaire)
        print(f"[predict_persona] questionnaire workbook written to {args.write_questionnaire}")
        print(f"[predict_persona] fill the `{QUESTIONNAIRE_SHEET}` sheet, then run with --input / --output.")
        return

    if not args.input or not args.output:
        raise SystemExit(
            "请提供 `--input` 和 `--output`，或使用 `--write-questionnaire` / `--write-template` 生成模板。"
        )

    result = predict_file(args.input, args.output)
    print(f"[predict_persona] predicted {len(result)} row(s) -> {args.output}")
    print("[predict_persona] results include persona classes, resilience score, probability columns, and model input audit fields.")


if __name__ == "__main__":
    main()
