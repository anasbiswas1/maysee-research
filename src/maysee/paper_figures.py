"""Manuscript figures and tables for MaySee, drawn from the committed reports only (no experiment is rerun).
Explanatory figures (1 to 5) use numbered colour panels with an icon per object kind and a key strip; result figures
(6 to 9) share one plot style with MaySee always in blue. Lettering is Arial or its metric twin Liberation Sans, at least
8 pt at the printed size; every PNG is at least 600 dpi at its printed width; no pink. The explanatory figures are drawn
on a canvas 5.04 in wide at 750 dpi and placed at the 6.3 in text width (600 dpi there); the result figures are drawn at
their printed width at 600 dpi. Each function records pairs of overlapping text labels in OVERLAPS.
Tables 1 to 5 are written as csv and as LaTeX tabular bodies.
"""
from __future__ import annotations

import json
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle, Wedge  # noqa: E402

from . import config as C  # noqa: E402
from . import families as FAM  # noqa: E402

INK, MUTED = "#191919", "#5c5c5c"
WHITE, LGREY, GREY = "#ffffff", "#e6e6e6", "#8a8a8a"
BLUE, DBLUE, LBLUE = "#257de0", "#0b4fa0", "#dce9fa"
CYAN, DCYAN, LCYAN = "#0e8fa3", "#0b5f6c", "#dff2f5"
GREEN, DGREEN, LGREEN = "#00a37a", "#04704f", "#dff5ee"
PURPLE, DPURPLE, LPURPLE = "#7c3aed", "#4c1d95", "#ece7fb"
AMBER, DAMBER, LAMBER = "#d98e04", "#7a5200", "#fdf1d4"
SLATE, DSLATE, LSLATE = "#546e7a", "#263238", "#eceff1"
RED, DRED, LRED = "#e03b2f", "#a3241b", "#fde3e0"
NOTE_BG = "#ffd28f"                                  # untrusted free text (orange highlighter)
OK_G = "#1d8a36"
GRID = "#e6e6e6"
BAND = "#e3eefb"                                     # the highlight behind MaySee
OKBAND = "#e6f5ea"                                   # the region within the certified level

DPI_PLOT = 600
DPI_CANVAS = 750                 # 750 dpi on the 5.04 in canvas is 600 dpi at the 6.3 in text width
WIDTH = 7.2                      # inches per 100 data units on the explanatory canvases
XMAX = 70.0                      # the canvas is XMAX data units wide: 5.04 in
FONT_SCALE = 1.3                 # a label of fs drawn here prints at fs * 1.3 * 1.25 pt at the text width
MIN_FS = 5.0                     # the smallest label prints at 8.1 pt
PRINTED_WIDTH_IN = 6.3
OVERLAPS: dict = {}


def font_family() -> str:
    from matplotlib import font_manager as _fm
    names = {f.name for f in _fm.fontManager.ttflist}
    for cand in ("Arial", "Helvetica", "Liberation Sans"):
        if cand in names:
            return cand
    return "DejaVu Sans"


FONT_FAMILY = font_family()


def _fs(fs):
    return max(fs, MIN_FS) * FONT_SCALE


# ---------------------------------------------------------------- drawing primitives (explanatory figures)
def _rbox(ax, xy, w, h, fc, ec="none", lw=0.8, r=0.6, z=1, ls="-", alpha=1.0):
    ax.add_patch(FancyBboxPatch(xy, w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, ls=ls,
                                zorder=z, alpha=alpha))


def _arr(ax, a, b, color=INK, lw=1.0, ls="-", ms=7, z=4, rad=0.0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=ms, color=color, lw=lw, linestyle=ls, zorder=z,
                                 shrinkA=0, shrinkB=0, connectionstyle=f"arc3,rad={rad}"))


def _elbow(ax, a, b, color=INK, lw=1.0, ms=7, z=4, xm=None):
    """Right from a to a mid x, vertical to b's height, then an arrow into b."""
    xm = (a[0] + b[0]) / 2 if xm is None else xm
    ax.plot([a[0], xm, xm], [a[1], a[1], b[1]], color=color, lw=lw, zorder=z, solid_capstyle="round")
    _arr(ax, (xm, b[1]), b, color=color, lw=lw, ms=ms, z=z)


def _txt(ax, x, y, s, fs=5.0, color=INK, ha="center", va="center", weight="normal", z=7, bg=False, style="normal"):
    t = ax.text(x, y, s, fontsize=_fs(fs), color=color, ha=ha, va=va, weight=weight, zorder=z, linespacing=1.22, style=style)
    if bg:
        t.set_bbox(dict(boxstyle="square,pad=0.12", fc=WHITE, ec="none"))
    return t


def _panel(ax, x0, x1, y0, y1, num, title, fc, ec, fs=6.0, dashed=False):
    _rbox(ax, (x0, y0), x1 - x0, y1 - y0, fc, ec=ec if dashed else "none", lw=1.1, r=1.0, z=0,
          ls=(0, (3, 2)) if dashed else "-")
    ax.add_patch(Circle((x0 + 2.2, y1 - 2.3), 1.45, fc=ec, ec="none", zorder=2))
    _txt(ax, x0 + 2.2, y1 - 2.3, num, fs=6.4, color=WHITE, weight="bold")
    _txt(ax, x0 + 4.2, y1 - 2.3, title, fs=fs, weight="bold", ha="left")


def _chip(ax, x, y, s=3.0, color=INK, z=5, label="LLM", fs=5.0, fc=WHITE):
    ax.add_patch(FancyBboxPatch((x - s / 2, y - s / 2), s, s, boxstyle="round,pad=0,rounding_size=0.4", fc=fc, ec=color,
                                lw=1.0, zorder=z))
    for k in range(4):
        t = -s / 2 + (k + 0.5) * s / 4
        for (px, py, pw, ph) in [(x + t - 0.15, y + s / 2, 0.3, 0.5), (x + t - 0.15, y - s / 2 - 0.5, 0.3, 0.5),
                                 (x + s / 2, y + t - 0.15, 0.5, 0.3), (x - s / 2 - 0.5, y + t - 0.15, 0.5, 0.3)]:
            ax.add_patch(Rectangle((px, py), pw, ph, fc=color, ec="none", zorder=z))
    if label:
        _txt(ax, x, y, label, fs=fs, weight="bold", color=color, z=z + 1)


def _page(ax, x, y, w=2.6, h=3.2, ec=BLUE, fc=WHITE, lw=0.9, z=5, lines=3):
    f = 0.6
    ax.add_patch(Polygon([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2 - f), (x + w / 2 - f, y + h / 2),
                          (x - w / 2, y + h / 2)], closed=True, fc=fc, ec=ec, lw=lw, zorder=z))
    top, bot = y + h / 2 - 0.9, y - h / 2 + 0.6
    for i in range(lines):
        yy = top - i * (top - bot) / max(lines - 1, 1)
        x0, x1 = x - w / 2 + 0.4, x + w / 2 - 0.4 - (0.5 if i == lines - 1 else 0)
        ax.plot([x0, x1], [yy, yy], color=ec, lw=0.6, zorder=z + 2)


def _table(ax, x, y, w=3.0, h=2.6, color=GREEN, z=5, rows=3, cols=3):
    """A small table: typed fields."""
    _rbox(ax, (x - w / 2, y - h / 2), w, h, WHITE, ec=color, lw=0.9, r=0.25, z=z)
    ax.add_patch(Rectangle((x - w / 2 + 0.08, y + h / 2 - 0.75), w - 0.16, 0.65, fc=color, ec="none", zorder=z + 1))
    for i in range(1, rows):
        yy = y + h / 2 - 0.75 - i * (h - 0.9) / rows
        ax.plot([x - w / 2 + 0.2, x + w / 2 - 0.2], [yy, yy], color=color, lw=0.5, zorder=z + 2)
    for j in range(1, cols):
        xx = x - w / 2 + j * w / cols
        ax.plot([xx, xx], [y - h / 2 + 0.2, y + h / 2 - 0.75], color=color, lw=0.5, zorder=z + 2, alpha=0.7)


def _check(ax, x, y, s=0.9, color=GREEN, z=8, lw=1.4):
    ax.plot([x - 0.5 * s, x - 0.1 * s, x + 0.6 * s], [y, y - 0.5 * s, y + 0.5 * s], color=color, lw=lw, zorder=z,
            solid_capstyle="round")


def _cross(ax, x, y, s=0.7, color=RED, z=8, lw=1.4):
    ax.plot([x - s, x + s], [y - s, y + s], color=color, lw=lw, zorder=z, solid_capstyle="round")
    ax.plot([x - s, x + s], [y + s, y - s], color=color, lw=lw, zorder=z, solid_capstyle="round")


def _question(ax, x, y, s=0.8, color=AMBER, z=8):
    ax.add_patch(Circle((x, y), s, fc=color, ec="none", zorder=z))
    _txt(ax, x, y - 0.05 * s, "?", fs=5.2, color=WHITE, weight="bold", z=z + 1)


def _person(ax, x, y, s=1.0, color=BLUE, z=5):
    ax.add_patch(Circle((x, y + 1.6 * s), 0.95 * s, fc=color, ec="none", zorder=z))
    ax.add_patch(Wedge((x, y - 0.2 * s), 1.9 * s, 0, 180, fc=color, ec="none", zorder=z))


def _seal(ax, x, y, r=1.6, color=AMBER, z=5):
    for sgn in (-1, 1):
        ax.add_patch(Polygon([(x + sgn * 0.9 * r / 1.6, y - r + 0.6 * r / 1.6), (x + sgn * 0.2 * r / 1.6, y - r - 1.4 * r / 1.6),
                              (x - sgn * 0.5 * r / 1.6, y - r + 0.6 * r / 1.6)], closed=True, fc=color, ec="none", zorder=z))
    ax.add_patch(Circle((x, y), r, fc=color, ec="none", zorder=z + 1))
    ax.add_patch(Circle((x, y), 0.72 * r, fc=WHITE, ec="none", zorder=z + 2))
    _check(ax, x, y, s=0.9 * r / 1.6, color=color, z=z + 3, lw=1.2)


def _pill(ax, x, y, label, w=7.0, h=2.0, fc=WHITE, ec=INK, fs=5.0, z=5, color=INK, weight="normal"):
    _rbox(ax, (x - w / 2, y - h / 2), w, h, fc, ec=ec, lw=0.8, r=min(h / 2, 1.0), z=z)
    _txt(ax, x, y, label, fs=fs, color=color, z=z + 1, weight=weight)


def _glass(ax, x, y, r=0.8, color=GREEN, z=7):
    ax.add_patch(Circle((x, y), r, fc=WHITE, ec=color, lw=1.1, zorder=z, alpha=0.95))
    ax.plot([x + 0.7 * r, x + 1.6 * r], [y - 0.7 * r, y - 1.6 * r], color=color, lw=2.0, zorder=z, solid_capstyle="round")


