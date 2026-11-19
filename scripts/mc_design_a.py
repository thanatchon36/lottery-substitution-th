"""Design A Monte Carlo: within-draw-cycle profile test on simulated daily Trends data.

Uses the real draw calendar, the real request-window layout, and a simulated
latent search volume. Writes outputs/mc/design_a.csv and design_a_ri.csv.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from lotsub import calendar as C  # noqa: E402
from lotsub import estimators as E  # noqa: E402
from lotsub import gtsim  # noqa: E402

P = yaml.safe_load(open(ROOT / "config/params.yaml"))
PA = P["design_a"]
KS = list(range(PA["event_window"][0], PA["event_window"][1] + 1))
PRIM = [k for k in KS if PA["primary_window"][0] <= k <= PA["primary_window"][1]]


def build_design():
    dates = C.load_draw_dates(ROOT / "data/raw/auto/draw_dates.csv")
    cyc = C.cycle_frame(dates, P["sample"]["start"], P["sample"]["end"])
    cyc = cyc[~cyc["long_gap"]].reset_index(drop=True)
    wins = C.windows(P["sample"]["start"], P["sample"]["end"], P["trends"]["window_length_days"],
                     P["trends"]["window_step_days"])
    cyc["window"] = C.assign_cycles_to_windows(cyc, wins).values
    assert (cyc["window"] >= 0).all()
    cyc["post"] = (cyc["draw_date"] >= pd.Timestamp(P["sample"]["first_digital_draw"])).astype(float)
    t0 = pd.Timestamp(P["sample"]["first_digital_draw"])
    cyc["t_years"] = (cyc["draw_date"] - t0).dt.days / 365.25
    cyc["quarter"] = cyc["draw_date"].dt.year * 10 + cyc["draw_date"].dt.quarter
    return cyc, wins


def design_matrix(cyc: pd.DataFrame, post: np.ndarray, trend: bool):
    cols, names = [], []
    for d in range(1, 7):
        cols.append((cyc["dow"].values == d).astype(float)); names.append(f"dow{d}")
    kd = {k: (cyc["k"].values == k).astype(float) for k in KS}
    for k in KS:
        cols.append(kd[k]); names.append(f"k{k}")
    if trend:
        for k in KS:
            cols.append(kd[k] * cyc["t_years"].values); names.append(f"k{k}_trend")
    for k in KS:
        cols.append(kd[k] * post); names.append(f"post_k{k}")
    X = np.column_stack(cols)
    r = np.zeros(X.shape[1])
    for k in PRIM:
        r[names.index(f"post_k{k}")] = 1.0 / len(PRIM)
    return X, r, names


def latent(cyc, rng, profile, effect, drift=0.0):
    T = len(cyc)
    prof = np.array([profile.get(int(k), 0.0) for k in cyc["k"].values])
    yrs = (cyc["date"] - cyc["date"].min()).dt.days.values / 365.25
    prof = prof * (1 + drift * yrs)
    dow = np.array(PA["dow_effect"])[cyc["dow"].values]
    rw = np.cumsum(rng.normal(0, PA["random_walk_sd"], T))
    noise = gtsim.ar1(T, PA["ar1"]["rho"], PA["ar1"]["sd"], rng)
    brk = np.zeros(T)
    for d, v in PA["measurement_breaks"].items():
        brk += v * (cyc["date"].values >= np.datetime64(d))
    eff = np.zeros(T)
    if effect > 0:
        mask = (cyc["post"].values == 1) & np.isin(cyc["k"].values, PRIM)
        eff[mask] = np.log(1 - effect)
    return np.exp(prof + dow + rw + noise + brk + eff)


def observe(cyc, lam, n_eff, rng):
    """One request per window; each day read from its cycle's assigned window."""
    y = np.empty(len(cyc))
    for w in np.unique(cyc["window"].values):
        ix = np.where(cyc["window"].values == w)[0]
        y[ix] = gtsim.gt_request(lam[ix], n_eff, rng)
    return y


def one_fit(y, X, r, g, quarter):
    res = E.poisson_fe(y, X, g)
    est, se_c = res.lincom(r)
    Vq = E.recluster(res, quarter)
    se_q = float(np.sqrt(r @ Vq @ r))
    Gq = len(np.unique(quarter))
    from scipy import stats
    p_c = 2 * stats.t.sf(abs(est / se_c), df=res.n_clusters - 1)
    p_q = 2 * stats.t.sf(abs(est / se_q), df=Gq - 1)
    return est, se_c, se_q, p_c, p_q


