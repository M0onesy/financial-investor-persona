"""人格图标与图鉴 (make_persona_assets.py)

为 9 种金融人格绘制**原创**扁平图标(matplotlib 几何图形,无版权问题),
并拼成一张 3×3 "金融人格图鉴",每格含图标 + 中文名 + 英文名 + 趣味标语。
"""
from __future__ import annotations
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import (FancyBboxPatch, Circle, Polygon, Rectangle,
                                Wedge, FancyArrow, Ellipse)

from . import config as C
from . import persona as P
from . import cn_font as FT

ICON_DIR = C.FIG_DIR / "personas"
ICON_DIR.mkdir(parents=True, exist_ok=True)


# ── 各 emblem 的画法(在 [0,1]x[0,1] 坐标内绘制,fg 为前景色)──
def _rocket(ax, fg):
    ax.add_patch(Polygon([[.5, .9], [.36, .5], [.64, .5]], fc=fg, ec="none"))
    ax.add_patch(FancyBboxPatch((.4, .25), .2, .3, boxstyle="round,pad=0.01", fc=fg, ec="none"))
    ax.add_patch(Polygon([[.4, .35], [.28, .22], [.4, .28]], fc=fg, ec="none"))
    ax.add_patch(Polygon([[.6, .35], [.72, .22], [.6, .28]], fc=fg, ec="none"))
    ax.add_patch(Circle((.5, .45), .05, fc="white", ec="none"))
    ax.add_patch(Polygon([[.45, .25], [.55, .25], [.5, .1]], fc="#FFB100", ec="none"))

def _scale(ax, fg):
    ax.add_patch(Rectangle((.49, .2), .02, .55, fc=fg))
    ax.add_patch(Rectangle((.2, .72), .6, .03, fc=fg))
    ax.add_patch(Circle((.5, .78), .04, fc=fg))
    for cx in (.27, .73):
        ax.plot([cx, cx], [.55, .73], color=fg, lw=1.5)
        ax.add_patch(Wedge((cx, .55), .1, 200, 340, fc=fg, ec="none"))
    ax.add_patch(Rectangle((.34, .16), .32, .04, fc=fg))

def _shield(ax, fg):
    ax.add_patch(Polygon([[.5, .9], [.8, .78], [.8, .45], [.5, .15], [.2, .45], [.2, .78]],
                         fc=fg, ec="none"))
    ax.add_patch(Polygon([[.5, .78], [.66, .7], [.66, .5], [.5, .34], [.34, .5], [.34, .7]],
                         fc="white", ec="none", alpha=.85))
    ax.plot([.42, .49, .62], [.58, .5, .68], color=fg, lw=3)

def _uparrow(ax, fg):
    for i, h in enumerate([.3, .45, .6]):
        ax.add_patch(Rectangle((.25 + i * .16, .2), .1, h, fc=fg, alpha=.55 + i * .15))
    ax.add_patch(FancyArrow(.2, .35, .55, .38, width=.02, head_width=.12,
                            head_length=.1, fc=C.PALETTE[3], ec="none", length_includes_head=True))

def _yinyang(ax, fg):
    ax.add_patch(Wedge((.5, .5), .32, 90, 270, fc=fg))
    ax.add_patch(Wedge((.5, .5), .32, 270, 90, fc="white", ec=fg, lw=1))
    ax.add_patch(Circle((.5, .66), .16, fc=fg))
    ax.add_patch(Circle((.5, .34), .16, fc="white", ec=fg, lw=1))
    ax.add_patch(Circle((.5, .66), .05, fc="white"))
    ax.add_patch(Circle((.5, .34), .05, fc=fg))

def _piggy(ax, fg):
    ax.add_patch(Ellipse((.5, .45), .5, .36, fc=fg, ec="none"))
    ax.add_patch(Circle((.74, .5), .09, fc=fg))
    ax.add_patch(Circle((.77, .5), .03, fc="white"))
    ax.add_patch(Polygon([[.3, .62], [.4, .62], [.34, .74]], fc=fg))
    ax.add_patch(Circle((.6, .55), .03, fc="white"))
    ax.add_patch(Rectangle((.47, .62), .06, .04, fc="#FFB100"))  # 投币口
    for x in (.36, .5, .64):
        ax.add_patch(Rectangle((x, .2), .05, .08, fc=fg))

