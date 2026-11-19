"""Design B Monte Carlo: national weekly event design with synthetic DiD.

The threat studied is a measurement break in Google's Thai data five months
before treatment that moves Thai series by different amounts. Writes
outputs/mc/design_b.csv.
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
from lotsub import estimators as E  # noqa: E402
from lotsub import gtsim  # noqa: E402

P = yaml.safe_load(open(ROOT / "config/params.yaml"))
PB = P["design_b"]


def simulate(rng, scen: str, tau: float):
    T, T0, tb = PB["weeks"], PB["T0_week"], PB["break_week"]
    JF, JT = PB["donors_foreign"], PB["donors_thai"]
    f_thai = gtsim.ar1(T, 0.97, 0.15, rng) + np.cumsum(rng.normal(0, 0.01, T))
    f_lot = gtsim.ar1(T, 0.9, 0.10, rng)
    season = 0.08 * np.sin(2 * np.pi * np.arange(T) / 52.18)
    covid = np.zeros(T)
    covid[270:330] = rng.normal(-0.25, 0.05)  # a domestic shock common to Thai series
    units = []
    # treated: Thai factor + lottery factor
    units.append(1.0 * f_thai + 1.0 * f_lot + season + covid)
    # Thai donors: Thai factor, some lottery exposure
    for _ in range(JT):
        units.append(rng.uniform(0.5, 1.5) * f_thai + rng.uniform(0.0, 0.6) * f_lot + rng.uniform(0.5, 1.5) * season
                     + rng.uniform(0.5, 1.5) * covid)
    # foreign donors: lottery factor and their own national factor
    for _ in range(JF):
        own = gtsim.ar1(T, 0.97, 0.12, rng)
        units.append(rng.uniform(0.5, 1.5) * f_lot + own + rng.uniform(0.5, 1.5) * season)
    Y = np.array(units) + rng.normal(0, 1, (1 + JT + JF, 1)) + rng.normal(0, 0.05, (1 + JT + JF, T))
    thai = np.r_[True, np.ones(JT, bool), np.zeros(JF, bool)]
    if scen == "B1":
        Y[thai, tb:] += PB["break_size_mean"]
    elif scen == "B2":
        d = rng.normal(PB["break_size_mean"], PB["break_size_sd"], thai.sum())
        Y[np.where(thai)[0], tb:] += d[:, None]
    Y[0, T0:] += tau
    return Y, thai


def estimators(Y, thai):
    T0, tb = PB["T0_week"], PB["break_week"]
    JT = PB["donors_thai"]
    idx_thai = np.r_[0, np.arange(1, 1 + JT)]
    idx_for = np.r_[0, np.arange(1 + JT, Y.shape[0])]
    out = {
        "SDID: foreign donors": E.sdid(Y[idx_for], T0)["tau"],
        "SDID: Thai donors": E.sdid(Y[idx_thai], T0)["tau"],
        "SDID: all donors": E.sdid(Y, T0)["tau"],
        "SDID: Thai donors, post-break pre-period": E.sdid(Y[idx_thai][:, tb:], T0 - tb)["tau"],
        "ITS: treated only": E.its(Y[0], T0, trend_window=104),
    }
    return out


def main(reps=None):
    t0 = time.time()
    reps = reps or PB["reps"]
    rows = []
    for si, scen in enumerate(("B0", "B1", "B2")):
        for tau in PB["effect_grid"]:
            rng = np.random.default_rng(300 + si * 10 + int(abs(tau) * 100))
            rec = {}
            for _ in range(reps):
                Y, thai = simulate(rng, scen, tau)
                for k, v in estimators(Y, thai).items():
                    rec.setdefault(k, []).append(v)
            for k, v in rec.items():
                v = np.array(v)
                rows.append({"scenario": scen, "tau": tau, "estimator": k, "bias": v.mean() - tau,
                             "sd": v.std(ddof=1), "rmse": np.sqrt(np.mean((v - tau) ** 2)), "reps": reps})
            print(f"[B] {scen} tau={tau} done ({time.time()-t0:.0f}s)", flush=True)
    pd.DataFrame(rows).to_csv(ROOT / "outputs/mc/design_b.csv", index=False)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=None)
    main(ap.parse_args().reps)
