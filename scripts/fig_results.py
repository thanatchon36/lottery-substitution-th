"""Figures from real data: Stage 1 (pre-2022 profiles) and Stage 2 results."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from lotsub.figqa import GROUP_COLOURS, PALETTE, TEXTWIDTH_IN, save, set_style  # noqa: E402

GROUP_COLOURS = {**GROUP_COLOURS, "R": PALETTE["green"]}
FIG = ROOT / "paper/figures"
S1 = ROOT / "outputs/stage1"
R = ROOT / "outputs/results"
NAMES = {"U": "underground (U)", "R": "draw attention (R)", "F": "foreign numbers (F)",
         "G": "online gambling (G)", "P": "placebo (P)"}


def fig_stage1():
    p = pd.read_csv(S1 / "profiles_pre2022.csv")
    fig, axes = plt.subplots(1, 2, figsize=(TEXTWIDTH_IN, 2.6))
    for ax, groups, title in ((axes[0], ("U", "R"), "(a) Lottery terms"),
                              (axes[1], ("F", "G", "P"), "(b) Other terms")):
        for j, g in enumerate(groups):
            s = p[p.group == g].sort_values("k")
            off = (j - (len(groups) - 1) / 2) * 0.12
            ax.errorbar(s.k + off, s.coef, yerr=1.96 * s.se, marker="o", ms=3, lw=1.1, capsize=0,
                        color=GROUP_COLOURS[g], label=NAMES[g])
        ax.axhline(0, color=PALETTE["grey"], lw=0.6)
        ax.axvspan(-3.5, 0.5, color=PALETTE["lightgrey"], alpha=0.5, lw=0)
        ax.set_xticks([-6, -4, -2, 0, 2])
        ax.set_xlabel("Days to draw, $k$")
        ax.set_title(title)
    axes[0].set_ylabel("Log search vs. $k \\leq -8$")
    axes[0].legend(loc="upper left")
    axes[1].set_ylim(-0.24, 0.12)
    axes[1].legend(loc="lower left", fontsize=7)
    fig.tight_layout(w_pad=1.5)
    save(fig, FIG / "fig_stage1.pdf")


def fig_results():
    th = pd.read_csv(R / "design_a_theta.csv")
    sc = pd.read_csv(R / "spec_curve.csv").sort_values("est").reset_index(drop=True)
    gap = pd.read_csv(R / "design_d.csv")
    fig, axes = plt.subplots(1, 3, figsize=(TEXTWIDTH_IN, 2.7), gridspec_kw={"width_ratios": [1.05, 1.15, 0.9]})
    ax = axes[0]
    for j, g in enumerate(("U", "P")):
        s = th[th.group == g].sort_values("k")
        ax.errorbar(s.k + (j - 0.5) * 0.18, s.theta, yerr=1.96 * s.se, marker="o", ms=3, lw=1.0, capsize=0,
                    color=GROUP_COLOURS[g], label=NAMES[g])
    ax.axhline(0, color=PALETTE["grey"], lw=0.6)
    ax.axvspan(-3.5, 0.5, color=PALETTE["lightgrey"], alpha=0.5, lw=0)
    ax.set_xticks([-6, -4, -2, 0, 2])
    ax.set_xlabel("Days to draw, $k$")
    ax.set_ylabel("Change after June 2022")
    ax.set_title("(a) Profile change, $\\theta_k$")
    ax.set_ylim(-0.3, 0.45)
    ax.legend(loc="lower left", fontsize=7, ncol=1)
    ax = axes[1]
    x = np.arange(len(sc))
    col = np.where(sc.registered, PALETTE["vermillion"], np.where(sc.placebo_diff, PALETTE["sky"], PALETTE["blue"]))
    ax.vlines(x, sc.est - 1.96 * sc.se, sc.est + 1.96 * sc.se, color=PALETTE["lightgrey"], lw=1.2)
    ax.scatter(x, sc.est, s=10, c=col, zorder=3)
    ax.axhline(0, color=PALETTE["grey"], lw=0.6)
    ax.set_xlabel("Specification (sorted)")
    ax.set_ylabel("$P1$ estimate")
    ax.set_title("(b) Specification curve")
    ax.set_xticks([])
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker="o", ls="", color=PALETTE["vermillion"], ms=4, label="registered"),
         Line2D([], [], marker="o", ls="", color=PALETTE["blue"], ms=4, label="U only"),
         Line2D([], [], marker="o", ls="", color=PALETTE["sky"], ms=4, label="U minus P")]
    ax.legend(handles=h, loc="upper left", fontsize=7, handletextpad=0.2)
    ax.set_ylim(-0.33, 0.42)
    ax = axes[2]
    order = ["U", "F", "R", "G", "P"]
    gg = gap.set_index("group").loc[order]
    y = np.arange(len(order))[::-1]
    lo = np.exp(gg.coef - 1.96 * gg.se) - 1
    hi = np.exp(gg.coef + 1.96 * gg.se) - 1
    ax.hlines(y, 100 * lo, 100 * hi, color=[GROUP_COLOURS[g] for g in order], lw=1.4)
    ax.scatter(100 * gg["pct_change"], y, color=[GROUP_COLOURS[g] for g in order], s=14, zorder=3)
    ax.axvline(0, color=PALETTE["grey"], lw=0.6)
    ax.set_yticks(y)
    ax.set_yticklabels(order)
    ax.set_xlabel("Change in 2020 gap (%)")
    ax.set_title("(c) No-draw period")
    ax.set_xlim(-100, 110)
    fig.tight_layout(w_pad=1.2)
    save(fig, FIG / "fig_results.pdf")


if __name__ == "__main__":
    set_style()
    fig_stage1()
    fig_results()
    print("result figures done")