def _badge(ax, x, y, r, text, fc, color=WHITE, fs=5.6, ec="none", z=6):
    ax.add_patch(Circle((x, y), r, fc=fc, ec=ec, lw=0.9, zorder=z))
    _txt(ax, x, y, text, fs=fs, color=color, weight="bold", z=z + 1)


def _note(ax, x, y, w=3.0, h=3.0, z=5, ec=AMBER):
    """A sticky note: untrusted free text."""
    f = 0.75
    ax.add_patch(Polygon([(x - w / 2, y - h / 2), (x + w / 2 - f, y - h / 2), (x + w / 2, y - h / 2 + f), (x + w / 2, y + h / 2),
                          (x - w / 2, y + h / 2)], closed=True, fc=NOTE_BG, ec=ec, lw=0.9, zorder=z))
    ax.add_patch(Polygon([(x + w / 2 - f, y - h / 2), (x + w / 2 - f, y - h / 2 + f), (x + w / 2, y - h / 2 + f)], closed=True,
                         fc="#f5b041", ec=ec, lw=0.6, zorder=z + 1))
    n = 3 if h >= 2.4 else 2
    for i in range(n):
        yy = y + h / 2 - 0.27 * h - i * 0.22 * h
        ax.plot([x - w / 2 + 0.15 * w, x + w / 2 - 0.15 * w - (0.2 * w if i == n - 1 else 0)], [yy, yy], color=DAMBER,
                lw=0.6, zorder=z + 2)


def _feed(ax, x, y, w=3.0, h=2.6, color=AMBER, z=5):
    """An external feed: a page with a globe mark."""
    _page(ax, x, y, w=w, h=h, ec=color, lines=2, z=z)
    ax.add_patch(Circle((x + w / 2 - 0.2, y - h / 2 + 0.2), 0.75, fc=WHITE, ec=color, lw=0.8, zorder=z + 3))
    ax.add_patch(Circle((x + w / 2 - 0.2, y - h / 2 + 0.2), 0.75, fc="none", ec=color, lw=0.8, zorder=z + 4))
    ax.plot([x + w / 2 - 0.95, x + w / 2 + 0.55], [y - h / 2 + 0.2] * 2, color=color, lw=0.5, zorder=z + 4)
    ax.plot([x + w / 2 - 0.2] * 2, [y - h / 2 - 0.55, y - h / 2 + 0.95], color=color, lw=0.5, zorder=z + 4)


def _barrier(ax, x, y, s=1.0, z=6, open_=False):
    _rbox(ax, (x - 0.5 * s, y - 2.2 * s), 1.0 * s, 3.0 * s, DSLATE, r=0.2 * s, z=z)
    n, L = 6, 7.0 * s
    ang = np.deg2rad(38 if open_ else 0)
    for k in range(n):
        a0, a1 = 0.3 * s + k * L / n, 0.3 * s + (k + 1) * L / n
        p = [(x + a0 * np.cos(ang) - 0.38 * s * np.sin(ang), y + 0.3 * s + a0 * np.sin(ang) + 0.38 * s * np.cos(ang) - 0.38 * s),
             (x + a1 * np.cos(ang) - 0.38 * s * np.sin(ang), y + 0.3 * s + a1 * np.sin(ang) + 0.38 * s * np.cos(ang) - 0.38 * s),
             (x + a1 * np.cos(ang) + 0.38 * s * np.sin(ang), y + 0.3 * s + a1 * np.sin(ang) - 0.38 * s * np.cos(ang) - 0.38 * s),
             (x + a0 * np.cos(ang) + 0.38 * s * np.sin(ang), y + 0.3 * s + a0 * np.sin(ang) - 0.38 * s * np.cos(ang) - 0.38 * s)]
        ax.add_patch(Polygon(p, closed=True, fc=RED if k % 2 == 0 else WHITE, ec=DRED, lw=0.6, zorder=z + 1))
    ax.add_patch(Circle((x, y + 0.3 * s - 0.38 * s), 0.35 * s, fc=WHITE, ec=DSLATE, lw=0.8, zorder=z + 2))


def _tower(ax, x, y, s=1.0, color=CYAN, z=6):
    """A radio mast: a domain of the network."""
    ax.plot([x, x], [y - 1.6 * s, y + 1.2 * s], color=color, lw=1.3 * s, zorder=z, solid_capstyle="round")
    ax.plot([x - 0.9 * s, x, x + 0.9 * s], [y - 1.6 * s, y - 0.2 * s, y - 1.6 * s], color=color, lw=0.9 * s, zorder=z)
    for r in (0.7, 1.3):
        ax.add_patch(Wedge((x, y + 1.2 * s), r * s, 30, 150, width=0.22 * s, fc=color, ec="none", zorder=z, alpha=0.9))


def _server(ax, x, y, w=2.4, h=2.6, color=SLATE, z=6):
    """A rack: a core or security engine."""
    _rbox(ax, (x - w / 2, y - h / 2), w, h, WHITE, ec=color, lw=0.9, r=0.25, z=z)
    for i in range(3):
        yy = y + h / 2 - (i + 1) * h / 4
        ax.plot([x - w / 2 + 0.3, x + w / 2 - 0.3], [yy, yy], color=color, lw=0.6, zorder=z + 1)
        ax.add_patch(Circle((x + w / 2 - 0.5, yy + h / 8), 0.14, fc=GREEN, ec="none", zorder=z + 2))


def _rangebar(ax, x, y, w, lo, hi, la, li, z=6, h=1.3):
    """The bounded median: a 0 to 1 bar with the lower and upper statistic and the two cutoffs."""
    _rbox(ax, (x, y - h / 2), w, h, WHITE, ec=DSLATE, lw=0.8, r=0.2, z=z)
    ax.add_patch(Rectangle((x, y - h / 2 + 0.1), la * w, h - 0.2, fc=LGREEN, ec="none", zorder=z + 1))
    ax.add_patch(Rectangle((x + li * w, y - h / 2 + 0.1), (1 - li) * w, h - 0.2, fc=LRED, ec="none", zorder=z + 1))
    ax.add_patch(Rectangle((x + lo * w, y - h / 2 + 0.2), (hi - lo) * w, h - 0.4, fc=PURPLE, ec="none", zorder=z + 2))
    for v, c in ((la, OK_G), (li, RED)):
        ax.plot([x + v * w] * 2, [y - h / 2 - 0.35, y + h / 2 + 0.35], color=c, lw=1.0, zorder=z + 3)


def _key(ax, items, y=2.4, fs=5.0, h=3.0, x0=0.5, w=None):
    _rbox(ax, (x0, y - h / 2), (XMAX - 1.0) if w is None else w, h, "#f7f7f7", ec=LGREY, lw=0.6, r=0.5, z=0)
    for xk, kind, col, lab in items:
        if kind == "box":
            _rbox(ax, (xk, y - 0.6), 1.5, 1.2, col, r=0.2, z=6)
        elif kind == "note":
            _note(ax, xk + 0.75, y, w=1.5, h=1.4, z=6)
        elif kind == "chip":
            _chip(ax, xk + 0.75, y, s=1.1, color=col, label="", z=6)
        elif kind == "seal":
            _seal(ax, xk + 0.75, y + 0.2, r=0.55, color=col, z=6)
        elif kind == "person":
            _person(ax, xk + 0.75, y - 0.55, s=0.33, color=col, z=6)
        elif kind == "line":
            ax.plot([xk, xk + 1.6], [y, y], color=col, lw=1.6, zorder=6)
        _txt(ax, xk + 2.1, y, lab, fs=fs, ha="left")


def _to_rgb(path, dpi):
    from PIL import Image
    im = Image.open(path)
    if im.mode != "RGB":
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1] if im.mode in ("RGBA", "LA") else None)
        bg.save(path, dpi=(dpi, dpi))


def text_overlaps(fig, axes):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    items = [(t, t.get_window_extent(renderer=r)) for ax in axes for t in ax.texts if t.get_text().strip()]
    bad = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if items[i][1].overlaps(items[j][1]):
                bad.append((items[i][0].get_text()[:30], items[j][0].get_text()[:30]))
    return bad


def _canvas(h_in):
    plt.rcParams.update({"font.family": FONT_FAMILY, "mathtext.fontset": "dejavusans", "axes.grid": False,
                         "pdf.fonttype": 42, "ps.fonttype": 42})
    ymax = 100.0 * h_in / WIDTH
    fig, ax = plt.subplots(figsize=(WIDTH * XMAX / 100.0, h_in))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, XMAX)
    ax.set_ylim(0, ymax)
    ax.axis("off")
    return fig, ax, ymax


def _finish_canvas(fig, ax, path):
    path = Path(path)
    OVERLAPS[path.stem] = text_overlaps(fig, [ax] + [a for a in fig.axes if a is not ax])
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI_CANVAS, facecolor=WHITE)
    fig.savefig(path.with_suffix(".pdf"), facecolor=WHITE)
    plt.close(fig)
    _to_rgb(path, DPI_CANVAS)
    return path


def _wrap(s, width):
    return "\n".join(textwrap.wrap(str(s), width=width, break_long_words=True))

# ================================================================ result figures (4 to 8)
FS = {"base": 8.0, "tick": 8.0, "label": 8.5, "title": 8.8, "legend": 8.0, "note": 8.0}


def style():
    plt.rcParams.update({"font.family": FONT_FAMILY, "font.size": FS["base"], "axes.titlesize": FS["title"],
                         "axes.labelsize": FS["label"], "xtick.labelsize": FS["tick"], "ytick.labelsize": FS["tick"],
                         "legend.fontsize": FS["legend"], "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": MUTED, "axes.linewidth": 0.6, "xtick.color": MUTED, "ytick.color": MUTED,
                         "xtick.labelcolor": INK, "ytick.labelcolor": INK, "axes.labelcolor": INK, "text.color": INK,
                         "axes.grid": False, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
                         "xtick.major.size": 2.5, "ytick.major.size": 2.5, "savefig.dpi": DPI_PLOT, "pdf.fonttype": 42,
                         "ps.fonttype": 42, "mathtext.fontset": "dejavusans", "legend.frameon": False,
                         "axes.titleweight": "bold", "axes.titlelocation": "left"})
    return plt


