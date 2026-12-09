"""Two square LinkedIn images (1200x1200) in the README banner style, from real outputs."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/linkedin"
BG, ORANGE, FG, MUTED, TEAL = "#04060d", "#f5a623", "#e8e6df", "#8f9bb3", "#4fc3a1"
FONT = "DejaVu Sans"
plt.rcParams["font.family"] = FONT


def card():
    return plt.figure(figsize=(12, 12), dpi=100, facecolor=BG)


def footer(fig):
    fig.text(0.06, 0.035, "github.com/thanatchon36/lottery-substitution-th", color=MUTED, fontsize=15)
    fig.text(0.94, 0.035, "DOI 10.5281/zenodo.25012057", color=MUTED, fontsize=15, ha="right")


def image1():
    d = pd.read_csv(ROOT / "outputs/results/daily_U.csv", parse_dates=["date"])
    d = d[(d.date >= "2021-07-01") & (d.date < "2023-07-01")]
    fig = card()
    fig.text(0.06, 0.90, "WORKING PAPER · THAILAND", color=ORANGE, fontsize=17, fontweight="bold")
    fig.text(0.06, 0.745, "Where does the demand go\nwhen a lottery goes digital?",
             color=FG, fontsize=44, fontweight="bold", linespacing=1.15, va="bottom")
    fig.text(0.06, 0.70, "In June 2022 Thailand put lottery tickets at face value into a\n"
             "state app. Did players leave the underground lottery, or\nmove to online gambling?",
             color=MUTED, fontsize=20, linespacing=1.45, va="top")
    ax = fig.add_axes([0.06, 0.20, 0.88, 0.36], facecolor=BG)
    for lw, a in ((8, 0.06), (4.5, 0.12), (2.2, 0.25)):
        ax.plot(d.date, d.y, color=ORANGE, lw=lw, alpha=a)
    ax.fill_between(d.date, 0, d.y, color=ORANGE, alpha=0.16, lw=0)
    ax.plot(d.date, d.y, color="#ffd27a", lw=0.9)
    cut = pd.Timestamp("2022-06-01")
    ax.axvline(cut, color=FG, lw=1, ls=(0, (3, 3)))
    ax.text(cut, 1.02, " Pao Tang app launch", transform=ax.get_xaxis_transform(), color=FG, fontsize=16)
    ax.set_axis_off()
    fig.text(0.06, 0.155, "Daily Google searches for underground-lottery terms, Jul 2021 – Jun 2023:\n"
             "every spike is the run-up to a fortnightly official draw.", color=MUTED, fontsize=15, linespacing=1.4)
    fig.text(0.06, 0.085, "4 designs · pre-registered · simulation-tested · 11 years of daily data",
             color=ORANGE, fontsize=18, fontweight="bold")
    footer(fig)
    fig.savefig(OUT / "linkedin_1_question.png", facecolor=BG)


def image2():
    g = pd.read_csv(ROOT / "outputs/results/design_d.csv").set_index("group")
    order = [("G", "Online gambling"), ("P", "Placebo terms"), ("F", "Foreign numbers games"),
             ("U", "Underground lottery"), ("R", "Draw results")]
    fig = card()
    fig.text(0.06, 0.90, "A NATURAL EXPERIMENT FROM 2020", color=ORANGE, fontsize=17, fontweight="bold")
    fig.text(0.06, 0.76, "61 days with no\nofficial lottery draw", color=FG, fontsize=46, fontweight="bold",
             linespacing=1.1, va="bottom")
    fig.text(0.06, 0.725, "COVID-19 suspended Thailand's draws in spring 2020. Treating it as a\n"
             "stock-out shows where search went when the legal product vanished.",
             color=MUTED, fontsize=19, linespacing=1.45, va="top")
    ax = fig.add_axes([0.36, 0.245, 0.56, 0.38], facecolor=BG)
    y = np.arange(len(order))[::-1]
    for yi, (k, _) in zip(y, order):
        r = g.loc[k]
        lo, hi = 100 * (np.exp(r.coef - 1.96 * r.se) - 1), 100 * (np.exp(r.coef + 1.96 * r.se) - 1)
        c = TEAL if r["pct_change"] > 0 else (MUTED if k == "P" else ORANGE)
        ax.hlines(yi, lo, hi, color=c, lw=5, alpha=0.45)
        ax.scatter(100 * r["pct_change"], yi, s=260, color=c, zorder=3, edgecolor=BG, lw=2)
        ax.text(100 * r["pct_change"], yi + 0.3, f"{100 * r["pct_change"]:+.0f}%", color=c, fontsize=22,
                fontweight="bold", ha="center")
    ax.axvline(0, color=MUTED, lw=1)
    ax.set_yticks(y)
    ax.set_yticklabels([n for _, n in order], color=FG, fontsize=19)
    ax.set_xlim(-100, 75)
    ax.set_ylim(-0.6, len(order) - 0.3)
    ax.tick_params(axis="x", colors=MUTED, labelsize=14, length=0)
    ax.tick_params(axis="y", length=0, pad=14)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xlabel("Change in search during the no-draw period (%, 95% CI)", color=MUTED, fontsize=15, labelpad=12)
    fig.text(0.06, 0.085, "Online-gambling search rose 35% while lottery search fell.\n"
             "Exploratory estimate, Google Trends, Dec 2019 – Aug 2020.", color=FG, fontsize=17, linespacing=1.45)
    footer(fig)
    fig.savefig(OUT / "linkedin_2_nodraw.png", facecolor=BG)


if __name__ == "__main__":
    image1()
    image2()
    print("saved to", OUT)
