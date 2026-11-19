"""Figure style and automated quality checks.

Every figure in the paper is passed through :func:`check_figure` before it is
saved. The check fails the build if any two text elements overlap, if any text
falls outside the figure, or if a plotted line runs through an annotation.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.text import Text

# Okabe-Ito palette: distinguishable under the common forms of colour blindness.
PALETTE = {
    "black": "#000000",
    "orange": "#E69F00",
    "sky": "#56B4E9",
    "green": "#009E73",
    "yellow": "#F0E442",
    "blue": "#0072B2",
    "vermillion": "#D55E00",
    "purple": "#CC79A7",
    "grey": "#7F7F7F",
    "lightgrey": "#D9D9D9",
}
GROUP_COLOURS = {"L": PALETTE["blue"], "U": PALETTE["vermillion"], "F": PALETTE["orange"],
                 "G": PALETTE["purple"], "P": PALETTE["grey"], "C": PALETTE["green"]}

TEXTWIDTH_IN = 6.5  # arXiv style text width


def set_style() -> None:
    mpl.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Latin Modern Roman", "CMU Serif", "DejaVu Serif"],
        "mathtext.fontset": "cm",
        "font.size": 9,
        "axes.titlesize": 9.5,
        "axes.labelsize": 9,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "legend.fontsize": 8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.7,
        "xtick.major.width": 0.7,
        "ytick.major.width": 0.7,
        "lines.linewidth": 1.4,
        "legend.frameon": False,
        "figure.dpi": 150,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.03,
        "pdf.fonttype": 42,
        "axes.titlelocation": "left",
        "axes.titleweight": "normal",
    })


class FigureQAError(RuntimeError):
    pass


@dataclass
class _Item:
    label: str
    bbox: mpl.transforms.Bbox
    kind: str  # 'text', 'legend', 'annotation'


def _visible_text(t: Text) -> bool:
    return t.get_visible() and t.get_text().strip() != "" and t.get_alpha() != 0


def _tick_labels(ax, which):
    axis = ax.xaxis if which == "x" else ax.yaxis
    lo, hi = sorted(ax.get_xlim() if which == "x" else ax.get_ylim())
    out = []
    for tick in axis.get_major_ticks():
        loc = tick.get_loc()
        if loc is None or not (lo - 1e-9 * abs(hi - lo) <= loc <= hi + 1e-9 * abs(hi - lo)):
            continue
        for lab in (tick.label1, tick.label2):
            if _visible_text(lab):
                out.append(lab)
    return out


def _collect(fig, renderer):
    items: list[_Item] = []
    for t in fig.texts:
        if _visible_text(t):
            items.append(_Item(f"fig:{t.get_text()[:30]}", t.get_window_extent(renderer), "text"))
    sup = getattr(fig, "_suptitle", None)
    if sup is not None and _visible_text(sup):
        items.append(_Item(f"suptitle:{sup.get_text()[:30]}", sup.get_window_extent(renderer), "text"))
    for i, ax in enumerate(fig.axes):
        if not ax.get_visible():
            continue
        for name, t in (("title", ax.title), ("ltitle", ax._left_title), ("rtitle", ax._right_title),
                        ("xlabel", ax.xaxis.label), ("ylabel", ax.yaxis.label)):
            if _visible_text(t):
                items.append(_Item(f"ax{i}:{name}:{t.get_text()[:25]}", t.get_window_extent(renderer), "text"))
        for w in ("x", "y"):
            for t in _tick_labels(ax, w):
                items.append(_Item(f"ax{i}:{w}tick:{t.get_text()[:12]}", t.get_window_extent(renderer), "text"))
        for t in ax.texts:
            if _visible_text(t):
                items.append(_Item(f"ax{i}:annot:{t.get_text()[:25]}", t.get_window_extent(renderer), "annotation"))
        leg = ax.get_legend()
        if leg is not None and leg.get_visible():
            items.append(_Item(f"ax{i}:legend", leg.get_window_extent(renderer), "legend"))
    for leg in fig.legends:
        if leg.get_visible():
            items.append(_Item("fig:legend", leg.get_window_extent(renderer), "legend"))
    return items


def _shrink(b: mpl.transforms.Bbox, px: float) -> mpl.transforms.Bbox:
    return mpl.transforms.Bbox.from_extents(b.x0 + px, b.y0 + px, b.x1 - px, b.y1 - px)


def _line_hits_bbox(ax, bbox, renderer, samples_per_seg=20) -> bool:
    for line in ax.get_lines():
        if not line.get_visible() or line.get_linestyle() in ("None", "none", " ", ""):
            continue
        xy = line.get_xydata()
        if len(xy) < 2:
            continue
        pts = ax.transData.transform(np.asarray(xy, float))
        pts = pts[np.all(np.isfinite(pts), axis=1)]
        if len(pts) < 2:
            continue
        a, b = pts[:-1], pts[1:]
        t = np.linspace(0, 1, samples_per_seg)[None, :, None]
        dense = (a[:, None, :] * (1 - t) + b[:, None, :] * t).reshape(-1, 2)
        inside = ((dense[:, 0] > bbox.x0) & (dense[:, 0] < bbox.x1)
                  & (dense[:, 1] > bbox.y0) & (dense[:, 1] < bbox.y1))
        if inside.any():
            return True
    return False


def check_figure(fig, tol_px: float = 1.0, check_lines: bool = True) -> None:
    """Raise :class:`FigureQAError` if text overlaps, leaves the figure, or is crossed by a line."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    items = _collect(fig, renderer)
    problems = []
    for a, b in itertools.combinations(items, 2):
        if _shrink(a.bbox, tol_px).overlaps(_shrink(b.bbox, tol_px)):
            problems.append(f"overlap: [{a.label}] x [{b.label}]")
    figbox = fig.bbox
    for it in items:
        bb = it.bbox
        if bb.x0 < figbox.x0 - 2 or bb.x1 > figbox.x1 + 2 or bb.y0 < figbox.y0 - 2 or bb.y1 > figbox.y1 + 2:
            # bbox_inches='tight' expands the canvas, so only flag gross excursions
            if bb.x1 - figbox.x1 > 40 or figbox.x0 - bb.x0 > 40 or bb.y1 - figbox.y1 > 40 or figbox.y0 - bb.y0 > 40:
                problems.append(f"outside figure: [{it.label}]")
    if check_lines:
        for ax in fig.axes:
            leg = ax.get_legend()
            if leg is not None and leg.get_visible():
                bb = _shrink(leg.get_window_extent(renderer), tol_px)
                if _line_hits_bbox(ax, bb, renderer):
                    problems.append(f"line through legend: [ax{fig.axes.index(ax)}]")
            for t in ax.texts:
                if _visible_text(t) and getattr(t, "_qa_allow_lines", False) is False:
                    bb = _shrink(t.get_window_extent(renderer), tol_px)
                    if _line_hits_bbox(ax, bb, renderer):
                        problems.append(f"line through annotation: [{t.get_text()[:30]}]")
    if problems:
        raise FigureQAError("; ".join(problems))


def save(fig, path, check: bool = True, **kw) -> None:
    if check:
        check_figure(fig)
    fig.savefig(path, **kw)
    plt.close(fig)
