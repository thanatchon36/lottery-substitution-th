"""Stage 1 (pre-2022 data only), as registered in PAP section 7.

Reads Google Trends only through lotsub.data.load_trends, which truncates at
2021-12-31 while docs/STAGE2_OPENED does not exist. Runs the validation tests the
available data allow, recalibrates the Design A simulation parameters, and
re-runs the Design A power analysis. Writes outputs/stage1/.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from lotsub import calendar as C  # noqa: E402
from lotsub import data as D  # noqa: E402
from lotsub import estimators as E  # noqa: E402
from lotsub import gtsim  # noqa: E402

OUT = ROOT / "outputs/stage1"
P = yaml.safe_load(open(ROOT / "config/params.yaml"))
KS = list(range(-7, 3))
PRIM = [-3, -2, -1, 0]
GROUPS = ["U", "F", "G", "R", "L", "P"]
STAGE1_END = "2021-12-31"


def load_daily():
    assert D.stage() == 1, "Stage 1 script must run before Stage 2 is opened"
    long = D.load_trends("manifest_draw1.csv")
    man = pd.read_csv(ROOT / "data/raw/inbox/gtrends/manifest_draw1.csv")
    long = long.merge(man[["id", "tf"]], left_on="request", right_on="id", how="left")
    assert long["date"].max() <= pd.Timestamp(STAGE1_END)
    return long[long["part"] == "D1a"].copy()


def daily_series(long: pd.DataFrame, g: str, cyc: pd.DataFrame):
    """Each cycle read from the one window that contains it with most room (Proposition 2)."""
    sub = long[long["label"] == g]
    wins = []
    for rid, s in sub.groupby("request"):
        tf = s["tf"].iloc[0].split()
        lo, hi = pd.Timestamp(tf[0]), min(pd.Timestamp(tf[1]), pd.Timestamp(STAGE1_END))
        if s["value"].notna().any():
            wins.append((lo, hi, rid))
    wins.sort()
    span = cyc.groupby("cycle")["date"].agg(["min", "max"])
    pick = {}
    for c, (a, b) in span.iterrows():
        best, room = None, -1
        for lo, hi, rid in wins:
            if lo <= a and hi >= b:
                r = min((a - lo).days, (hi - b).days)
                if r > room:
                    best, room = rid, r
        pick[c] = best
    df = cyc.copy()
    df["request"] = df["cycle"].map(pick)
    df = df[df["request"].notna()]
    val = sub.set_index(["request", "date"])["value"]
    df["y"] = [val.get((r, d), np.nan) for r, d in zip(df["request"], df["date"])]
    return df.dropna(subset=["y"]).reset_index(drop=True), len(wins)


def profile_fit(df: pd.DataFrame, trend: bool):
    cols, names = [], []
    for d in range(1, 7):
        cols.append((df["dow"].values == d).astype(float)); names.append(f"dow{d}")
    for k in KS:
        cols.append((df["k"].values == k).astype(float)); names.append(f"k{k}")
    if trend:
        t = (df["draw_date"] - pd.Timestamp("2018-07-01")).dt.days.values / 365.25
        for k in KS:
            cols.append((df["k"].values == k) * t); names.append(f"k{k}_trend")
    X = np.column_stack(cols)
    q = df["draw_date"].dt.year.values * 10 + df["draw_date"].dt.quarter.values
    res = E.poisson_fe(df["y"].values, X, df["cycle"].values, cluster=q, names=names)
    return res, names


def lincom_p(res, names, which):
    r = np.zeros(len(names))
    for w in which:
        r[names.index(w)] = 1 / len(which)
    est, se = res.lincom(r)
    return est, se, 2 * stats.t.sf(abs(est / se), df=res.n_clusters - 1)


def gap_test(long: pd.DataFrame, g: str, dates):
    """V3: level during 17 Mar - 15 May 2020 relative to trend, within the window containing it."""
    sub = long[long["label"] == g]
    a, b = pd.Timestamp("2020-03-17"), pd.Timestamp("2020-05-15")
    best = None
    for rid, s in sub.groupby("request"):
        lo, hi = s["date"].min(), s["date"].max()
        if lo <= a - pd.Timedelta(days=60) and hi >= b + pd.Timedelta(days=60):
            best = s if best is None or min((a - lo).days, (hi - b).days) > min(
                (a - best["date"].min()).days, (best["date"].max() - b).days) else best
    if best is None:
        return None
    s = best.sort_values("date")
    cyc = C.cycle_frame(dates, s["date"].min(), s["date"].max(), max_gap=10_000)
    s = s.merge(cyc[["date", "k"]], on="date", how="left")
    gap = ((s["date"] >= a) & (s["date"] <= b)).astype(float).values
    import statsmodels.api as sm
    X = [np.ones(len(s)), (s["date"] - s["date"].min()).dt.days.values / 365.25, gap]
    for d in range(1, 7):
        X.append((s["date"].dt.dayofweek.values == d).astype(float))
    for k in KS:
        X.append(((s["k"].values == k) & (gap == 0)).astype(float))
    X = np.column_stack(X)
    m = sm.GLM(s["value"].values, X, family=sm.families.Poisson()).fit(cov_type="HAC", cov_kwds={"maxlags": 7})
    return {"coef": float(m.params[2]), "se": float(m.bse[2]), "pct_change": float(np.exp(m.params[2]) - 1),
            "n_days": int(len(s)), "window": f"{s['date'].min():%Y-%m-%d} to {s['date'].max():%Y-%m-%d}"}


def calibrate(df: pd.DataFrame, res, names):
    prof = {k: float(res.coef[names.index(f"k{k}")]) for k in KS}
    dow = [0.0] + [float(res.coef[names.index(f"dow{d}")]) for d in range(1, 7)]
    mu = res.extra["mu"]
    y = res.extra["y"]
    r = np.log((y + 1.0) / (mu + 1.0))
    keep = res.extra["keep"]
    dd = df.loc[keep].assign(r=r).sort_values("date")
    rr = dd["r"].values
    contiguous = np.r_[False, np.diff(dd["date"].values).astype("timedelta64[D]").astype(int) == 1]
    rho = float(np.corrcoef(rr[1:][contiguous[1:]], rr[:-1][contiguous[1:]])[0, 1])
    return {"profile": prof, "dow_effect": dow, "ar1": {"rho": rho, "sd": float(np.std(rr))},
            "share_zero": float(np.mean(df["y"] == 0)), "median_value": float(np.median(df["y"]))}


def power_rerun(cal: dict, reps: int = 200):
    import mc_design_a as A
    A.PA["baseline_profile"]["stage1"] = {int(k): v for k, v in cal["profile"].items()}
    A.PA["dow_effect"] = cal["dow_effect"]
    A.PA["ar1"] = {"rho": max(min(cal["ar1"]["rho"], 0.95), 0.0), "sd": cal["ar1"]["sd"]}
    cyc, _ = A.build_design()
    g, q, post = cyc["cycle"].values, cyc["quarter"].values, cyc["post"].values
    Xt, rt, _ = A.design_matrix(cyc, post, trend=True)
    rows = []
    for eff in (0.0, 0.05, 0.10, 0.15, 0.20):
        rng = np.random.default_rng(int(9000 + eff * 100))
        rej, est = [], []
        for _ in range(reps):
            lam = A.latent(cyc, rng, A.PA["baseline_profile"]["stage1"], eff)
            y = A.observe(cyc, lam, 400, rng)
            e, _, _, _, pq = A.one_fit(y, Xt, rt, g, q)
            rej.append(pq < 0.05); est.append(e)
        rows.append({"effect": eff, "power": float(np.mean(rej)), "mean_est": float(np.mean(est)),
                     "sd_est": float(np.std(est, ddof=1)), "reps": reps})
    return pd.DataFrame(rows)


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    long = load_daily()
    dates = C.load_draw_dates(ROOT / "data/raw/auto/draw_dates.csv")
    cyc = C.cycle_frame(dates, "2015-01-01", STAGE1_END)
    cyc = cyc[~cyc["long_gap"]].reset_index(drop=True)
    score, profiles, cal_all, meta = [], [], {}, {}
    for g in GROUPS:
        df, nwin = daily_series(long, g, cyc)
        meta[g] = {"days": int(len(df)), "cycles": int(df["cycle"].nunique()), "windows_with_data": nwin,
                   "share_zero": float(np.mean(df["y"] == 0)) if len(df) else None}
        print(g, meta[g], flush=True)
        if len(df) < 500 or (df["y"] > 0).mean() < 0.5:
            score.append({"group": g, "test": "V1/V4 draw response", "estimate": np.nan, "se": np.nan, "p": np.nan,
                          "result": "too little pre-2022 search (fewer than half of days non-zero)"})
            continue
        res, names = profile_fit(df, trend=False)
        est, se, p = lincom_p(res, names, [f"k{k}" for k in PRIM])
        for k in KS:
            j = names.index(f"k{k}")
            profiles.append({"group": g, "k": k, "coef": res.coef[j], "se": res.se[j]})
        resT, namesT = profile_fit(df, trend=True)
        drift, dse, dp = lincom_p(resT, namesT, [f"k{k}_trend" for k in PRIM])
        if g == "P":
            verdict = "pass" if p > 0.10 else "fail"
            test = "V4 placebo: no draw response"
        elif g in ("U", "R"):
            verdict = "pass" if (p < 0.01 and est > 0) else "fail"
            test = "V1 own-draw response (Thai draw)"
        else:
            verdict = "reported"
            test = "Thai-draw response (cross-draw, proxy)"
        score.append({"group": g, "test": test, "estimate": est, "se": se, "p": p, "result": verdict,
                      "pre_drift_per_year": drift, "pre_drift_p": dp})
        if g == "U":
            cal_all = calibrate(df, res, names)
    # V1 proxy: own-draw response of U relative to the Thai-draw response of F and G
    sc = pd.DataFrame(score).set_index("group")
    for other in ("F", "G"):
        if other in sc.index and np.isfinite(sc.loc[other, "estimate"]):
            o = sc.loc[other, "estimate"]
            ratio = sc.loc["U", "estimate"] / o if o > 0 else np.nan
            score.append({"group": f"U vs {other}", "test": "V1 proxy: U draw response / other's",
                          "estimate": ratio, "se": np.nan, "p": np.nan,
                          "result": "pass" if (sc.loc[other, "estimate"] <= 0 or ratio >= 2) else "fail"})
    for g in ("U", "R"):
        gt = gap_test(long, g, dates)
        if gt is None:
            score.append({"group": g, "test": "V3 draw gap", "result": "window not available"})
        else:
            score.append({"group": g, "test": "V3 draw gap (fall >= 30%)", "estimate": gt["pct_change"],
                          "se": gt["se"], "p": 2 * stats.norm.sf(abs(gt["coef"] / gt["se"])),
                          "result": "pass" if gt["pct_change"] <= -0.30 else "fail", "window": gt["window"]})
    for t in ("V2 schedule change", "V5 reliability (draw 2)", "V6 external (province data)"):
        score.append({"group": "-", "test": t, "result": "not computable: data missing"})
    pd.DataFrame(score).to_csv(OUT / "scorecard.csv", index=False)
    pd.DataFrame(profiles).to_csv(OUT / "profiles_pre2022.csv", index=False)
    yaml.safe_dump({"design_a_U": cal_all}, open(OUT / "params_stage1.yaml", "w"), sort_keys=False)
    pw = power_rerun(cal_all)
    pw.to_csv(OUT / "power_design_a.csv", index=False)
    meta["seconds"] = round(time.time() - t0)
    json.dump(meta, open(OUT / "meta.json", "w"), indent=1, default=float)
    print(pd.DataFrame(score).to_string())
    print(pw.to_string())
    print(json.dumps(meta, default=float))


if __name__ == "__main__":
    main()
