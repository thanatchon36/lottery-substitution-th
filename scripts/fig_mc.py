"""Figures from the Monte Carlo results (simulated data only)."""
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
sys.path.insert(0, str(ROOT / "scripts"))
from lotsub import estimators as E  # noqa: E402
from lotsub.figqa import PALETTE, TEXTWIDTH_IN, save, set_style  # noqa: E402

MC = ROOT / "outputs/mc"
FIG = ROOT / "paper/figures"
NEFF_COL = {5: PALETTE["vermillion"], 25: PALETTE["orange"], 100: PALETTE["blue"], 400: PALETTE["green"]}


def fig_measurement():
    m = pd.read_csv(MC / "measurement.csv")
    fig, axes = plt.subplots(1, 2, figsize=(TEXTWIDTH_IN, 2.5))
    for n, col in ((25, PALETTE["orange"]), (400, PALETTE["blue"])):
        s = m[m.n_eff == n].sort_values("ratio")
        axes[0].plot(s["ratio"], s["rmse"], marker="o", ms=3.5, color=col, label=f"{n} searches/day")
        axes[1].plot(s["ratio"], s["distinct_values"], marker="o", ms=3.5, color=col)
    for ax in axes:
        ax.set_xscale("log")
        ax.invert_xaxis()
        ax.set_xlabel("Volume relative to largest term")
        ax.set_xticks([1, 0.1, 0.01])
        ax.set_xticklabels(["1", "1/10", "1/100"])
    axes[0].set_yscale("log")
    axes[0].set_ylabel("RMSE (log points)")
    axes[0].set_title("(a) Error in the estimated spike")
    axes[0].legend(loc="upper left")
    axes[1].set_ylabel("Distinct values per series")
    axes[1].set_ylim(0, 100)
    axes[1].set_title("(b) Resolution of the series")
    fig.tight_layout(w_pad=2.0)
    save(fig, FIG / "fig_measurement.pdf")


def _profile_illustration(ax):
    import mc_design_a as A
    cyc, _ = A.build_design()
    rng = np.random.default_rng(11)
    lam = A.latent(cyc, rng, A.PA["baseline_profile"]["strong"], 0.15)
    y = A.observe(cyc, lam, 100, rng)
    X, r, names = A.design_matrix(cyc, cyc["post"].values, trend=True)
    res = E.poisson_fe(y, X, cyc["cycle"].values)
    ks = A.KS
    b = np.array([res.coef[names.index(f"k{k}")] for k in ks])
    th = np.array([res.coef[names.index(f"post_k{k}")] for k in ks])
    true_pre = np.array([A.PA["baseline_profile"]["strong"][k] for k in ks])
    true_post = true_pre + np.array([np.log(0.85) if k in A.PRIM else 0.0 for k in ks])
    ax.axvspan(-3.5, 0.5, color=PALETTE["lightgrey"], alpha=0.6, lw=0)
    ax.plot(ks, true_pre, color=PALETTE["grey"], lw=0.9, ls=(0, (2, 2)))
    ax.plot(ks, true_post, color=PALETTE["grey"], lw=0.9, ls=(0, (2, 2)))
    ax.plot(ks, b, marker="o", ms=3.2, color=PALETTE["black"], label="before (estimate)")
    ax.plot(ks, b + th, marker="s", ms=3.2, color=PALETTE["vermillion"], label="after (estimate)")
    ax.set_xticks([-6, -4, -2, 0, 2])
    ax.set_xlabel("Days to draw, $k$")
    ax.set_ylabel("Log search vs. $k \\leq -8$")
    ax.set_title("(a) Profile, one draw")
    ax.set_ylim(-0.1, 1.55)
    ax.legend(loc="upper left", handlelength=1.4)


def fig_design_a():
    a = pd.read_csv(MC / "design_a.csv")
    ri = pd.read_csv(MC / "design_a_ri.csv")
    fig, axes = plt.subplots(1, 3, figsize=(TEXTWIDTH_IN, 2.45), gridspec_kw={"width_ratios": [1.1, 1, 1]})
    _profile_illustration(axes[0])
    ax = axes[1]
    s = a[(a.profile == "strong") & (a.drift == 0) & (a.estimator == "trend")]
    for n in sorted(s.n_eff.unique()):
        t = s[s.n_eff == n].sort_values("effect")
        ax.plot(100 * t["effect"], t["rej_quarter"], marker="o", ms=3, color=NEFF_COL[int(n)], label=f"{int(n)}/day")
    ax.axhline(0.05, color=PALETTE["grey"], lw=0.7, ls=":")
    ax.axhline(0.8, color=PALETTE["grey"], lw=0.7, ls=":")
    ax.set_xlabel("Fall in search (%)")
    ax.set_xticks([0, 10, 20, 30])
    ax.set_ylabel("Rejection rate")
    ax.set_ylim(-0.02, 1.42)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_title("(b) Power")
    ax.legend(loc="upper left", ncol=2, fontsize=7, handlelength=1.0, columnspacing=0.6, borderaxespad=0.2)
    ax = axes[2]
    def rej(est, drift):
        r = a[(a.profile == "strong") & (a.n_eff == 100) & (a.effect == 0) & (a.drift == drift) & (a.estimator == est)]
        return float(r["rej_quarter"].iloc[0])
    vals = {
        "Stable": [rej("naive", 0.0), rej("trend", 0.0), float((ri[ri.drift == 0].p_ri < 0.05).mean())],
        "Drifting": [rej("naive", 0.04), rej("trend", 0.04), float((ri[ri.drift > 0].p_ri < 0.05).mean())],
    }
    labels = ["no trend terms", "trend terms", "randomisation"]
    cols = [PALETTE["vermillion"], PALETTE["blue"], PALETTE["green"]]
    x = np.arange(2)
    w = 0.26
    for j in range(3):
        ax.bar(x + (j - 1) * w, [vals[k][j] for k in vals], width=w, color=cols[j], label=labels[j])
    ax.axhline(0.05, color=PALETTE["black"], lw=0.7, ls=":")
    ax.set_xticks(x)
    ax.set_xticklabels(list(vals.keys()))
    ax.set_ylabel("Rejection rate")
    ax.set_ylim(0, 1.55)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_title("(c) Size (no effect)")
    ax.legend(loc="upper left", handlelength=1.0)
    fig.tight_layout(w_pad=1.6)
    save(fig, FIG / "fig_design_a.pdf")