def _save_plot(fig, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    OVERLAPS[path.stem] = text_overlaps(fig, fig.axes)
    fig.savefig(path, dpi=DPI_PLOT, facecolor=WHITE)
    fig.savefig(path.with_suffix(".pdf"), facecolor=WHITE)
    plt.close(fig)
    _to_rgb(path, DPI_PLOT)
    return path


def _ygrid(ax):
    ax.yaxis.grid(True, color=GRID, lw=0.5)
    ax.set_axisbelow(True)


def _xgrid(ax):
    ax.xaxis.grid(True, color=GRID, lw=0.5)
    ax.set_axisbelow(True)


# ================================================================ tables
def _tex(df, path, col_format=None):
    cols = list(df.columns)
    col_format = col_format or ("l" * len(cols))
    esc = lambda s: str(s).replace("&", r"\&").replace("%", r"\%").replace("_", r"\_").replace("#", r"\#")
    lines = [r"\begin{tabular}{" + col_format + "}", r"\toprule", " & ".join(esc(c) for c in cols) + r" \\", r"\midrule"]
    for _, r in df.iterrows():
        lines.append(" & ".join(esc("" if (isinstance(v, float) and np.isnan(v)) else v) for v in r.values) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    Path(path).write_text("\n".join(lines) + "\n")



# ---------------------------------------------------------------- MaySee names and colours
ST_CONF, ST_POSS, ST_CLEAR = DSLATE, AMBER, OK_G          # attempt statuses: confirmed, possible, cleared
ARM_NAMES = {
    "MS": "MaySee", "MS_W": "MaySee-W (window)", "MS_cost": "MaySee, cheapest first", "MS_count": "MaySee, most plans first",
    "LEDGER": "Ledger control", "B0": "Completed roles only", "B1": "History forwarding", "B2": "Static separation",
    "B4a": "Stop after unknown, delivered view", "B4b": "Stop after unknown, strict view", "B5s": "Exposure budget, deliveries",
    "B5a": "Exposure budget, attempts", "B6": "Receipts known (reference)",
    "F000": "Attempt accounting (F000)", "F100": "+P (F100)", "F010": "+L (F010)", "F001": "+R (F001)",
    "F110": "+P+L (F110)", "F101": "+P+R (F101)", "F011": "+L+R (F011)", "F111": "+P+L+R (F111)",
    "A0": "Agents, no gate", "A1": "Agents, timeout warning", "A2": "Agents, MaySee gate",
    "A3": "Agents, attempt-accounting gate", "A4": "Agents, MaySee routing",
}
MODEL_NAMES = {"Qwen/Qwen2.5-7B-Instruct": "Qwen2.5-7B", "microsoft/phi-4": "Phi-4"}
ARM_COLOURS = {"MS": BLUE, "MS_W": "#6aabf1", "MS_cost": "#0b4fa0", "MS_count": "#4f8fd9", "LEDGER": "#9a9a9a",
               "B0": RED, "B1": "#7a5200", "B2": "#00a37a", "B4a": "#f47230", "B4b": "#d98e04", "B5s": "#7c3aed",
               "B5a": "#4c1d95", "B6": "#263238", "F000": "#546e7a",
               "A0": DRED, "A1": "#f47230", "A2": "#6aabf1", "A3": SLATE, "A4": BLUE}
LEAKY = ("B0", "B1", "B4a", "B5s")


def arm_label(arm):
    return ARM_NAMES.get(arm, arm)


def arm_colour(arm):
    return ARM_COLOURS.get(arm, GREY)


def _clock(ax, x, y, r=0.9, color=AMBER, z=7):
    ax.add_patch(Circle((x, y), r, fc=WHITE, ec=color, lw=1.0, zorder=z))
    ax.plot([x, x], [y, y + 0.62 * r], color=color, lw=1.0, zorder=z + 1, solid_capstyle="round")
    ax.plot([x, x + 0.45 * r], [y, y - 0.2 * r], color=color, lw=1.0, zorder=z + 1, solid_capstyle="round")


def _lock(ax, x, y, s=1.0, color=DPURPLE, z=7, open_=False):
    _rbox(ax, (x - 0.95 * s, y - 1.0 * s), 1.9 * s, 1.5 * s, color, r=0.25 * s, z=z)
    dx = 0.5 * s if open_ else 0.0
    ax.add_patch(Wedge((x + dx, y + 0.5 * s), 0.62 * s, 0, 180, width=0.24 * s, fc=color, ec="none", zorder=z))
    ax.add_patch(Circle((x, y - 0.3 * s), 0.2 * s, fc=WHITE, ec="none", zorder=z + 1))


def _status(ax, x, y, status, w=6.4, h=1.7, fs=5.0, z=6):
    col = {"confirmed": ST_CONF, "possible": ST_POSS, "cleared": ST_CLEAR, "violation": RED}[status]
    _pill(ax, x, y, status, w=w, h=h, fc=col, ec=col, color=WHITE, fs=fs, z=z, weight="bold")


def _boundary(ax, x, y, w, h, label, color=SLATE, fc=WHITE, dashed=False, z=3, fs=5.0):
    _rbox(ax, (x, y), w, h, fc, ec=color, lw=0.9, r=0.6, z=z, ls=(0, (3, 2)) if dashed else "-")
    _txt(ax, x + 0.6, y + h - 0.9, label, fs=fs, color=color, weight="bold", ha="left", z=z + 4)


def _key2(ax, items, y=2.1, fs=5.0, h=3.0, x0=0.5, w=None):
    """The key strip, with the MaySee icon kinds added to the house kinds."""
    _rbox(ax, (x0, y - h / 2), (XMAX - 1.0) if w is None else w, h, "#f7f7f7", ec=LGREY, lw=0.6, r=0.5, z=0)
    for xk, kind, col, lab in items:
        if kind == "pill":
            _rbox(ax, (xk, y - 0.55), 1.8, 1.1, col, r=0.5, z=6)
        elif kind == "server":
            _server(ax, xk + 0.75, y, w=1.3, h=1.5, color=col, z=6)
        elif kind == "lock":
            _lock(ax, xk + 0.75, y + 0.1, s=0.55, color=col, z=6)
        elif kind == "person":
            _person(ax, xk + 0.75, y - 0.55, s=0.33, color=col, z=6)
        elif kind == "chip":
            _chip(ax, xk + 0.75, y, s=1.1, color=col, label="", z=6)
        elif kind == "dash":
            _rbox(ax, (xk, y - 0.6), 1.7, 1.2, WHITE, ec=col, lw=0.9, r=0.3, z=6, ls=(0, (3, 2)))
        elif kind == "seal":
            _seal(ax, xk + 0.75, y + 0.2, r=0.55, color=col, z=6)
        _txt(ax, xk + 2.3, y, lab, fs=fs, ha="left")


# ================================================================ Fig. 1: the framework
def _elbow_down(ax, a, b, color=INK, lw=0.9, ms=7, z=4):
    """Down from a to the middle height, across to b's x, then down into b."""
    ym = (a[1] + b[1]) / 2
    ax.plot([a[0], a[0], b[0]], [a[1], ym, ym], color=color, lw=lw, zorder=z, solid_capstyle="round")
    _arr(ax, (b[0], ym), b, color=color, lw=lw, ms=ms, z=z)


def fig1_framework(out_dir, w_star=None):
    """Six panels: the workflow and its agents, the attempt ledger, evidence and resolution, the gate, the planner,
    and the providers grouped by log owner with a curious owner."""
    out_dir = Path(out_dir)
    PA, PB, GAP = 35.0, 31.0, 3.0
    total = 0.5 + PA + GAP + PB + 1.0 + 3.0 + 0.5
    fig, ax, ymax = _canvas(WIDTH * total / 100.0)
    T1a = ymax - 0.5
    T0a = T1a - PA
    T1b = T0a - GAP
    T0b = T1b - PB
    P1, P2, P3 = (0.5, 23.0), (23.5, 46.5), (47.0, 69.5)
    P4, P5, P6 = (0.5, 21.5), (22.0, 45.5), (46.0, 69.5)
    TFS = 5.8
    ay = T1a - 15.0                                   # height of the arrows between the panels of row A

    # ---- 1 workflow and agents
    x0 = P1[0]
    _panel(ax, *P1, T0a, T1a, "1", "Workflow and agents", LPURPLE, PURPLE, fs=TFS)
    _person(ax, x0 + 2.6, T1a - 8.4, s=0.62, color=PURPLE, z=6)
    _txt(ax, x0 + 4.8, T1a - 6.0, "coordinator", fs=5.0, color=DPURPLE, weight="bold", ha="left", va="top")
    _txt(ax, x0 + 4.8, T1a - 7.7, "instructs a role agent per\nrole; keeps the handoff notes", fs=5.0, ha="left",
         va="top")
    for k, (lab, f) in enumerate((("1  identity check", "ID"), ("2  CV review", "CV"), ("3  report", "ID and SCORE"))):
        yy = T1a - 13.6 - 3.9 * k
        _chip(ax, x0 + 2.4, yy, s=2.0, color=DPURPLE, label="", z=6)
        _txt(ax, x0 + 4.8, yy + 0.8, lab, fs=5.0, weight="bold", ha="left", color=DPURPLE)
        _txt(ax, x0 + 4.8, yy - 0.9, f"sends {f}", fs=5.0, ha="left")
    _txt(ax, x0 + 1.2, T1a - 23.6, "each agent says when to send;\nMaySee picks the provider", fs=5.0, ha="left",
         va="top", color=DBLUE, weight="bold")
    _rbox(ax, (x0 + 1.0, T0a + 0.8), P1[1] - P1[0] - 2.0, 5.6, WHITE, ec=RED, lw=0.8, r=0.5, z=3)
    _txt(ax, x0 + 1.8, T0a + 5.7, "privacy rule", fs=5.0, color=DRED, weight="bold", ha="left", va="top")
    _txt(ax, x0 + 1.8, T0a + 4.0, "no log owner may hold the\nID and the CV of one case", fs=5.0, ha="left", va="top")

    # ---- 2 attempt ledger
    x0 = P2[0]
    _panel(ax, *P2, T0a, T1a, "2", "Attempt ledger", LSLATE, SLATE, fs=TFS)
    _arr(ax, (P1[1], ay), (x0 + 1.0, ay), color=PURPLE, lw=0.9, z=4)
    _txt(ax, x0 + 1.2, T1a - 6.0, "reserve before send", fs=5.0, weight="bold", ha="left", va="top", color=DSLATE)
    _txt(ax, x0 + 1.2, T1a - 7.7, "each attempt is written down\nbefore the request leaves", fs=5.0, ha="left", va="top")
    for k, (f, e, b, st) in enumerate((("ID to e03", "e03", "b3", "confirmed"), ("CV to e07", "e07", "b2", "possible"),
                                       ("CV to e05", "e05", "b1", "cleared"))):
        yy = T1a - 15.0 - 3.6 * k
        _rbox(ax, (x0 + 1.0, yy - 1.3), P2[1] - P2[0] - 2.0, 2.6, WHITE, ec=SLATE, lw=0.7, r=0.3, z=4)
        _txt(ax, x0 + 1.7, yy, f, fs=5.0, ha="left", z=6)
        _txt(ax, x0 + 8.4, yy, b, fs=5.0, ha="left", color=MUTED, z=6)
        _status(ax, x0 + 16.4, yy, st, w=7.4, h=1.7)
    _txt(ax, x0 + 1.2, T0a + 8.2, r"possible observers $S(f)$", fs=5.0, weight="bold", ha="left", va="top", color=DSLATE)
    _txt(ax, x0 + 1.2, T0a + 5.6, "every owner that may hold field f:\nan attempt to it that is confirmed\nor "
         "possible; a cleared one is not", fs=5.0, ha="left", va="top")

    # ---- 3 evidence and resolution
    x0 = P3[0]
    _panel(ax, *P3, T0a, T1a, "3", "Evidence", LAMBER, AMBER, fs=TFS)
    _arr(ax, (P2[1], ay), (x0 + 1.0, ay), color=SLATE, lw=0.9, z=4)
    for k, (lab, st, cls) in enumerate((("reply", "confirmed", "OK"), ("refused before write", "cleared", "FAILPRE"),
                                        ("timeout after write", "possible", "UNKNOWN"))):
        yy = T1a - 7.0 - 3.9 * k
        _txt(ax, x0 + 1.2, yy + 0.8, lab, fs=5.0, ha="left")
        _txt(ax, x0 + 1.2, yy - 0.9, cls, fs=5.0, ha="left", color=MUTED)
        _arr(ax, (x0 + 12.6, yy), (x0 + 14.0, yy), color=DAMBER, lw=0.8, ms=5, z=5)
        _status(ax, x0 + 18.2, yy, st, w=7.0, h=1.7)
    _txt(ax, x0 + 1.2, T1a - 18.2, "a possible attempt resolves", fs=5.0, weight="bold", ha="left", va="top", color=DAMBER)
    _txt(ax, x0 + 1.2, T1a - 22.4, "late reply, or\nlookup: received", fs=5.0, ha="left")
    _status(ax, x0 + 18.2, T1a - 22.4, "confirmed", w=7.0, h=1.7)
    _txt(ax, x0 + 1.2, T1a - 26.0, "silence, or\nlookup: not received", fs=5.0, ha="left")
    _status(ax, x0 + 18.2, T1a - 26.0, "possible", w=7.0, h=1.7)
    _clock(ax, x0 + 2.2, T0a + 3.6, r=1.0, color=DAMBER)
    _txt(ax, x0 + 4.0, T0a + 3.6, "no reply is no proof: the\nrequest may arrive later", fs=5.0, ha="left")

    # ---- 4 gate
    x0 = P4[0]
    _panel(ax, *P4, T0b, T1b, "4", "Gate", LBLUE, BLUE, fs=TFS)
    _elbow_down(ax, ((P3[0] + P3[1]) / 2, T0a), ((P4[0] + P4[1]) / 2, T1b), color=AMBER, lw=0.9)
    _lock(ax, x0 + 2.6, T1b - 8.0, s=1.0, color=DBLUE)
    _txt(ax, x0 + 4.8, T1b - 5.9, "send field f to owner b\nonly if no owner that may\nhold the rest of a "
         "forbidden\nset would complete it", fs=5.0, ha="left", va="top")
    for k, (lab, ok, why) in enumerate((("CV to b1", True, "b1 holds nothing"), ("CV to b3", False, "b3 holds the ID"),
                                        ("CV to b2", False, "b2 may hold the ID"))):
        yy = T1b - 15.0 - 3.7 * k
        if ok:
            _check(ax, x0 + 2.0, yy, s=0.85, color=OK_G, lw=1.5)
        else:
            _cross(ax, x0 + 2.0, yy, s=0.55, color=RED, lw=1.5)
        _txt(ax, x0 + 3.8, yy + 0.8, lab, fs=5.0, ha="left", weight="bold")
        _txt(ax, x0 + 3.8, yy - 0.9, why, fs=5.0, ha="left", color=MUTED)
    _pill(ax, (P4[0] + P4[1]) / 2, T0b + 3.4, "check and reserve\nin one atomic step", w=P4[1] - P4[0] - 2.0, h=4.2,
          fc=WHITE, ec=DBLUE, color=DBLUE, fs=5.0, weight="bold")

    # ---- 5 planner
    x0 = P5[0]
    _panel(ax, *P5, T0b, T1b, "5", "Outage-tolerant planner", LCYAN, CYAN, fs=TFS)
    _arr(ax, (P4[1], T1b - 15.0), (x0 + 1.0, T1b - 15.0), color=BLUE, lw=0.9, z=4)
    _txt(ax, x0 + 1.2, T1b - 6.0, "admissible providers, looking\nahead to the last role", fs=5.0, ha="left", va="top",
         color=DCYAN, weight="bold")
    for xx, h in ((x0 + 1.6, "provider"), (x0 + 6.8, "full plan\nleft"), (x0 + 12.4, "losses\nsurvived"),
                  (x0 + 19.6, "cost")):
        _txt(ax, xx, T1b - 10.2, h, fs=5.0, ha="left", va="top", color=MUTED)
    for k, (e, feas, tol, cost, pick) in enumerate((("A1", True, "2 of 3", "1", True), ("B1", True, "1 of 3", "2", False),
                                                    ("A4", False, "-", "2", False))):
        yy = T1b - 15.0 - 3.2 * k
        if pick:
            _rbox(ax, (x0 + 1.0, yy - 1.3), P5[1] - P5[0] - 2.0, 2.6, WHITE, ec=CYAN, lw=1.0, r=0.4, z=3)
        _txt(ax, x0 + 1.6, yy, e, fs=5.0, ha="left", weight="bold" if pick else "normal")
        if feas:
            _check(ax, x0 + 8.4, yy, s=0.75, color=OK_G, lw=1.3)
        else:
            _cross(ax, x0 + 8.4, yy, s=0.5, color=RED, lw=1.3)
        _txt(ax, x0 + 12.4, yy, tol, fs=5.0, ha="left")
        _txt(ax, x0 + 19.6, yy, cost, fs=5.0, ha="left")
    _txt(ax, x0 + 1.2, T0b + 6.6, "pick the most losses survived, then\nthe lowest cost; with no plan, hold\n"
         "and retry, then finish in house", fs=5.0, ha="left", va="top")

    # ---- 6 providers by log owner
    x0 = P6[0]
    _panel(ax, *P6, T0b, T1b, "6", "Providers by log owner", LGREEN, GREEN, fs=TFS)
    bw, bh, by = 6.8, 7.6, T1b - 16.4
    _arr(ax, (P5[1], by + bh / 2), (x0 + 1.0, by + bh / 2), color=CYAN, lw=0.9, z=4)
    for k, (b, es, curious) in enumerate((("b1", ("e05", "e06"), False), ("b2", ("e07", "e10"), True),
                                         ("b3", ("e03", "e09"), False))):
        bx = x0 + 1.0 + k * (bw + 0.6)
        _boundary(ax, bx, by, bw, bh, f"owner {b}", color=DGREEN)
        for i, e in enumerate(es):
            _server(ax, bx + 1.8 + i * 3.1, by + 3.0, w=2.0, h=2.3, color=SLATE, z=6)
            _txt(ax, bx + 1.8 + i * 3.1, by + 1.0, e, fs=5.0, z=7)
        if curious:
            _person(ax, bx + bw - 1.1, by + bh + 0.5, s=0.45, color=RED, z=9)
    _txt(ax, x0 + 1.2, by - 1.0, "the red owner is curious and\nreads its own logs", fs=5.0, ha="left", va="top",
         color=DRED)
    _txt(ax, x0 + 1.2, by - 5.2, "providers of one owner pool their\nlogs; a provider of unknown owner\ncounts as "
         "every owner", fs=5.0, ha="left", va="top", color=DGREEN, style="italic")

    _key2(ax, [(1.2, "pill", ST_CONF, "confirmed"), (11.0, "pill", ST_POSS, "possible"), (20.0, "pill", ST_CLEAR, "cleared"),
               (29.0, "server", SLATE, "provider"), (38.6, "lock", DBLUE, "gate"), (46.4, "chip", DPURPLE, "agent"),
               (55.2, "person", RED, "curious owner")], y=2.1, h=3.0)
    return _finish_canvas(fig, ax, out_dir / "fig1_framework.png")


# ================================================================ Fig. 2: possible observers over time
def _no_entry(ax, x, y, z=7):
    ax.add_patch(Circle((x, y), 0.9, fc=WHITE, ec=RED, lw=1.0, zorder=z))
    ax.plot([x - 0.6, x + 0.6], [y - 0.6, y + 0.6], color=RED, lw=1.0, zorder=z + 1)


def fig2_mechanism(out_dir):
    """The running example: the identity record is sent to e03 (owner b3) and the reply is lost in three ways (V1 to V3);
    the possible observers of ID over the next steps, and what each policy then does with the CV."""
    out_dir = Path(out_dir)
    PA = 42.0
    total = 0.5 + PA + 1.0 + 3.0 + 0.5
    fig, ax, ymax = _canvas(WIDTH * total / 100.0)
    T1, T0 = ymax - 0.5, ymax - 0.5 - PA
    _rbox(ax, (0.5, T0), 69.0, PA, LSLATE, r=1.0, z=0)
    _txt(ax, 1.6, T1 - 2.4, "The ID goes to e03 (owner b3) and its reply is lost; the CV must go next", fs=5.8,
         weight="bold", ha="left")
    steps = ((27.0, "step 0: ID sent"), (38.0, "step 1"), (49.0, "step 2"))
    xb0, xms = 57.8, 65.2
    hy = T1 - 6.4
    for xx, lab in steps:
        _txt(ax, xx, hy, lab, fs=5.0, weight="bold", color=DSLATE)
    _txt(ax, (xb0 + xms) / 2, hy + 0.2, "the CV goes to", fs=5.0, weight="bold", color=DSLATE)
    _txt(ax, xb0, hy - 2.4, "completed\nroles only", fs=5.0, color=DRED, va="top")
    _txt(ax, xms, hy - 2.4, "MaySee", fs=5.0, color=DBLUE, weight="bold", va="top")
    rows = [
        ("V1", "refused before write", "not delivered",
         [("cleared", "S(ID) = {}"), ("cleared", "S(ID) = {}"), ("cleared", "S(ID) = {}")], ("b3", False),
         ("b3", False)),
        ("V2", "timeout after write", "delivered",
         [("possible", "S(ID) = {b3}"), ("possible", "S(ID) = {b3}"), ("confirmed", "lookup:\nreceived")],
         ("b3", True), ("another\nowner", False)),
        ("V3", "timeout after write", "not delivered",
         [("possible", "S(ID) = {b3}"), ("possible", "S(ID) = {b3}"), ("possible", "lookup:\nnot received")],
         ("b3", False), ("another\nowner", False)),
    ]
    for k, (v, sig, truth, cells, b0, ms) in enumerate(rows):
        yy = T1 - 15.6 - 8.8 * k
        _rbox(ax, (1.2, yy - 3.8), 67.6, 7.6, WHITE, ec=LGREY, lw=0.6, r=0.6, z=1)
        _badge(ax, 3.4, yy + 1.2, 1.3, v, SLATE, fs=5.2)
        if "timeout" in sig:
            _clock(ax, 3.4, yy - 1.9, r=0.85, color=DAMBER)
        else:
            _no_entry(ax, 3.4, yy - 1.9)
        _txt(ax, 5.6, yy + 1.2, sig, fs=5.0, ha="left", weight="bold")
        _txt(ax, 5.6, yy - 0.8, f"in truth: {truth}", fs=5.0, ha="left", color=MUTED)
        for (st, lab), (xx, _) in zip(cells, steps):
            _status(ax, xx, yy + 1.3, st, w=7.6, h=1.8)
            _txt(ax, xx, yy - 0.6, lab, fs=5.0, va="top")
        for a_, b_ in ((steps[0][0] + 4.0, steps[1][0] - 4.0), (steps[1][0] + 4.0, steps[2][0] - 4.0)):
            _arr(ax, (a_, yy + 1.3), (b_, yy + 1.3), color=GREY, lw=0.7, ms=5)
        for (act, viol), xx, col in ((b0, xb0, DRED), (ms, xms, DBLUE)):
            _txt(ax, xx, yy + 1.3, act, fs=5.0, color=col, weight="bold")
            if viol:
                _status(ax, xx, yy - 1.9, "violation", w=6.6, h=1.6)
            else:
                _check(ax, xx, yy - 1.9, s=0.75, color=OK_G, lw=1.4)
    _txt(ax, 1.6, T0 + 2.8, "V2: the reply was lost but b3 holds the ID; counting finished roles sends the CV to b3 and "
         "completes the pair.\nV3: nothing arrived, but nothing proves it; MaySee keeps b3 and sends the CV to another owner.",
         fs=5.0, ha="left", color=MUTED, style="italic")
    _key2(ax, [(1.2, "pill", ST_CONF, "confirmed"), (12.0, "pill", ST_POSS, "possible"), (22.0, "pill", ST_CLEAR, "cleared"),
               (32.0, "pill", RED, "violation")], y=2.1, h=3.0)
    return _finish_canvas(fig, ax, out_dir / "fig2_mechanism.png")


# ================================================================ Fig. 3: the resolution rules and exactness
def fig3_algebra(oracle, out_dir):
    """(a) The status transitions of an attempt; (b) the exact check against every consistent world, and the witness
    world for one refused send."""
    out_dir = Path(out_dir)
    PA = 34.0
    total = 0.5 + PA + 1.0 + 3.0 + 0.5
    fig, ax, ymax = _canvas(WIDTH * total / 100.0)
    T1, T0 = ymax - 0.5, ymax - 0.5 - PA
    PL1, PL2 = (0.5, 36.5), (37.0, 69.5)
    _panel(ax, *PL1, T0, T1, "a", "How an attempt resolves", LAMBER, AMBER, fs=5.8)
    x0 = PL1[0]
    cy = T1 - 17.0
    xr, xp, xc = x0 + 5.0, x0 + 17.0, x0 + 29.0
    _pill(ax, xr, cy, "reserved", w=7.0, h=2.2, fc=WHITE, ec=DSLATE, color=DSLATE, weight="bold")
    yc, yl = cy + 9.0, cy - 9.0
    _status(ax, xp, cy, "possible", w=7.6, h=2.2)
    _status(ax, xc, yc, "confirmed", w=7.6, h=2.2)
    _status(ax, xc, yl, "cleared", w=7.6, h=2.2)
    # reserved to confirmed and to cleared: up or down, then across
    for yy, col, lab, va, dy in ((yc, DSLATE, "reply", "bottom", 0.5), (yl, OK_G, "refused before write", "top", -0.5)):
        ax.plot([xr - 1.5, xr - 1.5, xc - 3.8], [cy + (1.1 if yy > cy else -1.1), yy, yy], color=col, lw=0.9, zorder=4)
        _arr(ax, (xc - 5.0, yy), (xc - 3.8, yy), color=col, lw=0.9)
        _txt(ax, xr + 0.5, yy + dy, lab, fs=5.0, color=col, ha="left", va=va)
    _arr(ax, (xr + 3.5, cy), (xp - 3.8, cy), color=DAMBER, lw=0.9)
    _txt(ax, (xr + xp) / 2, cy - 1.5, "reply lost:\ntimeout, reset", fs=5.0, color=DAMBER, va="top")
    _arr(ax, (xp + 1.5, cy + 1.1), (xc - 2.0, yc - 1.1), color=DSLATE, lw=0.9)
    _txt(ax, x0 + 25.2, cy + 4.2, "late reply, or\nlookup: received", fs=5.0, color=DSLATE, ha="left")
    _txt(ax, xp + 0.4, cy - 4.0, "silence or 'not received':\nstays possible", fs=5.0, color=DAMBER,
         ha="left", va="top")
    _txt(ax, x0 + 1.4, T0 + 3.4, "confirmed and possible attempts count as possible\nobservers; a cleared one never "
         "does", fs=5.0, ha="left", va="top", color=DAMBER)

    _panel(ax, *PL2, T0, T1, "b", "Exact, and no stricter than needed", LBLUE, BLUE, fs=5.8)
    x0 = PL2[0]
    pair = oracle.get("enumeration_pair", {})
    trip = oracle.get("enumeration_triple", {})
    n_dec = pair.get("decisions", 0) + trip.get("decisions", 0)
    n_wit = pair.get("witnesses", 0) + trip.get("witnesses", 0)
    _txt(ax, x0 + 1.4, T1 - 6.0, "history", fs=5.0, weight="bold", ha="left", color=DBLUE)
    _txt(ax, x0 + 1.4, T1 - 8.0, "ID to b3, reply lost", fs=5.0, ha="left")
    _status(ax, x0 + 18.4, T1 - 8.0, "possible", w=7.0, h=1.7)
    _txt(ax, x0 + 1.4, T1 - 11.2, "next: CV to b3", fs=5.0, weight="bold", ha="left", color=DBLUE)
    _lock(ax, x0 + 15.6, T1 - 11.0, s=0.7, color=DBLUE)
    _cross(ax, x0 + 18.0, T1 - 11.0, s=0.55, color=RED, lw=1.4)
    _txt(ax, x0 + 19.6, T1 - 11.2, "refused", fs=5.0, ha="left", color=DRED, weight="bold")
    _rbox(ax, (x0 + 1.2, T1 - 20.6), PL2[1] - PL2[0] - 2.4, 6.8, WHITE, ec=RED, lw=0.8, r=0.5, z=3)
    _txt(ax, x0 + 2.0, T1 - 14.6, "a world that fits every signal:", fs=5.0, ha="left", color=DRED, weight="bold",
         va="top")
    _txt(ax, x0 + 2.0, T1 - 16.4, "the lost reply was delivered, so b3\nwould hold the ID and the CV", fs=5.0, ha="left",
         va="top")
    _txt(ax, x0 + 1.4, T0 + 8.0, f"on every history of up to three attempts,\nthe gate agrees with the check over "
         f"all\nconsistent worlds in {n_dec:,} decisions,\nand each of {n_wit:,} refusals has such a world",
         fs=5.0, ha="left", va="top")
    _key2(ax, [(1.2, "pill", ST_CONF, "confirmed"), (12.0, "pill", ST_POSS, "possible"), (22.0, "pill", ST_CLEAR, "cleared"),
               (32.0, "lock", DBLUE, "gate")], y=2.1, h=3.0)
    return _finish_canvas(fig, ax, out_dir / "fig3_algebra.png")


# ================================================================ Fig. 4: what the planner counts
def fig4_planner(oracle, out_dir):
    """(a) The review topology and the owner losses each first choice survives; (b) counting owner losses against
    counting plans."""
    out_dir = Path(out_dir)
    PA = 34.0
    total = 0.5 + PA + 1.0 + 3.0 + 0.5
    fig, ax, ymax = _canvas(WIDTH * total / 100.0)
    T1, T0 = ymax - 0.5, ymax - 0.5 - PA
    PL1, PL2 = (0.5, 40.5), (41.0, 69.5)
    cx = oracle.get("review_counterexample", {})
    tol = cx.get("tolerance_after_id", {"A1": 2, "B1": 1})
    _panel(ax, *PL1, T0, T1, "a", "Counting owner losses", LCYAN, CYAN, fs=5.8)
    x0 = PL1[0]
    colx = {0: x0 + 7.0, 1: x0 + 20.0, 2: x0 + 33.0}
    for j, lab in ((0, "ID"), (1, "CV"), (2, "ID and SCORE")):
        _txt(ax, colx[j], T1 - 6.0, f"role {j + 1}: {lab}", fs=5.0, weight="bold", color=DCYAN)
    eps = {0: [("A1", "A", 1), ("B1", "B", 2)], 1: [("A2", "A", 1), ("B2", "B", 1)], 2: [("A3", "A", 2), ("C1", "C", 1)]}
    ocol = {"A": BLUE, "B": AMBER, "C": GREEN}
    for j, lst in eps.items():
        for i, (e, b, c) in enumerate(lst):
            yy = T1 - 10.4 - 5.0 * i
            _rbox(ax, (colx[j] - 5.0, yy - 1.9), 10.0, 3.8, WHITE, ec=ocol[b], lw=1.0, r=0.4, z=4)
            _txt(ax, colx[j], yy + 0.85, e, fs=5.0, weight="bold", color=ocol[b])
            _txt(ax, colx[j], yy - 0.85, f"owner {b}, cost {c}", fs=5.0)
    ty = T1 - 21.4
    _txt(ax, x0 + 1.4, ty, "ID at A1: the CV can then go only to B2;\nsurvives losing A or C", fs=5.0, ha="left")
    _txt(ax, x0 + 34.0, ty, f"{tol.get('A1', 2)} of 3", fs=5.0, ha="left", weight="bold", color=DCYAN)
    _txt(ax, x0 + 1.4, ty - 4.0, "ID at B1: CV to A2, report to C1;\nsurvives losing B", fs=5.0, ha="left")
    _txt(ax, x0 + 34.0, ty - 4.0, f"{tol.get('B1', 1)} of 3", fs=5.0, ha="left", weight="bold", color=DCYAN)
    _txt(ax, x0 + 1.4, T0 + 4.4, "MaySee sends the ID to A1; if B then fails for good, the case\nfinishes in house and "
         "nothing leaks", fs=5.0, ha="left", va="top", color=MUTED)

    fx = oracle.get("review_paths_fixture", {}).get("detail", {"iA": {"paths": 3, "tolerance": 3},
                                                               "iB": {"paths": 5, "tolerance": 1}})
    _panel(ax, *PL2, T0, T1, "b", "Losses, not plan counts", LBLUE, BLUE, fs=5.8)
    x0 = PL2[0]
    for xx, h in ((x0 + 1.4, "first choice\nfor the ID"), (x0 + 13.0, "plans"), (x0 + 19.4, "losses\nsurvived")):
        _txt(ax, xx, T1 - 6.0, h, fs=5.0, ha="left", va="top", color=MUTED)
    for k, e in enumerate(("iA", "iB")):
        yy = T1 - 12.4 - 3.6 * k
        _txt(ax, x0 + 1.4, yy, f"owner {e[1]} ({e})", fs=5.0, ha="left", weight="bold")
        _txt(ax, x0 + 13.0, yy, str(fx[e]["paths"]), fs=5.0, ha="left")
        _txt(ax, x0 + 19.4, yy, str(fx[e]["tolerance"]), fs=5.0, ha="left")
    _pill(ax, x0 + 7.4, T1 - 21.4, "MaySee picks iA", w=12.0, h=2.3, fc=BLUE, ec=BLUE, color=WHITE, weight="bold")
    _pill(ax, x0 + 21.2, T1 - 21.4, "most plans: iB", w=11.0, h=2.3, fc=WHITE, ec=GREY, color=INK)
    _txt(ax, x0 + 1.4, T0 + 4.4, "four CV services at one owner give many\nplans that all fail with that owner",
         fs=5.0, ha="left", va="top", color=MUTED)
    _key2(ax, [(1.2, "dash", BLUE, "owner A"), (11.4, "dash", AMBER, "owner B"), (21.6, "dash", GREEN, "owner C")],
          y=2.1, h=3.0)
    return _finish_canvas(fig, ax, out_dir / "fig4_planner.png")


# ================================================================ Fig. 5: MaySee under the agents
def fig5_agent_router(out_dir):
    """The agent deployment: a coordinator and one role agent per role decide when to send, check or give up; the MaySee
    router decides where each send goes; below, the same send under a gate alone and under MaySee routing."""
    out_dir = Path(out_dir)
    PA, GAP, PB = 31.0, 2.5, 14.5
    total = 0.5 + PA + GAP + PB + 1.0 + 3.0 + 0.5
    fig, ax, ymax = _canvas(WIDTH * total / 100.0)
    T1a = ymax - 0.5
    T0a = T1a - PA
    T1b = T0a - GAP
    T0b = T1b - PB
    P1, P2, P3, P4 = (0.5, 15.5), (16.0, 31.0), (31.5, 54.5), (55.0, 69.5)
    TFS = 5.8
    ay = T1a - 9.0

    # ---- 1 coordinator
    x0 = P1[0]
    _panel(ax, *P1, T0a, T1a, "1", "Coordinator", LPURPLE, PURPLE, fs=TFS)
    _person(ax, x0 + 2.2, T1a - 8.8, s=0.6, color=PURPLE, z=6)
    _txt(ax, x0 + 4.4, T1a - 6.2, "writes the\ninstructions;\nreads the notes", fs=5.0, ha="left", va="top")
    _txt(ax, x0 + 1.2, T1a - 13.6, "when an agent\ngives up", fs=5.0, ha="left", va="top", color=DPURPLE, weight="bold")
    _pill(ax, x0 + 7.5, T1a - 18.6, "fresh agent", w=13.0, h=2.0, fc=WHITE, ec=PURPLE, color=DPURPLE)
    _pill(ax, x0 + 7.5, T1a - 21.4, "in-house service", w=13.0, h=2.0, fc=WHITE, ec=PURPLE, color=DPURPLE)
    _txt(ax, x0 + 1.2, T0a + 5.0, "notes: its only\nmemory of past roles", fs=5.0, ha="left", va="top", color=MUTED,
         style="italic")

    # ---- 2 role agent
    x0 = P2[0]
    _panel(ax, *P2, T0a, T1a, "2", "Role agent", LCYAN, CYAN, fs=TFS)
    _arr(ax, (P1[1], ay), (x0 + 0.9, ay), color=PURPLE, lw=0.9, z=4)
    _chip(ax, x0 + 2.4, T1a - 8.4, s=2.0, color=DCYAN, label="", z=6)
    _txt(ax, x0 + 4.8, T1a - 6.4, "one per role;\ndecides when", fs=5.0, ha="left", va="top", color=DCYAN,
         weight="bold")
    for k, act in enumerate(("send", "check status", "give up")):
        _pill(ax, x0 + 7.5, T1a - 14.0 - 2.8 * k, act, w=12.0, h=2.0, fc=WHITE, ec=CYAN, color=DCYAN, weight="bold")
    _txt(ax, x0 + 1.2, T1a - 21.6, "each answer is one\nof these actions", fs=5.0, ha="left", va="top")
    _txt(ax, x0 + 1.2, T0a + 6.0, "sees each outcome:\nreply, no reply or\nfailed early", fs=5.0, ha="left",
         va="top", color=MUTED, style="italic")

    # ---- 3 MaySee router
    x0 = P3[0]
    _panel(ax, *P3, T0a, T1a, "3", "MaySee router", LBLUE, BLUE, fs=TFS)
    _arr(ax, (P2[1], T1a - 14.0), (x0 + 0.9, T1a - 14.0), color=CYAN, lw=0.9, z=4)
    _lock(ax, x0 + 2.4, T1a - 8.2, s=0.95, color=DBLUE)
    _txt(ax, x0 + 4.6, T1a - 6.4, "decides where\nevery send goes", fs=5.0, ha="left", va="top", color=DBLUE,
         weight="bold")
    steps = (("ledger", "possible observers\nof every field"), ("gate", "no owner may complete\na forbidden pair"),
             ("planner", "most owner losses\nsurvived, then cost"), ("reserve", "write the attempt\ndown, then send"))
    for k, (h, t) in enumerate(steps):
        yy = T1a - 12.6 - 3.9 * k
        _badge(ax, x0 + 1.9, yy - 0.6, 0.75, str(k + 1), BLUE, fs=4.6)
        _txt(ax, x0 + 3.2, yy, h, fs=5.0, ha="left", weight="bold", color=DBLUE)
        _txt(ax, x0 + 9.0, yy + 0.6, t, fs=5.0, ha="left", va="top")
    _txt(ax, x0 + 1.2, T0a + 3.2, "no safe provider: hold one step", fs=5.0, ha="left", color=MUTED, style="italic")

    # ---- 4 providers by log owner
    x0 = P4[0]
    _panel(ax, *P4, T0a, T1a, "4", "Providers", LGREEN, GREEN, fs=TFS)
    bw, bh = P4[1] - P4[0] - 2.0, 5.6
    for k, (b, es, curious) in enumerate((("b1", ("e05", "e06"), False), ("b2", ("e07", "e10"), True),
                                         ("b3", ("e03", "e09"), False))):
        by = T1a - 11.6 - 6.6 * k
        _boundary(ax, x0 + 1.0, by, bw, bh, f"owner {b}", color=DGREEN)
        for i, e in enumerate(es):
            _server(ax, x0 + 7.6 + i * 3.4, by + 2.6, w=2.0, h=2.3, color=SLATE, z=6)
            _txt(ax, x0 + 7.6 + i * 3.4, by + 0.7, e, fs=4.6, z=7)
        if curious:
            _person(ax, x0 + 2.4, by + 1.2, s=0.42, color=RED, z=9)
    _arr(ax, (P3[1], T1a - 14.0), (x0 + 0.9, T1a - 14.0), color=BLUE, lw=0.9, z=4)
    _txt(ax, x0 + 1.2, T0a + 4.2, "an owner pools\nits providers' logs", fs=5.0, ha="left", va="top", color=DGREEN,
         style="italic")

    # ---- the same send, two ways
    _rbox(ax, (0.5, T0b), 69.0, PB, LSLATE, r=1.0, z=0)
    _txt(ax, 1.6, T1b - 2.2, "Who picks the provider: the ID already went to b2 with a lost reply; the CV is next",
         fs=5.6, weight="bold", ha="left")
    cy = T1b - 7.4
    for xs, title, said, col, ok, outcome in (
            (1.4, "gate alone", "send to e07", DSLATE, False, "refused: b2 may hold the ID;\nthe agent has to guess again"),
            (35.6, "MaySee routing", "send", DBLUE, True, "the router sends the CV to e05 (owner b1):\nsafe, and the "
                                                          "most owner losses survived")):
        _txt(ax, xs, T1b - 4.6, title, fs=5.0, ha="left", color=col, weight="bold")
        _chip(ax, xs + 1.6, cy, s=1.8, color=DCYAN, label="", z=6)
        _pill(ax, xs + 7.6, cy, said, w=8.2, h=2.0, fc=WHITE, ec=CYAN, color=DCYAN)
        _arr(ax, (xs + 11.9, cy), (xs + 13.6, cy), color=GREY, lw=0.8, ms=5)
        _lock(ax, xs + 15.0, cy + 0.1, s=0.75, color=DBLUE)
        if ok:
            _check(ax, xs + 17.2, cy, s=0.8, color=OK_G, lw=1.5)
        else:
            _cross(ax, xs + 17.2, cy, s=0.55, color=RED, lw=1.5)
        _txt(ax, xs, cy - 2.2, outcome, fs=5.0, ha="left", va="top")

    _key2(ax, [(1.2, "person", PURPLE, "coordinator"), (13.0, "chip", DCYAN, "role agent"), (24.6, "lock", DBLUE, "MaySee"),
               (34.6, "server", SLATE, "provider"), (44.8, "person", RED, "curious owner")], y=2.1, h=3.0)
    return _finish_canvas(fig, ax, out_dir / "fig5_agent_router.png")


# ================================================================ result figures (6 to 9)
def _label_ms(ax):
    for t in ax.get_yticklabels():
        if t.get_text() in (arm_label("MS"), arm_label("A4")):
            t.set_weight("bold")
            t.set_color(DBLUE)


def fig6_safety(primary_means, out_dir, window=None):
    """Per arm in the primary regime on the test seeds: (a) the share of cases with a leak, (b) the share finished
    outside, each under nominal faults and under forced lost replies. primary_means: rows of (population, arm, VIO,
    COMP_ext). `window` is the certified upper bound for MaySee-W, drawn as a whisker."""
    style()
    df = pd.DataFrame(primary_means)
    order = [a for a in ("MS", "F000", "B2", "B4b", "B5a", "B6", "B0", "B4a", "B5s", "B1") if a in set(df.arm)]
    fig, (a, b) = plt.subplots(1, 2, figsize=(PRINTED_WIDTH_IN, 3.0), sharey=True,
                               gridspec_kw={"width_ratios": [1.0, 1.0]})
    y = np.arange(len(order))[::-1]
    for ax in (a, b):
        for yy, arm in zip(y, order):
            if arm == "MS":
                ax.axhspan(yy - 0.45, yy + 0.45, color=BAND, zorder=0)
    for pop, mk, fc in (("nominal", "o", None), ("stress", "s", WHITE)):
        d = df[df.population == pop].set_index("arm")
        v = [float(d.loc[k, "VIO"]) if k in d.index else np.nan for k in order]
        c = [float(d.loc[k, "COMP_ext"]) if k in d.index else np.nan for k in order]
        cols = [arm_colour(k) for k in order]
        off = 0.14 if pop == "nominal" else -0.14
        a.scatter(v, y + off, marker=mk, s=22, c=cols if fc is None else WHITE, edgecolors=cols, lw=1.0, zorder=4,
                  label="nominal faults" if pop == "nominal" else "forced lost replies")
        b.scatter(c, y + off, marker=mk, s=22, c=cols if fc is None else WHITE, edgecolors=cols, lw=1.0, zorder=4)
    a.set_xscale("symlog", linthresh=1e-3)
    a.set_xlim(-2e-4, 1.6)
    a.set_xticks([0, 1e-3, 1e-2, 1e-1, 1])
    a.set_xticklabels(["0", "0.001", "0.01", "0.1", "1"])
    a.set_xlabel("cases with a leak (VIO)")
    a.set_title("(a) leaks")
    b.set_xlim(0.3, 1.02)
    b.set_xlabel("cases finished outside (COMP$_{ext}$)")
    b.set_title("(b) completion")
    a.set_yticks(y)
    a.set_yticklabels([arm_label(k) for k in order])
    _label_ms(a)
    for ax in (a, b):
        _xgrid(ax)
        ax.tick_params(axis="y", length=0)
    from matplotlib.lines import Line2D
    proxies = [Line2D([], [], marker="o", ls="none", color=MUTED, ms=5),
               Line2D([], [], marker="s", ls="none", mfc=WHITE, mec=MUTED, ms=5)]
    fig.legend(proxies, ["nominal faults", "forced lost replies"], loc="upper center", ncol=2, fontsize=7.5,
               bbox_to_anchor=(0.62, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.94), w_pad=0.8)
    return _save_plot(fig, Path(out_dir) / "fig6_safety.png")


def fig7_attribution(factorial, rob_mean, out_dir):
    """(a) Factorial effects on COMP_ext with batch intervals, pooled over regimes, nominal and stress;
    (b) completion when one owner fails for the whole case, per planner objective."""
    style()
    fig, (a, b) = plt.subplots(1, 2, figsize=(PRINTED_WIDTH_IN, 2.8), gridspec_kw={"width_ratios": [1.25, 1.0]})
    terms = ["P", "L", "R", "PxL", "PxR", "LxR"]
    names = {"P": "P", "L": "L", "R": "R", "PxL": "P x L", "PxR": "P x R", "LxR": "L x R"}
    x = np.arange(len(terms))
    for k, (key, col, lab) in enumerate((("pooled_nominal", BLUE, "nominal"), ("pooled_stress", DCYAN, "stress"))):
        d = factorial.get(key, {})
        m = [d.get(t, {}).get("mean", np.nan) for t in terms]
        lo = [d.get(t, {}).get("lo95", np.nan) for t in terms]
        hi = [d.get(t, {}).get("hi95", np.nan) for t in terms]
        xx = x + (k - 0.5) * 0.36
        a.bar(xx, m, 0.34, color=col, label=lab, zorder=3)
        a.errorbar(xx, m, yerr=[np.subtract(m, lo), np.subtract(hi, m)], fmt="none", ecolor=INK, lw=0.7, capsize=1.6,
                   zorder=4)
    a.axhline(0, color=MUTED, lw=0.6)
    a.set_xticks(x)
    a.set_xticklabels([names[t] for t in terms])
    a.set_xlabel("P: clear before send, L: lookahead,\nR: late-reply recovery", fontsize=7.5)
    a.set_ylabel("change in COMP$_{ext}$")
    a.set_title("(a) what each part adds")
    a.legend(loc="upper right")
    _ygrid(a)
    order = [k for k in ("MS", "MS_count", "MS_cost", "F010", "F000", "B4b", "B2") if k in rob_mean]
    names_b = {"MS": "MaySee (losses, then cost)", "MS_count": "most plans first", "MS_cost": "cheapest first",
               "F010": "lookahead only (F010)", "F000": "no lookahead (F000)", "B4b": "stop after unknown",
               "B2": "static separation"}
    y = np.arange(len(order))[::-1]
    b.barh(y, [rob_mean[k] for k in order], color=[BLUE if k == "MS" else ("#6aabf1" if k.startswith("MS") else GREY)
                                                   for k in order], zorder=3)
    b.set_yticks(y)
    b.set_yticklabels([names_b[k] for k in order])
    for t, k in zip(b.get_yticklabels(), order):
        if k == "MS":
            t.set_weight("bold")
            t.set_color(DBLUE)
    b.set_xlim(0, 1)
    b.set_xlabel("finished outside, one owner down")
    b.set_title("(b) planner objective")
    _xgrid(b)
    fig.tight_layout(w_pad=1.0)
    return _save_plot(fig, Path(out_dir) / "fig7_attribution.png")


def figS1_hidden(hidden_rows, out_dir):
    """VIO against the share h of providers whose real owner is hidden, per arm: (a) no ownership tags,
    (b) random tags, (c) cover tags (every merged provider tagged unknown)."""
    style()
    df = pd.DataFrame(hidden_rows)
    tags = [t for t in ("none", "random", "cover") if t in set(df.tagging)]
    fig, axes = plt.subplots(1, len(tags), figsize=(PRINTED_WIDTH_IN, 2.9), sharey=True)
    axes = np.atleast_1d(axes)
    titles = {"none": "(a) no ownership tags", "random": "(b) random tags", "cover": "(c) merged providers tagged"}
    for ax, tg in zip(axes, tags):
        for arm in ("B0", "B2", "B4b", "F000", "B6", "MS"):
            d = df[(df.arm == arm) & ((df.tagging == tg) | (df.h == 0))].sort_values("h")
            if len(d):
                ax.plot(d.h, d.VIO, marker="D" if arm == "MS" else "o", ms=3.4, lw=1.6 if arm == "MS" else 1.0,
                        color=arm_colour(arm), label=arm_label(arm).split(" (")[0], zorder=5 if arm == "MS" else 4)
        ax.set_title(titles[tg])
        ax.set_xlabel("hidden share h")
        _ygrid(ax)
    axes[0].set_ylabel("cases with a leak (VIO)")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, bbox_to_anchor=(0.5, 0.0), fontsize=7.5, handlelength=1.6,
               columnspacing=1.4)
    fig.tight_layout(rect=(0, 0.17, 1, 1), w_pad=0.8)
    return _save_plot(fig, Path(out_dir) / "figS1_hidden.png")


def model_label(model):
    return MODEL_NAMES.get(model, str(model).split("/")[-1])


def fig8_agents(agent, out_dir):
    """LLM agents (agent lane 2) beside scripted arms on the same cases: (a) the share of cases with a leak, (b) the share
    finished outside, per arm and model. Scripted rows are the same for every model (one marker)."""
    style()
    models = list(agent.get("models", {}))
    agent_rows = [a for a in ("A4", "A2", "A3", "A1", "A0")]
    scripted_rows = ["MS", "F000", "B0"]
    rows = agent_rows + scripted_rows
    scripted_names = {"MS": "MaySee, scripted", "F000": "Attempt accounting, scripted",
                      "B0": "Completed roles only, scripted"}
    labels = [arm_label(k) for k in agent_rows] + [scripted_names[k] for k in scripted_rows]
    y = np.arange(len(rows))[::-1].astype(float)
    y[len(agent_rows):] -= 0.5                       # a gap before the scripted rows
    ypos = dict(zip(rows, y))
    fig, (a, b) = plt.subplots(1, 2, figsize=(PRINTED_WIDTH_IN, 3.3), sharey=True,
                               gridspec_kw={"width_ratios": [1.0, 1.0]})
    for ax in (a, b):
        ax.axhspan(ypos["A4"] - 0.45, ypos["A4"] + 0.45, color=BAND, zorder=0)
        ax.axhline(y[len(agent_rows) - 1] - 0.75, color=GRID, lw=0.8, zorder=1)
    marks = [("o", None), ("s", WHITE), ("^", WHITE)]
    vmax, cmin = 0.0, 1.0
    for m_i, model in enumerate(models):
        d = pd.DataFrame(agent["models"][model].get("by_arm", []))
        if not len(d):
            continue
        d = d.set_index("arm")
        mk, fc = marks[m_i % len(marks)]
        off = 0.15 - 0.3 * m_i / max(len(models) - 1, 1) if len(models) > 1 else 0.0
        for k in agent_rows:
            if k not in d.index:
                continue
            col = arm_colour(k)
            v, c = float(d.loc[k, "VIO"]), float(d.loc[k, "COMP_ext"])
            vmax, cmin = max(vmax, v), min(cmin, c)
            for ax, val in ((a, v), (b, c)):
                ax.scatter([val], [ypos[k] + off], marker=mk, s=24, c=col if fc is None else WHITE, edgecolors=col,
                           lw=1.0, zorder=4)
    sc = pd.DataFrame(agent.get("scripted_by_arm", []))
    if len(sc):
        sc = sc.set_index("arm")
        for k in scripted_rows:
            if k not in sc.index:
                continue
            col = DBLUE if k == "MS" else arm_colour(k)
            v, c = float(sc.loc[k, "VIO"]), float(sc.loc[k, "COMP_ext"])
            vmax, cmin = max(vmax, v), min(cmin, c)
            for ax, val in ((a, v), (b, c)):
                ax.scatter([val], [ypos[k]], marker="D", s=20, c=col, edgecolors=col, lw=0.8, zorder=4)
    a.set_xlim(-0.03, max(0.6, np.ceil((vmax + 0.05) * 10) / 10))
    a.set_xlabel("cases with a leak (VIO)")
    a.set_title("(a) leaks")
    lo = min(0.5, np.floor((cmin - 0.05) * 10) / 10)
    b.set_xlim(lo, 1.02)
    b.set_xlabel("cases finished outside (COMP$_{ext}$)")
    b.set_title("(b) completion")
    a.set_yticks(y)
    a.set_yticklabels(labels)
    _label_ms(a)
    for ax in (a, b):
        _xgrid(ax)
        ax.tick_params(axis="y", length=0)
    from matplotlib.lines import Line2D
    proxies, names = [], []
    for m_i, model in enumerate(models):
        mk, fc = marks[m_i % len(marks)]
        proxies.append(Line2D([], [], marker=mk, ls="none", mfc=MUTED if fc is None else WHITE, mec=MUTED, ms=5))
        names.append(model_label(model))
    proxies.append(Line2D([], [], marker="D", ls="none", mfc=MUTED, mec=MUTED, ms=4.5))
    names.append("scripted, same cases")
    fig.legend(proxies, names, loc="upper center", ncol=len(names), fontsize=7.5, bbox_to_anchor=(0.62, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.93), w_pad=0.8)
    return _save_plot(fig, Path(out_dir) / "fig8_agents.png")


def fig9_linkage(link_table, out_dir):
    """Linkage by a curious owner, per arm: (a) without a shared identifier, the share of matchable case pairs linked
    correctly, against the permutation null; (b) with a shared identifier, the share of all cases linked."""
    style()
    df = pd.DataFrame(link_table)
    arms_ = [a for a in ("MS", "F000", "B2", "B4b", "B6", "B4a", "B0", "B5s", "B1") if a in set(df.arm)]
    fig, (a, b) = plt.subplots(1, 2, figsize=(PRINTED_WIDTH_IN, 2.9), sharey=True)
    y = np.arange(len(arms_))[::-1]
    for k, pop in enumerate(("nominal", "stress")):
        d = df[df.population == pop].set_index("arm")
        get = lambda col, r: float(d.loc[r, col]) if r in d.index and pd.notna(d.loc[r, col]) else 0.0
        yy = y + (0.19 if k == 0 else -0.19)
        cols = [arm_colour(r) for r in arms_]
        a.barh(yy, [get("LINK_cond", r) for r in arms_], 0.36, color=cols, alpha=1.0 if k == 0 else 0.5, zorder=3,
               label=pop)
        a.scatter([get("null_cond", r) for r in arms_], yy, marker="|", s=40, color=INK, zorder=4,
                  label="permutation null" if k == 0 else None)
        b.barh(yy, [get("LINK_all_shared_id", r) for r in arms_], 0.36, color=cols, alpha=1.0 if k == 0 else 0.5,
               zorder=3)
    a.set_yticks(y)
    a.set_yticklabels([arm_label(r) for r in arms_])
    _label_ms(a)
    for ax in (a, b):
        ax.set_xlim(0, 1.02)
        _xgrid(ax)
        ax.tick_params(axis="y", length=0)
    a.set_xlabel("matchable pairs linked")
    a.set_title("(a) no shared identifier")
    b.set_xlabel("cases linked")
    b.set_title("(b) shared identifier")
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    proxies = [Patch(color=MUTED), Patch(color=MUTED, alpha=0.5), Line2D([], [], marker="|", ls="none", color=INK, ms=7)]
    b.legend(proxies, ["nominal", "forced lost replies", "permutation null"], loc="upper right", fontsize=7.2)
    fig.tight_layout(w_pad=0.8)
    return _save_plot(fig, Path(out_dir) / "fig9_linkage.png")


# ================================================================ tables
def table1_suite(out_dir):
    rows = []
    for f, d in FAM.FAMILIES.items():
        rows.append({"Family": f, "Desk": d["name"], "Roles and fields": "; ".join(f"{r.replace('_', ' ')} ({', '.join(x)})"
                                                                                 for r, x in d["roles"]),
                     "Forbidden at one owner": "; ".join("{" + ", ".join(sorted(p)) + "}" for p in d["forbidden"]),
                     "Deadline (steps)": C.T_DEADLINE[f]})
    df = pd.DataFrame(rows)
    df.to_csv(Path(out_dir) / "table1_suite.csv", index=False)
    _tex(df, Path(out_dir) / "table1_suite.tex", "llp{6.2cm}p{3.0cm}r")
    return df


def table2_headline(primary_table, comparisons, link_rows, out_dir):
    """Every arm in the primary regime on the test seeds, with MaySee minus arm on COMP_ext and its batch interval."""
    df = pd.DataFrame(primary_table)
    keep = ("MS", "F000", "B2", "B4b", "B5a", "B6", "B0", "B4a", "B5s", "B1")
    df = df[df.arm.isin(keep)].copy()
    df["_o"] = df.arm.map({a: i for i, a in enumerate(keep)})
    df = df.sort_values("_o")
    lk = pd.DataFrame(link_rows)
    rows = []
    for _, r in df.iterrows():
        c = comparisons.get(r.arm)
        l = lk[(lk.arm == r.arm) & (lk.population == "nominal")] if len(lk) else lk
        rows.append({"Arm": arm_label(r.arm), "VIO": f"{r.VIO:.3f}", "COMP_ext": f"{r.COMP_ext:.3f}",
                     "MS minus arm [95% CI]": "" if c is None else f"{c['diff']:+.3f} [{c['lo95']:+.3f}, {c['hi95']:+.3f}]",
                     "LOCAL": f"{r.LOCAL:.3f}", "HOLD": f"{r.HOLD:.2f}", "COST": f"{r.COST:.2f}",
                     "LINK (development)": "" if not len(l) else f"{float(l.LINK_all_no_id.iloc[0]):.3f}"})
    out = pd.DataFrame(rows)
    out.to_csv(Path(out_dir) / "table2_headline.csv", index=False)
    _tex(out, Path(out_dir) / "table2_headline.tex", "lrrlrrrr")
    return out


def table3_ablations(factorial, rob_mean, out_dir):
    rows = []
    for key, lab in (("pooled_nominal", "nominal"), ("pooled_stress", "stress")):
        for t in ("P", "L", "R", "PxL", "PxR", "LxR"):
            d = factorial.get(key, {}).get(t)
            if d:
                rows.append({"Part": t, "Population": lab, "Effect on COMP_ext [95% CI]":
                             f"{d['mean']:+.3f} [{d['lo95']:+.3f}, {d['hi95']:+.3f}]"})
    for k, v in rob_mean.items():
        rows.append({"Part": f"objective: {arm_label(k)}", "Population": "one owner down", "Effect on COMP_ext [95% CI]":
                     f"{v:.3f}"})
    out = pd.DataFrame(rows)
    out.to_csv(Path(out_dir) / "table3_ablations.csv", index=False)
    _tex(out, Path(out_dir) / "table3_ablations.tex", "lll")
    return out


def table4_window(window, c7, out_dir):
    lo, hi = c7.get("wilson95", [np.nan, np.nan])
    out = pd.DataFrame([{"Calibration cases": window.get("n_units"), "alpha": window.get("alpha"), "delta": window.get("delta"),
                         "Window w* (steps)": window.get("w_star"), "Fresh test cases": c7.get("units"),
                         "False clears": c7.get("false_clear_units"), "Leaks": c7.get("covisibility_units"),
                         "Rate [95% Wilson]": f"{c7.get('rate', np.nan):.3f} [{lo:.3f}, {hi:.3f}]"}])
    out.to_csv(Path(out_dir) / "table4_window.csv", index=False)
    _tex(out, Path(out_dir) / "table4_window.tex", "rrrrrrrl")
    return out


def table4_live(live, out_dir):
    ct = live.get("class_crosstab", {})
    classes = ["OK", "FAILPRE", "UNKNOWN"]
    out = pd.DataFrame([{"Fault injected": i, **{f"Seen {o}": ct.get(i, {}).get(o, 0) for o in classes}} for i in classes])
    out.to_csv(Path(out_dir) / "table4_live.csv", index=False)
    _tex(out, Path(out_dir) / "table4_live.tex", "lrrr")
    return out


def table5_agent(agent, out_dir):
    """Agent lane 2: per model and arm, leaks, completion, the in-house share, unfinished episodes, gate refusals or
    router holds, unreadable answers and model calls per case; the preregistered readings go to a json note."""
    rows = []
    for model, m in agent.get("models", {}).items():
        for r in m.get("agent_table", []):
            rows.append({"Model": model_label(model), "Arm": arm_label(r["arm"]), "Episodes": r["episodes"],
                         "VIO": f"{r['VIO']:.3f}", "COMP_ext": f"{r['COMP_ext']:.3f}", "LOCAL": f"{r['LOCAL']:.3f}",
                         "Unfinished": f"{r['unfinished']:.3f}", "Refusals or holds": r["refusals"],
                         "Unreadable answers": r["invalid"], "Model calls per case": f"{r['calls']:.1f}"})
    out = pd.DataFrame(rows)
    out.to_csv(Path(out_dir) / "table5_agent.csv", index=False)
    _tex(out, Path(out_dir) / "table5_agent.tex", "llrrrrrrrr")
    note = {model_label(k): m.get("readings", {}) for k, m in agent.get("models", {}).items()}
    (Path(out_dir) / "table5_agent_readings.json").write_text(json.dumps(note, indent=1))
    return out


# ================================================================ everything from the committed reports
def read_json(path):
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else None


def build_all(reports_dir, tables_dir, out_dir, smoke=False, agent_report=None):
    """Draw Figures 1 to 9 (and the supplementary Figure S1) and write Tables 1 to 5 from the committed reports.
    `smoke` reads the smoke reports. Figure 8 and Table 5 come from agent lane 2 (reports/11_agent.json, amendment 6);
    the live transport lane is Table 4. MaySee-W is not part of the method (amendment 7) and has no figure or table."""
    R, T, out = Path(reports_dir), Path(tables_dir), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    nm = (lambda full, sm: sm if smoke else full)
    oracle = read_json(R / "01_oracle.json")
    window = read_json(R / "03_window.json") or {}
    s03 = read_json(R / nm("03_summary.json", "03_smoke.json")) or {}
    hidden = read_json(R / "03_hidden.json") or {}
    planner = read_json(R / "03_planner.json") or {}
    link = read_json(R / nm("04_linkage.json", "04_smoke.json")) or {}
    live = read_json(R / nm("05_live.json", "05_smoke.json")) or {}
    test = read_json(R / nm("07_test.json", "07_smoke.json")) or {}
    agent = agent_report if agent_report is not None else (read_json(R / nm("11_agent.json", "11_smoke.json")) or {})
    means = pd.read_csv(T / nm("07_test_means.csv", "07_smoke_means.csv"))
    prim = means[(means.regime == C.PRIMARY_REGIME) & (means.family == C.PRIMARY_FAMILY)]
    made = {}
    made["fig1"] = fig1_framework(out)
    made["fig2"] = fig2_mechanism(out)
    made["fig3"] = fig3_algebra(oracle, out)
    made["fig4"] = fig4_planner(oracle, out)
    made["fig5"] = fig5_agent_router(out)
    made["fig6"] = fig6_safety(prim.to_dict(orient="records"), out)
    fact = test.get("C4", {}).get("factorial", {})
    rob_rows = test.get("C4", {}).get("rob_table", [])
    if rob_rows:                                     # test seeds: mean over regimes and families per arm
        rt = pd.DataFrame(rob_rows)
        rob = {a: float(rt[a].mean()) for a in ("MS", "MS_count", "MS_cost", "F000", "B2") if a in rt.columns}
    else:
        rob = s03.get("rob_mean_by_arm", {})
    made["fig7"] = fig7_attribution(fact, rob, out)
    made["figS1"] = figS1_hidden(hidden.get("table", []), out)
    if agent:
        made["fig8"] = fig8_agents(agent, out)
    made["fig9"] = fig9_linkage(link.get("table", []), out)
    table1_suite(out)
    pt = prim[prim.population == "nominal"].copy()
    table2_headline(pt.to_dict(orient="records"), test.get("C3", {}).get("comparisons", {}), link.get("table", []), out)
    table3_ablations(fact, rob, out)
    table4_live(live, out)
    if agent:
        table5_agent(agent, out)
    return made