def main(reps=None, ri_reps=None):
    t_start = time.time()
    cyc, wins = build_design()
    reps = reps or PA["reps"]
    ri_reps = ri_reps or PA["ri_reps"]
    g = cyc["cycle"].values
    q = cyc["quarter"].values
    post = cyc["post"].values
    Xn, rn, _ = design_matrix(cyc, post, trend=False)
    Xt, rt, _ = design_matrix(cyc, post, trend=True)
    rows = []
    scenarios = []
    for n_eff in PA["n_eff_grid"]:
        for eff in PA["effect_grid"]:
            scenarios.append(("strong", n_eff, eff, 0.0))
    for eff in PA["effect_grid"]:
        scenarios.append(("weak", 100, eff, 0.0))
    for eff in (0.0, 0.15):
        scenarios.append(("strong", 100, eff, PA["drift_per_year"]))
    for si, (prof, n_eff, eff, drift) in enumerate(scenarios):
        rng = np.random.default_rng(1000 + si)
        acc = {"naive": [], "trend": []}
        for _ in range(reps):
            lam = latent(cyc, rng, PA["baseline_profile"][prof], eff, drift)
            y = observe(cyc, lam, n_eff, rng)
            acc["naive"].append(one_fit(y, Xn, rn, g, q))
            acc["trend"].append(one_fit(y, Xt, rt, g, q))
        truth = np.log(1 - eff) if eff > 0 else 0.0
        for est_name, vals in acc.items():
            a = np.array(vals)
            rows.append({"profile": prof, "n_eff": n_eff, "effect": eff, "drift": drift, "estimator": est_name,
                         "truth": truth, "mean_est": a[:, 0].mean(), "sd_est": a[:, 0].std(ddof=1),
                         "mean_se_cycle": a[:, 1].mean(), "mean_se_quarter": a[:, 2].mean(),
                         "rej_cycle": (a[:, 3] < 0.05).mean(), "rej_quarter": (a[:, 4] < 0.05).mean(),
                         "reps": reps})
        print(f"[A] {prof} n_eff={n_eff} eff={eff} drift={drift}  done  ({time.time()-t_start:.0f}s)", flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(ROOT / "outputs/mc/design_a.csv", index=False)

    # randomisation inference over placebo start dates within the pre-period
    pre = cyc[cyc["post"] == 0].reset_index(drop=True)
    fakes = pd.date_range(PA["ri_placebo_first"], PA["ri_placebo_last"], freq=f"{PA['ri_placebo_step_days']}D")
    Xp = []
    for f in fakes:
        pp = (pre["draw_date"] >= f).astype(float).values
        Xf, rf, _ = design_matrix(pre, pp, trend=False)
        Xp.append((Xf, rf))
    pre_ix = np.where(cyc["post"].values == 0)[0]
    ri_rows = []
    for drift in (0.0, PA["drift_per_year"]):
        rng = np.random.default_rng(77 + int(drift * 100))
        for _ in range(ri_reps):
            lam = latent(cyc, rng, PA["baseline_profile"]["strong"], 0.0, drift)
            y = observe(cyc, lam, 100, rng)
            est, se_c, _, p_c, _ = one_fit(y, Xn, rn, g, q)
            plc = []
            for Xf, rf in Xp:
                r_ = E.poisson_fe(y[pre_ix], Xf, pre["cycle"].values)
                plc.append(r_.lincom(rf)[0])
            ri_rows.append({"drift": drift, "est": est, "p_cluster": p_c,
                            "p_ri": E.randomization_p(est, np.array(plc)),
                            "placebo_mean": float(np.mean(plc))})
        print(f"[A-RI] drift={drift} done ({time.time()-t_start:.0f}s)", flush=True)
    pd.DataFrame(ri_rows).to_csv(ROOT / "outputs/mc/design_a_ri.csv", index=False)
    meta = {"n_days": int(len(cyc)), "n_cycles": int(cyc["cycle"].nunique()),
            "n_post_cycles": int(cyc.loc[cyc.post == 1, "cycle"].nunique()),
            "n_irregular_cycles": int(cyc.loc[cyc.irregular_draw, "cycle"].nunique()),
            "n_windows": int(cyc["window"].nunique()), "n_placebo_dates": len(fakes),
            "seconds": round(time.time() - t_start)}
    yaml.safe_dump(meta, open(ROOT / "outputs/mc/design_a_meta.yaml", "w"))
    print(meta)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=None)
    ap.add_argument("--ri-reps", type=int, default=None)
    a = ap.parse_args()
    main(a.reps, a.ri_reps)
