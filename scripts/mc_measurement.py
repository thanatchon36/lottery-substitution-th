"""Measurement Monte Carlo: how much rounding and joint normalisation distort the
pre-draw spike of a term that shares a request with a much larger anchor.

The quantity of interest is the average of the k = -3..0 profile coefficients
estimated as in Design A (no treatment). Writes outputs/mc/measurement.csv.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import mc_design_a as A  # noqa: E402
from lotsub import estimators as E  # noqa: E402
from lotsub import gtsim  # noqa: E402

RATIOS = [1.0, 0.5, 0.2, 0.1, 0.05, 0.02, 0.01]
NEFF = [25, 400]


def main(reps: int = 120):
    t0 = time.time()
    cyc, _ = A.build_design()
    zero_post = np.zeros(len(cyc))
    X, _, names = A.design_matrix(cyc, zero_post, trend=False)
    X = X[:, :-len(A.KS)]  # drop the (all-zero) post interactions
    names = names[:-len(A.KS)]
    r = np.zeros(X.shape[1])
    for k in A.PRIM:
        r[names.index(f"k{k}")] = 1 / len(A.PRIM)
    prof = A.PA["baseline_profile"]["strong"]
    truth = float(np.mean([prof[k] for k in A.PRIM]))
    g = cyc["cycle"].values
    rows = []
    for n_eff in NEFF:
        for ratio in RATIOS:
            rng = np.random.default_rng(int(n_eff * 1000 + ratio * 100))
            est, zeros, distinct = [], [], []
            for _ in range(reps):
                lam = A.latent(cyc, rng, prof, 0.0)
                y = np.empty(len(cyc))
                for w in np.unique(cyc["window"].values):
                    ix = np.where(cyc["window"].values == w)[0]
                    if ratio >= 1.0:
                        y[ix] = gtsim.gt_request(lam[ix], n_eff, rng)
                    else:
                        anchor = np.exp(np.log(1 / ratio) + rng.normal(0, 0.05, len(ix)))
                        v = gtsim.gt_request(np.column_stack([lam[ix], anchor]), n_eff, rng)
                        y[ix] = v[:, 0]
                zeros.append(np.mean(y == 0))
                distinct.append(len(np.unique(y)))
                try:
                    res = E.poisson_fe(y, X, g)
                    est.append(res.lincom(r)[0])
                except np.linalg.LinAlgError:
                    est.append(np.nan)
            est = np.array(est)
            rows.append({"n_eff": n_eff, "ratio": ratio, "truth": truth, "mean_est": np.nanmean(est),
                         "bias": np.nanmean(est) - truth, "sd": np.nanstd(est, ddof=1),
                         "rmse": np.sqrt(np.nanmean((est - truth) ** 2)), "share_zero": float(np.mean(zeros)),
                         "distinct_values": float(np.mean(distinct)), "reps": reps})
            print(f"[M] n_eff={n_eff} ratio={ratio} ({time.time()-t0:.0f}s)", flush=True)
    pd.DataFrame(rows).to_csv(ROOT / "outputs/mc/measurement.csv", index=False)


if __name__ == "__main__":
    main()
