"""Figures built from real auxiliary data (no outcome data): the draw calendar and the event timeline."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from lotsub import calendar as C  # noqa: E402
from lotsub.figqa import PALETTE, TEXTWIDTH_IN, save, set_style  # noqa: E402

FIG = ROOT / "paper/figures"


def fig_calendar():
    d = C.load_draw_dates(ROOT / "data/raw/auto/draw_dates.csv")
    cal = C.describe_calendar(d, "2015-01-01", "2026-11-30")
    cal = cal.iloc[1:].copy() if pd.isna(cal["gap_days"].iloc[0]) else cal
    fig, axes = plt.subplots(1, 2, figsize=(TEXTWIDTH_IN, 2.75), gridspec_kw={"width_ratios": [1, 1.55]})
    ax = axes[0]
    g = cal["gap_days"].dropna().astype(int)
    normal = g[g <= 20]
    vc = normal.value_counts().sort_index()
    ax.bar(vc.index, vc.values, width=0.72, color=PALETTE["blue"], edgecolor="none")
    for x, v in vc.items():
        ax.text(x, v + 3, str(v), ha="center", va="bottom", fontsize=7)
    ax.set_xticks(range(int(vc.index.min()), int(vc.index.max()) + 1))
    ax.set_xlabel("Days since previous draw")
    ax.set_ylabel("Number of draws")
    ax.set_ylim(0, vc.max() * 1.55)
    ax.set_title("(a) Interval between draws")
    n_long = int((g > 20).sum())
    ax.text(0.03, 0.97, f"plus {n_long} interval of 61 days\n(16 Mar - 16 May 2020)", transform=ax.transAxes,
            ha="left", va="top", fontsize=7, color=PALETTE["vermillion"])
    ax = axes[1]
    years = sorted(cal["draw_date"].dt.year.unique())
    for y in years:
        sub = cal[cal["draw_date"].dt.year == y]
        doy = sub["draw_date"].dt.dayofyear
        irr = sub["irregular_day"].values
        ax.scatter(doy[~irr], np.full((~irr).sum(), y), s=7, color=PALETTE["grey"], linewidths=0, zorder=2)
        ax.scatter(doy[irr], np.full(irr.sum(), y), s=16, color=PALETTE["orange"], edgecolors=PALETTE["black"],
                   linewidths=0.4, zorder=3)
    gap0 = pd.Timestamp("2020-03-16").dayofyear
    gap1 = pd.Timestamp("2020-05-16").dayofyear
    ax.fill_between([gap0, gap1], 2019.6, 2020.4, color=PALETTE["vermillion"], alpha=0.18, linewidth=0, zorder=1)
    ax.set_yticks(years)
    ax.set_yticklabels([str(y) for y in years])
    ax.invert_yaxis()
    month_starts = [pd.Timestamp(2021, m, 1).dayofyear for m in range(1, 13)]
    ax.set_xticks(month_starts)
    ax.set_xticklabels(["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"])
    ax.set_xlim(-4, 370)
    ax.set_xlabel("Month of draw")
    ax.set_title("(b) Draw dates by year")
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    h = [Line2D([], [], marker="o", ls="", color=PALETTE["grey"], ms=3.5, label="1st or 16th"),
         Line2D([], [], marker="o", ls="", markerfacecolor=PALETTE["orange"], markeredgecolor="k", ms=4.5,
                markeredgewidth=0.4, label="other day"),
         Patch(facecolor=PALETTE["vermillion"], alpha=0.18, label="no draws")]
    ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, handletextpad=0.3,
              columnspacing=1.2)
    fig.tight_layout(w_pad=1.5)
    save(fig, FIG / "fig_calendar.pdf")
    return cal


def fig_timeline():
    ev = pd.read_csv(ROOT / "config/events.csv", parse_dates=["start", "end"])
    ox = pd.read_csv(ROOT / "data/raw/auto/oxcgrt_tha_stringency.csv", parse_dates=["date"])
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(TEXTWIDTH_IN, 3.6), sharex=True,
                                  gridspec_kw={"height_ratios": [2.1, 1]})
    lanes = {"Google Trends": 0, "Football": 1, "Draw calendar": 2, "Lottery policy": 3}
    x0, x1 = pd.Timestamp("2015-01-01"), pd.Timestamp("2026-12-31")

    def mark(lane, date, status, label, dy=0.28, ha="left", dx_days=25):
        y = lanes[lane]
        filled = status in ("data", "known")
        ax.plot([date], [y], marker="D", ms=5, ls="",
                markerfacecolor=PALETTE["blue"] if filled else "white", markeredgecolor=PALETTE["blue"],
                markeredgewidth=1.0, zorder=3)
        if label:
            ax.text(date + pd.Timedelta(days=dx_days if ha == "left" else -dx_days), y + dy, label, fontsize=7,
                    ha=ha, va="center")

    def span(lane, a, b, colour, label=None, dy=0.3, alpha=0.55):
        y = lanes[lane]
        ax.fill_between([a, b], y - 0.14, y + 0.14, color=colour, alpha=alpha, linewidth=0, zorder=2)
        if label:
            ax.text(a + (b - a) / 2, y + dy, label, fontsize=7, ha="center", va="center")

    # Google Trends data-collection changes (to verify)
    mark("Google Trends", pd.Timestamp("2016-01-01"), "verify", "Trends data change", dy=0.3)
    mark("Google Trends", pd.Timestamp("2022-01-01"), "verify", "Trends data change", dy=0.3, ha="right")
    # Football tournaments (known)
    for _, r in ev[ev["description"].str.contains("FIFA|UEFA")].iterrows():
        lab = "World Cup" if "FIFA" in r["description"] else "Euro"
        span("Football", r["start"], r["end"], PALETTE["green"], lab, dy=0.3 if lab == "Euro" else -0.3, alpha=0.9)
    # Draw calendar (data)
    span("Draw calendar", pd.Timestamp("2020-03-17"), pd.Timestamp("2020-05-15"), PALETTE["vermillion"],
         None, alpha=0.9)
    ax.text(pd.Timestamp("2020-05-15") + pd.Timedelta(days=30), lanes["Draw calendar"] + 0.3,
            "61 days without a draw", fontsize=7, ha="left", va="center")
    mark("Draw calendar", pd.Timestamp("2015-09-01"), "data", "3-digit prefix prizes added", dy=0.3)
    mark("Draw calendar", pd.Timestamp("2025-01-02"), "data", "year-end draw on 2 Jan", dy=-0.3, ha="right")
    # Lottery policy (to verify)
    mark("Lottery policy", pd.Timestamp("2022-06-02"), "verify", "digital lottery sales open", dy=0.3)
    mark("Lottery policy", pd.Timestamp("2020-10-23"), "verify", "Half-half scheme in Pao Tang", dy=-0.3, ha="right")
    ax.set_yticks(list(lanes.values()))
    ax.set_yticklabels(list(lanes.keys()))
    ax.set_ylim(-0.75, 3.75)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_title("(a) Events")
    ax2.plot(ox["date"], ox["stringency"], color=PALETTE["black"], lw=1.0)
    ax2.axvline(pd.Timestamp("2022-06-16"), color=PALETTE["vermillion"], lw=0.8, ls=(0, (3, 2)))
    ax2.set_ylim(0, 100)
    ax2.set_ylabel("Index (0-100)")
    ax2.set_title("(b) Stringency of pandemic restrictions, OxCGRT")
    ax2.set_xlim(x0, x1)
    ax2.xaxis.set_major_locator(mdates.YearLocator())
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.tight_layout(h_pad=0.6)
    save(fig, FIG / "fig_timeline.pdf")


def tab_events():
    ev = pd.read_csv(ROOT / "config/events.csv", dtype=str).fillna("")
    lines = [r"\begin{tabularx}{\textwidth}{@{}l l >{\raggedright\arraybackslash}X l l@{}}", r"\toprule",
             r"ID & Date(s) & Event & Designs & Status \\", r"\midrule"]
    for _, r in ev.iterrows():
        when = r["start"] if not r["end"] else f"{r['start']} to {r['end']}"
        when = when if when else "to be listed"
        desc = r["description"].replace("&", r"\&").replace("%", r"\%")
        lines.append(f"{r['id']} & {when} & {desc} & {r['used_in'].replace(';', ', ')} & \\emph{{{r['status']}}} \\\\")
    lines += [r"\bottomrule", r"\end{tabularx}", r"\par\smallskip",
              r"\begin{minipage}{\textwidth}\footnotesize \textit{Notes:} \emph{data}: read from the draw archive or "
              r"its documentation; \emph{known}: fixed public dates; \emph{verify}: being confirmed against an official "
              r"source before Stage 1 ends (\texttt{docs/agent\_prompts/2\_event\_calendar.md}). Source: "
              r"\texttt{config/events.csv}.\end{minipage}"]
    (ROOT / "paper/tables/tab_events.tex").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    set_style()
    fig_calendar()
    fig_timeline()
    tab_events()
    print("data figures done")
