"""共享中文字体 (cn_font.py)

显式绑定容器内的 Noto Sans CJK 字体(优先用绝对路径,最稳),
保证 matplotlib 图中的中文不出现乱码/方框。所有出图模块统一从这里取字体。
"""
from __future__ import annotations
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

_CANDIDATE_PATHS = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
]
_BOLD_PATHS = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc",
]

FP = None
FP_BOLD = None
HAS_CJK = False

for _p in _CANDIDATE_PATHS:
    if Path(_p).exists():
        try:
            fm.fontManager.addfont(_p)
            FP = fm.FontProperties(fname=_p)
            HAS_CJK = True
            break
        except Exception:
            pass
for _p in _BOLD_PATHS:
    if Path(_p).exists():
        try:
            fm.fontManager.addfont(_p)
            FP_BOLD = fm.FontProperties(fname=_p)
            break
        except Exception:
            pass

if FP_BOLD is None:
    FP_BOLD = FP

# 兜底:若没找到绝对路径,退回按字体名查找
if not HAS_CJK:
    for cand in ["Noto Sans CJK SC", "Noto Sans CJK JP", "WenQuanYi Zen Hei",
                 "Source Han Sans SC", "SimHei", "Microsoft YaHei"]:
        if any(cand in f.name for f in fm.fontManager.ttflist):
            FP = fm.FontProperties(family=cand)
            FP_BOLD = FP
            HAS_CJK = True
            break

if HAS_CJK and FP is not None:
    try:
        plt.rcParams["font.sans-serif"] = [FP.get_name()] + plt.rcParams.get("font.sans-serif", [])
    except Exception:
        pass
plt.rcParams["axes.unicode_minus"] = False


def title(ax, text, **kw):
    ax.set_title(text, fontproperties=FP_BOLD, **kw)


def apply_ticklabels_cn(ax, axis="x"):
    """给已设置好的刻度标签套用中文字体。"""
    labels = ax.get_xticklabels() if axis == "x" else ax.get_yticklabels()
    for lab in labels:
        lab.set_fontproperties(FP)
