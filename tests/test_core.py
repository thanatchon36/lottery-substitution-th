import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lotsub import estimators as E  # noqa: E402
from lotsub import calendar as C  # noqa: E402
from lotsub import gtsim  # noqa: E402
from lotsub import figqa  # noqa: E402


def _poisson_panel(rng, G=60, T=15, K=3):
    g = np.repeat(np.arange(G), T)
    X = rng.normal(size=(G * T, K))
    a = rng.normal(0, 1, G)
    beta = np.array([0.3, -0.2, 0.1])[:K]
    y = rng.poisson(np.exp(a[g] + X @ beta)).astype(float)
    return y, X, g, beta


def test_poisson_fe_matches_dummy_glm():
    sm = pytest.importorskip("statsmodels.api")
    rng = np.random.default_rng(0)
    y, X, g, _ = _poisson_panel(rng)
    res = E.poisson_fe(y, X, g)
    D = pd.get_dummies(g).to_numpy(float)
    ref = sm.GLM(y, np.column_stack([X, D]), family=sm.families.Poisson()).fit()
    assert np.allclose(res.coef, ref.params[:3], atol=1e-6)


def test_poisson_fe_recovers_beta_and_handles_noninteger():
    rng = np.random.default_rng(1)
    y, X, g, beta = _poisson_panel(rng, G=400, T=20)
    res = E.poisson_fe(y * 0.37, X, g)  # scale-invariance with group FE
    assert np.allclose(res.coef, beta, atol=0.05)
    assert res.converged


def test_glm_hdfe_poisson_and_binomial_match_dummies():
    sm = pytest.importorskip("statsmodels.api")
    rng = np.random.default_rng(2)
    P, T = 25, 30
    p = np.repeat(np.arange(P), T)
    t = np.tile(np.arange(T), P)
    x = rng.normal(size=P * T)
    eta = rng.normal(0, .5, P)[p] + rng.normal(0, .3, T)[t] + 0.4 * x
    y = rng.poisson(np.exp(eta + 1)).astype(float)
    res = E.glm_hdfe(y, x, [p, t], family="poisson")
    D = np.column_stack([pd.get_dummies(p).to_numpy(float), pd.get_dummies(t).to_numpy(float)[:, 1:]])
    ref = sm.GLM(y, np.column_stack([x, D]), family=sm.families.Poisson()).fit()
    assert abs(res.coef[0] - ref.params[0]) < 1e-6
    n = rng.integers(20, 60, P * T).astype(float)
    s = rng.binomial(n.astype(int), 1 / (1 + np.exp(-eta))) / n
    resb = E.glm_hdfe(s, x, [p, t], family="binomial", n=n)
    refb = sm.GLM(np.column_stack([s * n, n - s * n]), np.column_stack([x, D]),
                  family=sm.families.Binomial()).fit()
    assert abs(resb.coef[0] - refb.params[0]) < 1e-6


def test_holm_and_randomization():
    adj = E.holm([0.01, 0.04, 0.03])
    assert np.allclose(adj, [0.03, 0.06, 0.06])
    assert E.randomization_p(3.0, np.array([0.1, -0.2, 4.0])) == pytest.approx(0.5)


def test_sdid_recovers_effect():
    rng = np.random.default_rng(3)
    N, T, T0 = 15, 120, 90
    F = np.cumsum(rng.normal(0, 0.1, (2, T)), axis=1)
    load = rng.uniform(0.5, 1.5, (N, 2))
    Y = load @ F + rng.normal(0, 0.05, (N, T)) + rng.normal(0, 1, N)[:, None]
    Y[0, T0:] += -0.3
    out = E.sdid(Y, T0)
    assert abs(out["tau"] + 0.3) < 0.08
    assert np.isclose(out["omega"].sum(), 1) and np.isclose(out["lambda"].sum(), 1)


def test_calendar_cycles_cover_days_once():
    d = C.load_draw_dates(ROOT / "data/raw/auto/draw_dates.csv")
    cyc = C.cycle_frame(d, "2015-01-01", "2026-10-31")
    assert cyc["date"].is_unique
    assert cyc["k"].max() == 2
    assert (cyc.groupby("cycle")["k"].max() == 2).all()
    w = C.windows("2015-01-01", "2026-10-31")
    a = C.assign_cycles_to_windows(cyc[~cyc.long_gap], w)
    assert (a >= 0).all()


def test_gt_request_normalises_to_100():
    rng = np.random.default_rng(4)
    v = gtsim.gt_request(np.ones((50, 2)) * [1, 3], 200, rng)
    assert v.max() == 100 and v.min() >= 0 and np.all(v == np.rint(v))


def test_figqa_detects_overlap():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(3, 2))
    ax.plot([0, 1], [0, 1])
    ax.text(0.5, 0.5, "label on the line")
    with pytest.raises(figqa.FigureQAError):
        figqa.check_figure(fig)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(3, 2))
    ax.text(0.2, 0.5, "overlapping text A")
    ax.text(0.25, 0.5, "overlapping text B")
    with pytest.raises(figqa.FigureQAError):
        figqa.check_figure(fig, check_lines=False)
    plt.close(fig)


def test_stage_requires_locks():
    from lotsub import data as D
    assert D.pap_locked()
    if (ROOT / "docs/STAGE2_OPENED").exists():
        assert D.addendum_locked() and D.stage() == 2
