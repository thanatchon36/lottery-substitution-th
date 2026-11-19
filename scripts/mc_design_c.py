"""Design C Monte Carlo: province-level exposure design on simulated monthly Trends data.

Each province is one Trends request holding three series - illegal lottery
(U+F), non-lottery online gambling (G) and a digital-diffusion control (C) - so
the three share one normalisation constant. Writes outputs/mc/design_c.csv.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from lotsub import estimators as E  # noqa: E402
from lotsub import gtsim  # noqa: E402

P = yaml.safe_load(open(ROOT / "config/params.yaml"))
PC = P["design_c"]


def setup(rng):
    Pn = PC["provinces"]
    months = pd.period_range(PC["months"][0], PC["months"][1], freq="M")
    T = len(months)
    te = list(months.astype(str)).index(P["sample"]["monthly_event"])
    pop = np.exp(np.log(PC["pop_lognormal"]["median"]) + PC["pop_lognormal"]["sigma"] * rng.normal(size=Pn))
    pop[0] = PC["pop_lognormal"]["bangkok"]
    zl = (np.log(pop) - np.log(pop).mean()) / np.log(pop).std()
    rho = PC["exposure_pop_corr"]
    Ex = rho * zl + np.sqrt(1 - rho ** 2) * rng.normal(size=Pn)
    Ex = (Ex - Ex.mean()) / Ex.std()
    bw = PC["event_bin_months"]
    tt = np.arange(T)
    bins = np.floor((tt - te) / bw).astype(int)
    return dict(Pn=Pn, T=T, te=te, pop=pop, E=Ex, bins=bins, months=months)


def simulate(S, rng, scen: str, eff_u: float, eff_g: float):
    Pn, T, Ex = S["Pn"], S["T"], S["E"]
    yrs = (np.arange(T) - 0) / 12.0
    post = (np.arange(T) >= S["te"]).astype(float)
    base = {"U": np.log(PC["lottery_share"] / (1 - PC["lottery_share"])), "G": 0.0, "C": np.log(1.5)}
    out = {}
    common_pt = rng.normal(0, 0.05, (Pn, T))
    for gname in ("U", "G", "C"):
        a = base[gname] + rng.normal(0, 0.2, Pn)[:, None]
        b = np.cumsum(rng.normal(0, 0.03, T))[None, :]
        trend = np.zeros((Pn, T))
        if scen in ("S1", "S2"):
            trend += PC["digital_trend"] * Ex[:, None] * yrs[None, :]
        if scen == "S2" and gname == "U":
            trend += PC["lottery_specific_trend"] * Ex[:, None] * yrs[None, :]
        eff = 0.0
        if gname == "U" and eff_u:
            eff = np.log(1 - eff_u) * Ex[:, None] * post[None, :]
        if gname == "G" and eff_g:
            eff = np.log(1 + eff_g) * Ex[:, None] * post[None, :]
        noise = rng.normal(0, PC["noise_sd"], (Pn, T))
        out[gname] = np.exp(a + b + trend + common_pt + eff + noise)
    n_eff = PC["n_eff_median"] * S["pop"] / PC["pop_lognormal"]["median"]
    obs = {}
    vals = {g: np.zeros((Pn, T)) for g in out}
    for p in range(Pn):
        lat = np.column_stack([out["U"][p], out["G"][p], out["C"][p]])
        v = gtsim.gt_request(lat, n_eff[p], rng, privacy_k=3)
        vals["U"][p], vals["G"][p], vals["C"][p] = v[:, 0], v[:, 1], v[:, 2]
    return vals


def build_X(S, keep_p):
    Ex = S["E"]
    bins = S["bins"]
    Pn, T = S["Pn"], S["T"]
    pid = np.repeat(np.arange(Pn), T)
    tid = np.tile(np.arange(T), Pn)
    b_all = np.tile(bins, Pn)
    blist = [b for b in sorted(np.unique(bins)) if b != -1]
    X = np.column_stack([(b_all == b) * Ex[pid] for b in blist]).astype(float)
    m = np.isin(pid, np.where(keep_p)[0])
    r = np.zeros(len(blist))
    lo, hi = PC["pooled_post_bins"]
    for j, b in enumerate(blist):
        if lo <= b <= hi:
            r[j] = 1.0 / (hi - lo + 1)
    pre_idx = [j for j, b in enumerate(blist) if b < -1]
    return X[m], pid[m], tid[m], r, blist, pre_idx


def fit_es(kind, vals, S, keep_p, pair=("U", "G")):
    X, pid, tid, r, blist, pre_idx = build_X(S, keep_p)
    sel = np.isin(np.repeat(np.arange(S["Pn"]), S["T"]), np.where(keep_p)[0])
    a = vals[pair[0]].ravel()[sel]
    b = vals[pair[1]].ravel()[sel]
    if kind == "dd":
        res = E.glm_hdfe(a, X, [pid, tid], family="poisson")
    else:
        n = a + b
        sh = np.divide(a, n, out=np.zeros_like(a), where=n > 0)
        res = E.glm_hdfe(sh, X, [pid, tid], family="binomial", n=n)
    est, se = res.lincom(r)
    p = 2 * stats.t.sf(abs(est / se), df=res.n_clusters - 1)
    pre = res.coef[pre_idx]
    # breakdown relative magnitude: largest Mbar whose conservative interval excludes zero
    n_post = PC["pooled_post_bins"][1] - PC["pooled_post_bins"][0] + 1
    lo_hi = lambda m: E.rm_bound(pre[-6:], est, se, n_post, m)  # noqa: E731 (last three years of pre bins)
    bd = 0.0
    for m in np.arange(0.0, 2.01, 0.05):
        lo, hi = lo_hi(m)
        if lo > 0 or hi < 0:
            bd = m
        else:
            break
    return res, est, se, p, bd


def coverage(vals, S, pair):
    pre = S["bins"] < -1
    ok = np.ones(S["Pn"], bool)
    for g in pair:
        ok &= (vals[g][:, pre] > 0).mean(axis=1) >= PC["coverage_rule"]
    return ok


def main(reps=None):
    t0 = time.time()
    reps = reps or PC["reps"]
    S = setup(np.random.default_rng(2024))
    scen_list = [("S0", 0.0, 0.0, "P2"), ("S1", 0.0, 0.0, "P2"), ("S2", 0.0, 0.0, "P2")]
    scen_list += [("S1", e, 0.0, "P2") for e in PC["effect_grid"] if e > 0]
    scen_list += [("S1", 0.0, e, "P3") for e in PC["effect_grid"]]
    rows = []
    for si, (scen, eu, eg, target) in enumerate(scen_list):
        rng = np.random.default_rng(5000 + si)
        rec = []
        for rep in range(reps):
            vals = simulate(S, rng, scen, eu, eg)
            if target == "P2":
                pair = ("U", "G")
                keep = coverage(vals, S, pair)
                r_dd = fit_es("dd", vals, S, keep, pair)
                r_ddd = fit_es("ddd", vals, S, keep, pair)
                pb = E.score_bootstrap_p(r_ddd[0], build_X(S, keep)[3], B=399, rng=rep) if eu == 0 else np.nan
                rec.append([r_dd[1], r_dd[2], r_dd[3], r_ddd[1], r_ddd[2], r_ddd[3], pb, r_ddd[4], keep.sum()])
            else:
                pair = ("G", "C")
                keep = coverage(vals, S, pair)
                r_ddd = fit_es("ddd", vals, S, keep, pair)
                rec.append([np.nan, np.nan, np.nan, r_ddd[1], r_ddd[2], r_ddd[3], np.nan, r_ddd[4], keep.sum()])
        a = np.array(rec, float)
        truth = (np.log(1 - eu) if eu else 0.0) if target == "P2" else (np.log(1 + eg) if eg else 0.0)
        for name, j in (("dd", 0), ("ddd", 3)):
            if np.all(np.isnan(a[:, j])):
                continue
            rows.append({"scenario": scen, "target": target, "effect": eu if target == "P2" else eg,
                         "estimator": name, "truth": truth, "mean_est": np.nanmean(a[:, j]),
                         "sd_est": np.nanstd(a[:, j], ddof=1), "mean_se": np.nanmean(a[:, j + 1]),
                         "rej": np.nanmean(a[:, j + 2] < 0.05),
                         "rej_boot": np.nanmean(a[:, 6] < 0.05) if name == "ddd" and not np.all(np.isnan(a[:, 6])) else np.nan,
                         "median_breakdown_M": np.nanmedian(a[:, 7]) if name == "ddd" else np.nan,
                         "mean_provinces_kept": a[:, 8].mean(), "reps": reps})
        print(f"[C] {scen} {target} eu={eu} eg={eg} done ({time.time()-t0:.0f}s)", flush=True)
    pd.DataFrame(rows).to_csv(ROOT / "outputs/mc/design_c.csv", index=False)

    # one illustrative draw for the event-study figure (scenario S1, 10% effect, and S2 null)
    ill = []
    for scen, eu in (("S1", 0.10), ("S2", 0.0)):
        rng = np.random.default_rng(99)
        acc_dd, acc_ddd = [], []
        for rep in range(min(reps, 60)):
            vals = simulate(S, rng, scen, eu, 0.0)
            keep = coverage(vals, S, ("U", "G"))
            acc_dd.append(fit_es("dd", vals, S, keep)[0].coef)
            acc_ddd.append(fit_es("ddd", vals, S, keep)[0].coef)
        blist = build_X(S, np.ones(S["Pn"], bool))[4]
        for b, m1, s1, m2, s2 in zip(blist, np.mean(acc_dd, 0), np.std(acc_dd, 0), np.mean(acc_ddd, 0), np.std(acc_ddd, 0)):
            ill.append({"scenario": scen, "effect": eu, "bin": b, "dd_mean": m1, "dd_sd": s1, "ddd_mean": m2, "ddd_sd": s2})
    pd.DataFrame(ill).to_csv(ROOT / "outputs/mc/design_c_eventstudy.csv", index=False)
    yaml.safe_dump({"seconds": round(time.time() - t0), "reps": reps,
                    "E_logpop_corr": float(np.corrcoef(S["E"], np.log(S["pop"]))[0, 1])},
                   open(ROOT / "outputs/mc/design_c_meta.yaml", "w"))


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=None)
    main(ap.parse_args().reps)
