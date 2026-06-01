"""Map literacy x risk classes to a 3x3 financial persona grid."""
from __future__ import annotations

import joblib
import numpy as np
import pandas as pd
import warnings

from . import config as C

PERSONA_GRID = {
    ("高", "进取"): ("操盘策略家", "The Strategist", "知识扎实且愿意承担风险，适合主动资产配置。"),
    ("高", "平衡"): ("稳健配置师", "The Allocator", "理解风险收益权衡，偏好长期均衡配置。"),
    ("高", "保守"): ("财富守护者", "The Guardian", "金融知识较强，但风险偏好谨慎，重视本金安全。"),
    ("中", "进取"): ("成长冲锋者", "The Climber", "有一定基础且愿意冒险，潜力与风险并存。"),
    ("中", "平衡"): ("平衡实践派", "The Balancer", "中规中矩，适合稳步积累和逐步优化。"),
    ("中", "保守"): ("谨慎储蓄者", "The Saver", "偏好储蓄和低风险选择，适合补强投资知识。"),
    ("低", "进取"): ("莽撞探险家", "The Daredevil", "风险意愿高但知识待补，建议先补课再加仓。"),
    ("低", "平衡"): ("摸索学习者", "The Learner", "正在入门，适合从基础预算和分散配置开始。"),
    ("低", "保守"): ("保本新手", "The Newcomer", "刚起步，优先建立应急金和基础金融知识。"),
}


def resilience_to_score(p_resilient: float) -> int:
    return int(round(100 * float(p_resilient)))


def classify_persona(lit_class: str, risk_class: str) -> dict:
    cn, en, desc = PERSONA_GRID[(lit_class, risk_class)]
    return {
        "name_cn": cn,
        "name_en": en,
        "desc": desc,
        "lit_class": lit_class,
        "risk_class": risk_class,
    }


class PersonaEngine:
    def __init__(self):
        self.lit = joblib.load(C.MODELS_DIR / "literacy_main.pkl")
        self.risk = joblib.load(C.MODELS_DIR / "risk_main.pkl")
        self.res = joblib.load(C.MODELS_DIR / "resilience_main.pkl")

    @staticmethod
    def _prepare_input(X_row: pd.DataFrame) -> pd.DataFrame:
        """Match the training-time numeric/categorical normalization."""
        out = X_row.copy()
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
                            value = str(int(number)) if np.isfinite(number) and number.is_integer() else str(value)
                        except (TypeError, ValueError):
                            value = str(value)
                        value = value.strip()
                        cleaned.append(value if value else np.nan)
                out[col] = pd.Series(cleaned, index=out.index, dtype="object")
        return out

    @staticmethod
    def _probabilities(model, X_row: pd.DataFrame) -> dict[str, float]:
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore",
                message=r"Skipping features without any observed values: \['P51'\]",
                category=UserWarning,
            )
            proba = model.predict_proba(X_row)[0]
        return {str(label): float(score) for label, score in zip(model.classes_, proba)}

    def predict_proba_bundle(self, X_row: pd.DataFrame) -> dict:
        X_row = self._prepare_input(X_row)
        lit_probs = self._probabilities(self.lit, X_row)
        risk_probs = self._probabilities(self.risk, X_row)
        res_probs = self._probabilities(self.res, X_row)

        lit_c = max(lit_probs, key=lit_probs.get)
        risk_c = max(risk_probs, key=risk_probs.get)
        res_c = max(res_probs, key=res_probs.get)
        p_res = res_probs.get("韧性充足", 0.0)

        persona = classify_persona(lit_c, risk_c)
        persona.update({
            "literacy_probs": lit_probs,
            "risk_probs": risk_probs,
            "resilience_probs": res_probs,
            "lit_class": lit_c,
            "risk_class": risk_c,
            "resilience_class": res_c,
            "resilience_score": resilience_to_score(p_res),
        })
        return persona

    def predict(self, X_row) -> dict:
        bundle = self.predict_proba_bundle(X_row)
        keys = ["name_cn", "name_en", "desc", "lit_class", "risk_class", "resilience_class", "resilience_score"]
        return {k: bundle[k] for k in keys}


