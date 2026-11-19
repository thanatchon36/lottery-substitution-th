"""Stage 2: estimates on the full sample, as registered in PAP.md and PAP_addendum_stage1.md.

Writes outputs/results/. Every estimate in the paper comes from these files.
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from lotsub import calendar as C  # noqa: E402
from lotsub import data as D  # noqa: E402
from lotsub import estimators as E  # noqa: E402
import stage1 as S1  # noqa: E402

OUT = ROOT / "outputs/results"
END = "2026-10-31"
T0 = pd.Timestamp("2022-06-16")
KS = list(range(-7, 3))


def load():
    assert D.stage() == 2, "Stage 2 is not open"
    long = D.load_trends("manifest_draw1.csv")
    man = pd.read_csv(ROOT / "data/raw/inbox/gtrends/manifest_draw1.csv")
    return long.merge(man[["id", "tf"]], left_on="request", right_on="id", how="left")


def cycles(start="2015-01-01"):
    dates = C.load_draw_dates(ROOT / "data/raw/auto/draw_dates.csv")
    cyc = C.cycle_frame(dates, start, END)
    cyc = cyc[~cyc["long_gap"]].reset_index(drop=True)
    cyc["post"] = (cyc["draw_date"] >= T0).astype(float)
    cyc["t"] = (cyc["draw_date"] - T0).dt.days / 365.25
    cyc["quarter"] = cyc["draw_date"].dt.year * 10 + cyc["draw_date"].dt.quarter
    return cyc


def series(long, g, cyc):
    S1.STAGE1_END = END
    df, _ = S1.daily_series(long[long["part"] == "D1a"], g, cyc)
    return df


def design(df, trend=True, post_col="post"):
    cols, names = [], []
    for d in range(1, 7):
        cols.append((df["dow"].values == d).astype(float)); names.append(f"dow{d}")
    for k in KS:
        kd = (df["k"].values == k).astype(float)
        cols.append(kd); names.append(f"k{k}")
        if trend:
            cols.append(kd * df["t"].values); names.append(f"k{k}_t")
        cols.append(kd * df[post_col].values); names.append(f"post_k{k}")
    return np.column_stack(cols), names


def rvec(names, ks, prefix="post_k"):
    r = np.zeros(len(names))
    for k in ks:
        r[names.index(f"{prefix}{k}")] = 1 / len(ks)
    return r


def fit_one(df, trend=True, cluster="quarter", ks=(-3, -2, -1, 0)):
    X, names = design(df, trend)
    res = E.poisson_fe(df["y"].values, X, df["cycle"].values, cluster=df[cluster].values, names=names)
    r = rvec(names, ks)
    est, se = res.lincom(r)
    p = 2 * stats.t.sf(abs(est / se), df=res.n_clusters - 1)
    return {"est": est, "se": se, "p": p, "n_days": res.n_obs, "n_clusters": res.n_clusters}, res, names


def fit_diff(dfu, dfp, trend=True, cluster="quarter", ks=(-3, -2, -1, 0)):
    """Stacked U and P with group-specific everything; returns theta_U - theta_P."""
    common = pd.merge(dfu[["date"]], dfp[["date"]], on="date")["date"]
    a = dfu[dfu["date"].isin(common)].reset_index(drop=True)
    b = dfp[dfp["date"].isin(common)].reset_index(drop=True)
    Xa, names = design(a, trend)
    Xb, _ = design(b, trend)
    K = Xa.shape[1]
    X = np.block([[Xa, np.zeros((len(a), K))], [np.zeros((len(b), K)), Xb]])
    y = np.r_[a["y"].values, b["y"].values]
    g = np.r_[a["cycle"].values, b["cycle"].values + 10_000]
    cl = np.r_[a[cluster].values, b[cluster].values]
    res = E.poisson_fe(y, X, g, cluster=cl)
    r = np.r_[rvec(names, ks), -rvec(names, ks)]
    est, se = res.lincom(r)
    return {"est": est, "se": se, "p": 2 * stats.t.sf(abs(est / se), df=res.n_clusters - 1),
            "n_days": int(len(common)), "n_clusters": res.n_clusters}


def ri_pvalue(df, est, trend=True):
    pre = df[df["post"] == 0].copy()
    fakes = pd.date_range("2016-07-01", "2021-01-01", freq="61D")
    vals = []
    for f in fakes:
        pre["fpost"] = (pre["draw_date"] >= f).astype(float)
        pre["t"] = (pre["draw_date"] - f).dt.days / 365.25
        X, names = design(pre, trend, post_col="fpost")
        try:
            res = E.poisson_fe(pre["y"].values, X, pre["cycle"].values, names=names)
            vals.append(res.lincom(rvec(names, (-3, -2, -1, 0)))[0])
        except Exception:
            continue
    return E.randomization_p(est, np.array(vals)), vals


def weekly_ratios(long):
    sub = long[long["part"] == "D1b"]
    # the 5-year request whose span covers 26 weeks either side of the start with most room
    best, room = None, -1
    lo_need, hi_need = T0 - pd.Timedelta(weeks=27), T0 + pd.Timedelta(weeks=27)
    for rid, s in sub.groupby("request"):
        if s["date"].min() <= lo_need and s["date"].max() >= hi_need:
            r = min((lo_need - s["date"].min()).days, (s["date"].max() - hi_need).days)
            if r > room:
                best, room = rid, r
    w = sub[sub["request"] == best].pivot(index="date", columns="label", values="value")
    w = w[(w.index >= T0 - pd.Timedelta(weeks=26)) & (w.index < T0 + pd.Timedelta(weeks=26))]
    post = (w.index >= T0 + pd.Timedelta(weeks=4)).astype(float)
    keep = (w.index < T0) | (w.index >= T0 + pd.Timedelta(weeks=4))
    rows = []
    for g in ("U", "F", "G"):
        y = np.log(w[g].clip(lower=0.5) / w["P"].clip(lower=0.5))[keep]
        X = sm.add_constant(post[keep])
        m = sm.OLS(y.values, X).fit(cov_type="HAC", cov_kwds={"maxlags": 8})
        rows.append({"ratio": f"{g}/P", "change": float(m.params[1]), "se": float(m.bse[1]),
                     "p": float(m.pvalues[1]), "weeks": int(keep.sum())})
    lw = w["L"]
    first = {"L_mean_pre": float(lw[w.index < T0].mean()), "L_mean_post": float(lw[w.index >= T0].mean()),
             "request_span": f"{sub[sub.request == best].date.min():%Y-%m-%d} to {sub[sub.request == best].date.max():%Y-%m-%d}"}
    return pd.DataFrame(rows), first, w


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    long = load()
    cyc = cycles()
    dfs = {g: series(long, g, cyc) for g in ("U", "F", "G", "R", "P", "L")}
    res_rows, prof_rows = [], []
    # V4 break test first (addendum A4.2)
    v4, rp, np_ = fit_one(dfs["P"])
    res_rows.append({"stat": "V4 break: P1 statistic for placebo P", **v4})
    # P1 registered
    p1, r1, n1 = fit_one(dfs["U"])
    ri_p, ri_vals = ri_pvalue(dfs["U"], p1["est"])
    res_rows.append({"stat": "P1 (registered: trend, quarter clusters)", **p1, "p_ri": ri_p, "n_placebo": len(ri_vals)})
    p1d = fit_diff(dfs["U"], dfs["P"])
    res_rows.append({"stat": "P1 placebo-differenced (U - P)", **p1d})
    p1n, _, _ = fit_one(dfs["U"], trend=False)
    res_rows.append({"stat": "P1 without trend terms (secondary)", **p1n})
    for g in ("F", "G", "R"):
        o, _, _ = fit_one(dfs[g])
        res_rows.append({"stat": f"Design A, group {g} (secondary)", **o})
    # profile coefficients for figures
    for g, (res, names) in {"U": (r1, n1), "P": (rp, np_)}.items():
        for k in KS:
            j = names.index(f"post_k{k}")
            prof_rows.append({"group": g, "k": k, "theta": res.coef[j], "se": res.se[j]})
    pd.DataFrame(res_rows).to_csv(OUT / "design_a.csv", index=False)
    pd.DataFrame(prof_rows).to_csv(OUT / "design_a_theta.csv", index=False)
    pd.DataFrame({"placebo_est": ri_vals}).to_csv(OUT / "design_a_ri.csv", index=False)
    # specification curve (addendum A4.5)
    spec = []
    cyc17 = cycles("2017-01-01")
    d17 = {g: series(long, g, cyc17) for g in ("U", "P")}
    for trend, cl, ks, start, diff in itertools.product((True, False), ("quarter", "cycle"),
                                                        ((-3, -2, -1, 0), (-1, 0)), ("2015", "2017"), (False, True)):
        dd = dfs if start == "2015" else d17
        o = fit_diff(dd["U"], dd["P"], trend, cl, ks) if diff else fit_one(dd["U"], trend, cl, ks)[0]
        spec.append({"trend": trend, "cluster": cl, "window": f"{ks[0]}..{ks[-1]}", "start": start,
                     "placebo_diff": diff, **o,
                     "registered": trend and cl == "quarter" and ks == (-3, -2, -1, 0) and start == "2015" and not diff})
    pd.DataFrame(spec).to_csv(OUT / "spec_curve.csv", index=False)
    # Design D: the 2020 gap (pre-2022 data)
    dates = C.load_draw_dates(ROOT / "data/raw/auto/draw_dates.csv")
    gap = []
    for g in ("U", "F", "G", "R", "P"):
        gt = S1.gap_test(long[long["part"] == "D1a"], g, dates)
        gap.append({"group": g, **gt})
    gap = pd.DataFrame(gap)
    gap.to_csv(OUT / "design_d.csv", index=False)
    f, g_ = gap.set_index("group").loc["F"], gap.set_index("group").loc["G"]
    h5 = {"F_minus_G": f["coef"] - g_["coef"], "se_approx": float(np.hypot(f["se"], g_["se"]))}
    h5["p_approx"] = float(2 * stats.norm.sf(abs(h5["F_minus_G"] / h5["se_approx"])))
    # exploratory weekly ratios (addendum A4.3)
    wr, first, w = weekly_ratios(long)
    wr.to_csv(OUT / "weekly_ratios.csv", index=False)
    w.to_csv(OUT / "weekly_window.csv")
    # daily series for figures (U and P, full sample, cycle-level averages)
    for g in ("U", "P"):
        dfs[g][["date", "draw_date", "k", "y", "post", "cycle"]].to_csv(OUT / f"daily_{g}.csv", index=False)
    json.dump({"h5": h5, "first_stage_weekly": first, "mde_note": "see outputs/stage1"},
              open(OUT / "extra.json", "w"), indent=1, default=float)
    print(pd.DataFrame(res_rows).round(4).to_string())
    print(gap.round(3).to_string())
    print(h5)
    print(wr.round(4).to_string())
    print(first)
    sc = pd.DataFrame(spec)
    print("spec curve: share negative", (sc.est < 0).mean(), "share p<0.05", (sc.p < 0.05).mean(),
          "range", sc.est.min(), sc.est.max())


if __name__ == "__main__":
    main()