def fig_design_c():
    es = pd.read_csv(MC / "design_c_eventstudy.csv")
    c = pd.read_csv(MC / "design_c.csv")
    fig, axes = plt.subplots(1, 3, figsize=(TEXTWIDTH_IN, 2.8))
    for ax, (scen, eff, title) in zip(axes[:2], (("S1", 0.10, "(a) S1, effect 10%"),
                                                 ("S2", 0.0, "(b) S2, no effect"))):
        s = es[(es.scenario == scen) & (np.isclose(es.effect, eff))].sort_values("bin")
        b = s["bin"].values
        for col, name, c_ in (("dd", "own-product", PALETTE["vermillion"]), ("ddd", "within-province ratio", PALETTE["blue"])):
            m, sd = s[f"{col}_mean"].values, s[f"{col}_sd"].values
            ax.fill_between(b, m - 1.96 * sd, m + 1.96 * sd, color=c_, alpha=0.15, lw=0)
            ax.plot(b, m, marker="o", ms=2.4, color=c_, label=name)
        truth = np.where(b >= 0, np.log(1 - eff) if eff else 0.0, 0.0)
        ax.plot(b, truth, color=PALETTE["black"], lw=0.9, ls=(0, (3, 2)), label="true effect")
        ax.axvline(-0.5, color=PALETTE["grey"], lw=0.6)
        ax.set_xlabel("Half-years from Jun 2022")
        ax.set_title(title, fontsize=8.5)
        ax.set_ylim(-0.38, 0.30)
    axes[0].set_ylabel("Coefficient on readiness")
    h, l = axes[1].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, bbox_to_anchor=(0.36, 0.0), handlelength=1.5)
    ax = axes[2]
    for target, col, lab in (("P2", PALETTE["blue"], "$P2$"), ("P3", PALETTE["purple"], "$P3$")):
        s = c[(c.target == target) & (c.estimator == "ddd") & (c.scenario == "S1")].sort_values("effect")
        ax.plot(100 * s["effect"], s["rej"], marker="o", ms=3, color=col, label=lab)
    ax.axhline(0.05, color=PALETTE["grey"], lw=0.7, ls=":")
    ax.axhline(0.8, color=PALETTE["grey"], lw=0.7, ls=":")
    ax.set_ylim(-0.02, 1.08)
    ax.set_xlabel("Effect per SD (%)")
    ax.set_ylabel("Rejection rate")
    ax.set_title("(c) Power", fontsize=8.5)
    ax.legend(loc="lower right", bbox_to_anchor=(1.0, 0.1))
    fig.tight_layout(w_pad=1.4, rect=(0, 0.09, 1, 1))
    save(fig, FIG / "fig_design_c.pdf")


def fig_design_b():
    b = pd.read_csv(MC / "design_b.csv")
    b = b[b.tau < 0]
    order = ["SDID: foreign donors", "SDID: Thai donors", "SDID: all donors",
             "SDID: Thai donors, post-break pre-period"]
    short = {"SDID: foreign donors": "foreign donors", "SDID: Thai donors": "Thai donors",
             "SDID: all donors": "all donors", "SDID: Thai donors, post-break pre-period": "Thai donors,\npost-break only"}
    scen = {"B0": ("no break", PALETTE["grey"], "o"), "B1": ("common break", PALETTE["orange"], "s"),
            "B2": ("heterogeneous break", PALETTE["vermillion"], "D")}
    fig, axes = plt.subplots(1, 2, figsize=(TEXTWIDTH_IN, 2.7), sharey=True)
    y = np.arange(len(order))[::-1]
    for j, (sc, (lab, col, mk)) in enumerate(scen.items()):
        s = b[b.scenario == sc].set_index("estimator").loc[order]
        off = (j - 1) * 0.22
        axes[0].plot(s["bias"], y + off, marker=mk, ls="", ms=4, color=col, label=lab)
        axes[1].plot(s["rmse"], y + off, marker=mk, ls="", ms=4, color=col)
    axes[0].axvline(0, color=PALETTE["black"], lw=0.7)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([short[o] for o in order])
    axes[0].set_xlabel("Bias (log points)")
    axes[0].set_title("(a) Bias, true effect $-0.10$")
    axes[1].set_xlabel("RMSE (log points)")
    axes[1].set_title("(b) RMSE")
    axes[1].set_xlim(left=0)
    for ax in axes:
        ax.set_ylim(-0.6, len(order) - 0.4)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, bbox_to_anchor=(0.55, 0.0))
    fig.tight_layout(w_pad=1.2, rect=(0, 0.1, 1, 1))
    save(fig, FIG / "fig_design_b.pdf")


if __name__ == "__main__":
    set_style()
    which = sys.argv[1:] or ["measurement", "a", "b", "c"]
    if "measurement" in which:
        fig_measurement()
    if "a" in which:
        fig_design_a()
    if "b" in which:
        fig_design_b()
    if "c" in which:
        fig_design_c()
    print("mc figures done:", which)