def grid_distribution(df) -> "pd.DataFrame":
    import pandas as pd

    g = df.dropna(subset=["lit_class", "risk_class"]).groupby(["lit_class", "risk_class"], observed=True).size()
    g = g.rename("count").reset_index()
    g["pct"] = (g["count"] / g["count"].sum() * 100).round(2)
    g["persona"] = g.apply(lambda r: PERSONA_GRID[(r["lit_class"], r["risk_class"])][0], axis=1)
    return g


# ── 人格扩展元数据(图标/配色/趣味长描述);不改动 PERSONA_GRID,避免影响预测流程 ──
# emblem: 供 make_persona_assets.py 绘制原创扁平图标的类型标识
# emoji:  供 Markdown 报告内联显示的图标字符
PERSONA_META = {
    "操盘策略家": {"emoji": "🚀", "emblem": "rocket", "color": "#C03A2B",
        "tagline": "知识满格 + 风险拉满,市场就是我的猎场。",
        "long": "你既看得懂招股书,也扛得住回撤。别人恐惧时你在算赔率,别人贪婪时你在做对冲。"
                "优势是主动配置与逆向操作;要当心的是把高自信误当高胜率——再老练也要给仓位留安全垫。"},
    "稳健配置师": {"emoji": "⚖️", "emblem": "scale", "color": "#2E5EAA",
        "tagline": "懂行而克制,长期均衡才是真功夫。",
        "long": "你理解风险与收益的权衡,不追涨杀跌,靠资产配置和再平衡稳稳变富。"
                "优势是纪律与耐心;要当心的是过度优化——有时'什么都不做'就是最好的操作。"},
    "财富守护者": {"emoji": "🛡️", "emblem": "shield", "color": "#1B998B",
        "tagline": "知识在线,但本金安全永远第一。",
        "long": "你算得清账,却天生厌恶亏损,偏爱稳妥与确定性。"
                "优势是抗风险、不踩雷;要当心的是过度保守可能跑输通胀——可以用一小部分仓位试着'让钱生钱'。"},
    "成长冲锋者": {"emoji": "📈", "emblem": "uparrow", "color": "#E08D2F",
        "tagline": "基础尚可,胆子很大,潜力与风险并存。",
        "long": "你愿意为成长下注,行动力强。优势是敢想敢做、学习曲线陡;"
                "要当心的是知识还没完全跟上仓位——补齐分散投资与风险管理这一课,你会更稳。"},
    "平衡实践派": {"emoji": "☯️", "emblem": "yinyang", "color": "#6A4C93",
        "tagline": "中规中矩,稳步积累的实干派。",
        "long": "你不极端、不冒进,按部就班地把日子过好、把钱攒下。"
                "优势是稳定、可持续;要当心的是容易停在舒适区——定期给自己加一点'认知杠杆',收益会更好。"},
    "谨慎储蓄者": {"emoji": "🐖", "emblem": "piggy", "color": "#3FA34D",
        "tagline": "能省会存,稳字当头。",
        "long": "你是储蓄高手,账户里总有余粮。优势是现金流稳、抗冲击;"
                "要当心的是只存不投,长期购买力会被通胀悄悄稀释——先从低费率指数基金迈出第一步。"},
    "莽撞探险家": {"emoji": "🎲", "emblem": "dice", "color": "#C0392B",
        "tagline": "风险偏好爆表,但知识还在路上。",
        "long": "你天不怕地不怕,什么热门都敢上。热情可嘉,但这是最需要'先补课再加仓'的组合:"
                "优先搞懂分散投资、杠杆与手续费,别让一次冲动回到起点。把好奇心留住,把风险管起来。"},
    "摸索学习者": {"emoji": "📖", "emblem": "book", "color": "#E08D2F",
        "tagline": "正在入门,边学边做。",
        "long": "你已经迈出了第一步,愿意了解、愿意尝试。优势是成长空间大;"
                "建议从记账、应急金和'闭眼定投'的分散组合起步,先把习惯立住,再谈收益。"},
    "保本新手": {"emoji": "🌱", "emblem": "seedling", "color": "#1B998B",
        "tagline": "刚起步,先把地基打牢。",
        "long": "你处在理财的种子期,稳妥是对的。当务之急不是选股,而是建立 3 个月应急金、"
                "理清债务、补齐基础知识。地基越牢,未来长得越高——慢就是快。"},
}