def _dice(ax, fg):
    ax.add_patch(FancyBboxPatch((.28, .28), .44, .44, boxstyle="round,pad=0.02", fc=fg, ec="none"))
    for (dx, dy) in [(.38, .62), (.62, .62), (.5, .5), (.38, .38), (.62, .38)]:
        ax.add_patch(Circle((dx, dy), .045, fc="white"))

def _book(ax, fg):
    ax.add_patch(Polygon([[.5, .3], [.18, .38], [.18, .72], [.5, .64]], fc=fg, ec="none"))
    ax.add_patch(Polygon([[.5, .3], [.82, .38], [.82, .72], [.5, .64]], fc=fg, ec="none", alpha=.8))
    for yy in (.5, .56, .62):
        ax.plot([.24, .46], [yy - .14, yy - .08], color="white", lw=1)
        ax.plot([.54, .76], [yy - .08, yy - .14], color="white", lw=1)

def _seedling(ax, fg):
    ax.add_patch(Rectangle((.485, .25), .03, .35, fc="#6B4F2A"))
    ax.add_patch(Wedge((.5, .58), .18, 20, 160, fc=fg))
    ax.add_patch(Wedge((.34, .5), .14, -10, 150, fc=fg, alpha=.85))
    ax.add_patch(Wedge((.66, .5), .14, 30, 190, fc=fg, alpha=.85))
    ax.add_patch(Polygon([[.3, .25], [.7, .25], [.62, .18], [.38, .18]], fc="#C8A165"))

_EMBLEM = {"rocket": _rocket, "scale": _scale, "shield": _shield, "uparrow": _uparrow,
           "yinyang": _yinyang, "piggy": _piggy, "dice": _dice, "book": _book,
           "seedling": _seedling}


def _draw_icon(ax, meta, bg=True):
    if bg:
        ax.add_patch(FancyBboxPatch((.04, .04), .92, .92, boxstyle="round,pad=0.02",
                                    fc=meta["color"], ec="none", alpha=.14))
    _EMBLEM[meta["emblem"]](ax, meta["color"])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off"); ax.set_aspect("equal")


def make_icons():
    for name, meta in P.PERSONA_META.items():
        fig, ax = plt.subplots(figsize=(2.2, 2.2))
        _draw_icon(ax, meta)
        key = meta["emblem"]
        fig.savefig(ICON_DIR / f"{key}.png", dpi=130, bbox_inches="tight", transparent=True)
        plt.close(fig)
    print(f"  [icons] 已绘制 {len(P.PERSONA_META)} 个人格图标 -> {ICON_DIR}")


def make_gallery():
    """3×3 图鉴:行=金融素养(高/中/低),列=风险(进取/平衡/保守)。"""
    rows = ["高", "中", "低"]
    cols = ["进取", "平衡", "保守"]
    fig, axes = plt.subplots(3, 3, figsize=(12.5, 12))
    for i, lit in enumerate(rows):
        for j, rk in enumerate(cols):
            ax = axes[i, j]
            cn, en, _ = P.PERSONA_GRID[(lit, rk)]
            meta = P.PERSONA_META[cn]
            ax.add_patch(FancyBboxPatch((.02, .02), .96, .96, boxstyle="round,pad=0.02",
                                        fc=meta["color"], ec=meta["color"], alpha=.10, lw=2))
            # 图标区(上半)
            ic = ax.inset_axes([.30, .52, .40, .42])
            _draw_icon(ic, meta, bg=False)
            ax.text(.5, .44, cn, ha="center", va="center", fontproperties=FT.FP_BOLD,
                    fontsize=16, color=meta["color"])
            ax.text(.5, .35, en, ha="center", va="center", fontproperties=FT.FP, fontsize=10,
                    color="#666")
            ax.text(.5, .19, meta["tagline"], ha="center", va="center", fontproperties=FT.FP,
                    fontsize=9.5, color="#333", wrap=True)
            ax.text(.5, .065, f"素养:{lit}  ·  风险:{rk}", ha="center", va="center",
                    fontproperties=FT.FP, fontsize=8.5, color=meta["color"])
            ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    fig.suptitle("金融人格图鉴 · 素养 × 风险 九宫格", fontproperties=FT.FP_BOLD, fontsize=18)
    fig.tight_layout(rect=[0, 0, 1, 0.98])
    p = C.FIG_DIR / "P0_persona_gallery.png"
    fig.savefig(p, dpi=C.FIGURE_DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"  [fig] {p.name}")


def run():
    make_icons()
    make_gallery()


if __name__ == "__main__":
    run()
