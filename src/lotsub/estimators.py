"""Estimators used by the four designs.

* :func:`poisson_fe` - Poisson pseudo-maximum likelihood with one set of fixed
  effects, concentrated out exactly (Hausman, Hall and Griliches 1984). Used by
  Design A with draw-cycle fixed effects.
* :func:`glm_hdfe` - Poisson or binomial GLM with several sets of fixed effects,
  absorbed by weighted alternating projections inside IRLS (as in ppmlhdfe).
  Used by Design C.
* :func:`sdid` - synthetic difference-in-differences for one treated unit
  (Arkhangelsky et al. 2021). Used by Design B.
* cluster-robust variance, a wild score bootstrap, randomisation p-values,
  Holm adjustment, and a relative-magnitudes bound for event studies.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import stats


# --------------------------------------------------------------------------- utils

def _codes(g) -> tuple[np.ndarray, int]:
    _, inv = np.unique(np.asarray(g), return_inverse=True)
    return inv.astype(np.int64), int(inv.max()) + 1


def group_sum(x: np.ndarray, g: np.ndarray, G: int) -> np.ndarray:
    if x.ndim == 1:
        return np.bincount(g, weights=x, minlength=G)
    out = np.zeros((G, x.shape[1]))
    np.add.at(out, g, x)
    return out


@dataclass
class FitResult:
    coef: np.ndarray
    vcov: np.ndarray
    names: list
    n_obs: int
    n_clusters: int
    converged: bool
    iterations: int
    scores: np.ndarray = field(repr=False, default=None)   # cluster-level scores (G x K)
    bread: np.ndarray = field(repr=False, default=None)    # inverse information
    extra: dict = field(default_factory=dict)

    @property
    def se(self) -> np.ndarray:
        return np.sqrt(np.diag(self.vcov))

    def lincom(self, r: np.ndarray) -> tuple[float, float]:
        r = np.asarray(r, float)
        return float(r @ self.coef), float(np.sqrt(r @ self.vcov @ r))

    def lincom_p(self, r: np.ndarray, dist: str = "t") -> float:
        est, se = self.lincom(r)
        z = est / se
        if dist == "t":
            return float(2 * stats.t.sf(abs(z), df=max(self.n_clusters - 1, 1)))
        return float(2 * stats.norm.sf(abs(z)))


def recluster(res: "FitResult", cluster) -> np.ndarray:
    """Cluster-robust variance for a fitted model under a different clustering."""
    s_i = res.extra["s_i"]
    cl = np.asarray(cluster)[res.extra["keep"]] if "keep" in res.extra else np.asarray(cluster)
    c, C = _codes(cl)
    return cluster_vcov(group_sum(s_i, c, C), res.bread)


def cluster_vcov(scores_c: np.ndarray, bread: np.ndarray) -> np.ndarray:
    G = scores_c.shape[0]
    meat = scores_c.T @ scores_c
    return (G / max(G - 1, 1)) * bread @ meat @ bread


# --------------------------------------------------------- Poisson with one-way FE

def poisson_fe(y, X, g, cluster=None, names=None, maxit: int = 100, tol: float = 1e-10) -> FitResult:
    """Poisson PML with fixed effects for groups ``g``, concentrated out.

    Equivalent to PPML with a dummy for every group. Groups whose outcomes sum to
    zero carry no information and are dropped.
    """
    y = np.asarray(y, float)
    X = np.asarray(X, float)
    if X.ndim == 1:
        X = X[:, None]
    g, G = _codes(g)
    ysum = group_sum(y, g, G)
    keep = ysum[g] > 0
    y, X, g = y[keep], X[keep], g[keep]
    cl = None if cluster is None else np.asarray(cluster)[keep]
    g, G = _codes(g)
    ysum = group_sum(y, g, G)
    K = X.shape[1]
    beta = np.zeros(K)
    converged = False

    def _probs(b):
        eta = X @ b
        gmax = np.full(G, -np.inf)
        np.maximum.at(gmax, g, eta)
        e = np.exp(eta - gmax[g])
        return e / group_sum(e, g, G)[g]

    def _ll(p):
        with np.errstate(divide="ignore"):
            return float(np.sum(np.where(y > 0, y * np.log(p), 0.0)))

    p = _probs(beta)
    ll = _ll(p)
    for it in range(1, maxit + 1):
        mu = ysum[g] * p
        score = X.T @ (y - mu)
        xbar = group_sum(p[:, None] * X, g, G)
        info = (X * mu[:, None]).T @ X - (xbar * ysum[:, None]).T @ xbar
        try:
            step = np.linalg.solve(info, score)
        except np.linalg.LinAlgError:
            step = np.linalg.lstsq(info, score, rcond=None)[0]
        # step-halving line search keeps Newton from overshooting on spiky data
        t = 1.0
        for _ in range(30):
            p_new = _probs(beta + t * step)
            ll_new = _ll(p_new)
            if np.isfinite(ll_new) and ll_new >= ll - 1e-12:
                break
            t /= 2
        beta = beta + t * step
        p, ll = p_new, ll_new
        if np.max(np.abs(t * step)) < tol:
            converged = True
            break
    eta = X @ beta
    gmax = np.full(G, -np.inf)
    np.maximum.at(gmax, g, eta)
    e = np.exp(eta - gmax[g])
    p = e / group_sum(e, g, G)[g]
    mu = ysum[g] * p
    xbar = group_sum(p[:, None] * X, g, G)
    info = (X * mu[:, None]).T @ X - (xbar * ysum[:, None]).T @ xbar
    bread = np.linalg.inv(info)
    s_i = X * (y - mu)[:, None]
    if cl is None:
        c, C = g, G
    else:
        c, C = _codes(cl)
    s_c = group_sum(s_i, c, C)
    V = cluster_vcov(s_c, bread)
    return FitResult(beta, V, names or [f"x{j}" for j in range(K)], len(y), C, converged, it, s_c, bread,
                     {"mu": mu, "y": y, "s_i": s_i, "keep": keep})


# ------------------------------------------------- GLM with high-dimensional FE

def demean(M: np.ndarray, fes: list, w: np.ndarray, tol: float = 1e-10, maxit: int = 500,
           cache: dict | None = None) -> np.ndarray:
    """Weighted alternating projections: residualise columns of M on all FE sets."""
    M = np.array(M, float, copy=True)
    one_d = M.ndim == 1
    if one_d:
        M = M[:, None]
    wsums = []
    for (codes, G) in fes:
        wsums.append(np.bincount(codes, weights=w, minlength=G))
    for _ in range(maxit):
        delta = 0.0
        for (codes, G), ws in zip(fes, wsums):
            wm = np.empty((G, M.shape[1]))
            for j in range(M.shape[1]):
                wm[:, j] = np.bincount(codes, weights=w * M[:, j], minlength=G)
            wm /= np.where(ws > 0, ws, 1.0)[:, None]
            M -= wm[codes]
            delta = max(delta, float(np.max(np.abs(wm))))
        if delta < tol:
            break
    return M[:, 0] if one_d else M


def glm_hdfe(y, W, fes, family: str = "poisson", n=None, cluster=None, names=None,
             maxit: int = 200, tol: float = 1e-9) -> FitResult:
    """Poisson or binomial (share ``y`` with ``n`` trials) GLM with absorbed FE.

    ``fes`` is a list of integer-coded arrays. Returns coefficients on ``W`` with
    cluster-robust variance (clusters default to the first FE).
    """
    y = np.asarray(y, float)
    W = np.asarray(W, float)
    if W.ndim == 1:
        W = W[:, None]
    nn = np.ones_like(y) if n is None else np.asarray(n, float)
    keep = nn > 0
    fes_raw = [np.asarray(f) for f in fes]
    # drop FE groups without variation in the outcome (separation)
    for _ in range(3):
        for f in fes_raw:
            codes, G = _codes(f[keep])
            if family == "poisson":
                s = np.bincount(codes, weights=y[keep], minlength=G)
                bad = s <= 0
            else:
                num = np.bincount(codes, weights=(nn * y)[keep], minlength=G)
                den = np.bincount(codes, weights=nn[keep], minlength=G)
                bad = (num <= 0) | (num >= den)
            idx = np.where(keep)[0]
            keep[idx[bad[codes]]] = False
    y, W, nn = y[keep], W[keep], nn[keep]
    fes_c = [_codes(f[keep]) for f in fes_raw]
    cl_raw = fes_raw[0][keep] if cluster is None else np.asarray(cluster)[keep]
    K = W.shape[1]
    if family == "poisson":
        mu = (y + y.mean()) / 2.0
        eta = np.log(mu)
    elif family == "binomial":
        mu = (nn * y + 0.5) / (nn + 1.0)
        eta = np.log(mu / (1 - mu))
    else:
        raise ValueError(family)
    beta = np.zeros(K)
    dev_old = np.inf
    converged = False
    Wt_prev = None
    for it in range(1, maxit + 1):
        if family == "poisson":
            w = mu
            z = eta + (y - mu) / mu
        else:
            w = nn * mu * (1 - mu)
            z = eta + (y - mu) / (mu * (1 - mu))
        # warm start: anything in the span of the fixed effects can be removed before
        # projecting, so start from the previous residuals (W) and from z minus the
        # current fixed-effect part of eta (z); the projection residual is unchanged.
        W_start = W if Wt_prev is None else Wt_prev
        z_start = z if Wt_prev is None else z - (eta - W @ beta)
        Mt = demean(np.column_stack([z_start, W_start]), fes_c, w, tol=1e-10)
        zt, Wt = Mt[:, 0], Mt[:, 1:]
        Wt_prev = Wt
        sw = np.sqrt(w)
        beta, *_ = np.linalg.lstsq(Wt * sw[:, None], zt * sw, rcond=None)
        resid = zt - Wt @ beta
        eta = z - resid
        if family == "poisson":
            eta = np.minimum(eta, 50)
            mu = np.exp(eta)
            with np.errstate(divide="ignore", invalid="ignore"):
                dev = 2 * np.sum(np.where(y > 0, y * np.log(y / mu), 0.0) - (y - mu))
        else:
            mu = 1 / (1 + np.exp(-eta))
            mu = np.clip(mu, 1e-12, 1 - 1e-12)
            with np.errstate(divide="ignore", invalid="ignore"):
                dev = 2 * np.sum(nn * (np.where(y > 0, y * np.log(y / mu), 0.0)
                                       + np.where(y < 1, (1 - y) * np.log((1 - y) / (1 - mu)), 0.0)))
        if abs(dev - dev_old) / (abs(dev) + 0.1) < tol:
            converged = True
            break
        dev_old = dev
    # final scores and bread on demeaned regressors
    if family == "poisson":
        w = mu
        u = y - mu
    else:
        w = nn * mu * (1 - mu)
        u = nn * (y - mu)
    Wt = demean(W if Wt_prev is None else Wt_prev, fes_c, w, tol=1e-11)
    if Wt.ndim == 1:
        Wt = Wt[:, None]
    bread = np.linalg.inv((Wt * w[:, None]).T @ Wt)
    c, C = _codes(cl_raw)
    s_c = group_sum(Wt * u[:, None], c, C)
    V = cluster_vcov(s_c, bread)
    return FitResult(beta, V, names or [f"w{j}" for j in range(K)], len(y), C, converged, it, s_c, bread,
                     {"mu": mu, "y": y, "n": nn})


# ------------------------------------------------------------- inference helpers

def score_bootstrap_p(res: FitResult, r: np.ndarray, B: int = 999, rng=None, weights: str = "webb") -> float:
    """Wild score bootstrap p-value for H0: r'beta = 0 (Kline and Santos 2012).

    Uses unrestricted cluster scores and studentises each draw with its own
    cluster-robust variance.
    """
    rng = np.random.default_rng(rng)
    r = np.asarray(r, float)
    est, se = res.lincom(r)
    t0 = est / se
    S, Bm = res.scores, res.bread
    G = S.shape[0]
    a = Bm @ r  # K
    sa = S @ a  # per-cluster contribution to r'(beta*-beta)
    if weights == "webb":
        vals = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)])
        Wd = rng.choice(vals, size=(B, G))
    else:
        Wd = rng.choice([-1.0, 1.0], size=(B, G))
    num = Wd @ sa
    # variance of each draw: sum over clusters of (w_g * s_g'a)^2 = sum (s_g'a)^2 since w^2 has mean 1;
    # studentise with the draw-specific sum of squares
    den = np.sqrt((G / (G - 1)) * ((Wd * sa) ** 2).sum(axis=1))
    tb = num / den
    return float((np.sum(np.abs(tb) >= abs(t0)) + 1) / (B + 1))


def randomization_p(stat: float, placebo: np.ndarray) -> float:
    placebo = np.asarray(placebo, float)
    placebo = placebo[np.isfinite(placebo)]
    return float((np.sum(np.abs(placebo) >= abs(stat)) + 1) / (len(placebo) + 1))


def holm(pvals) -> np.ndarray:
    p = np.asarray(pvals, float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj


def rm_bound(pre: np.ndarray, post_avg: float, post_se: float, n_post: int, mbar: float,
             alpha: float = 0.05) -> tuple[float, float]:
    """Conservative relative-magnitudes interval for an average post-period effect.

    Under Rambachan and Roth's (2023) restriction that each post-period change in
    the trend violation is at most ``mbar`` times the largest pre-period change,
    the bias of the h-th post coefficient is at most (h+1)*mbar*D, so the average
    over ``n_post`` periods is biased by at most mbar*D*(n_post+1)/2. The interval
    adds this to a conventional interval and ignores the sampling error in D, so it
    is an approximation; the application uses the HonestDiD procedure.
    """
    pre = np.asarray(pre, float)
    seq = np.concatenate([pre, [0.0]])  # reference period normalised to zero
    D = float(np.max(np.abs(np.diff(seq)))) if len(seq) > 1 else 0.0
    b = mbar * D * (n_post + 1) / 2.0
    z = stats.norm.ppf(1 - alpha / 2)
    return post_avg - b - z * post_se, post_avg + b + z * post_se


# ------------------------------------------------------------------------- SDID

def _proj_simplex(v: np.ndarray) -> np.ndarray:
    n = len(v)
    u = np.sort(v)[::-1]
    css = np.cumsum(u)
    rho = np.nonzero(u * np.arange(1, n + 1) > (css - 1))[0][-1]
    theta = (css[rho] - 1) / (rho + 1.0)
    return np.maximum(v - theta, 0)


def _simplex_ls(A: np.ndarray, b: np.ndarray, ridge: float, iters: int = 3000) -> np.ndarray:
    """min_w ||A w - b||^2 + ridge ||w||^2 over the simplex, by accelerated projected gradient."""
    m = A.shape[1]
    L = 2 * (np.linalg.norm(A, 2) ** 2 + ridge)
    w = np.full(m, 1.0 / m)
    v = w.copy()
    tk = 1.0
    for _ in range(iters):
        grad = 2 * (A.T @ (A @ v - b) + ridge * v)
        w_new = _proj_simplex(v - grad / L)
        t_new = (1 + np.sqrt(1 + 4 * tk ** 2)) / 2
        v = w_new + ((tk - 1) / t_new) * (w_new - w)
        if np.max(np.abs(w_new - w)) < 1e-10:
            w = w_new
            break
        w, tk = w_new, t_new
    return w


def sdid(Y: np.ndarray, T0: int) -> dict:
    """Synthetic DiD with unit 0 treated from period T0 on.

    ``Y`` is (N, T). Returns the estimate and the unit and time weights.
    """
    Y = np.asarray(Y, float)
    N, T = Y.shape
    ytr, Yco = Y[0], Y[1:]
    Tpost = T - T0
    sigma = np.std(np.diff(Yco[:, :T0], axis=1), ddof=1)
    zeta = (1 * Tpost) ** 0.25 * sigma
    # unit weights (intercept removed by demeaning over pre-period time)
    A = Yco[:, :T0].T - Yco[:, :T0].T.mean(axis=0, keepdims=True)
    b = ytr[:T0] - ytr[:T0].mean()
    omega = _simplex_ls(A, b, ridge=zeta ** 2 * T0)
    # time weights (intercept removed by demeaning across control units)
    A2 = Yco[:, :T0] - Yco[:, :T0].mean(axis=0, keepdims=True)
    b2 = Yco[:, T0:].mean(axis=1) - Yco[:, T0:].mean()
    lam = _simplex_ls(A2, b2, ridge=(1e-6 * sigma) ** 2 * T0)
    d_tr = ytr[T0:].mean() - lam @ ytr[:T0]
    d_co = Yco[:, T0:].mean(axis=1) - Yco[:, :T0] @ lam
    tau = d_tr - omega @ d_co
    return {"tau": float(tau), "omega": omega, "lambda": lam}


def did_simple(Y: np.ndarray, T0: int) -> float:
    Y = np.asarray(Y, float)
    d = Y[:, T0:].mean(axis=1) - Y[:, :T0].mean(axis=1)
    return float(d[0] - d[1:].mean())


def its(y: np.ndarray, T0: int, trend_window: int | None = None) -> float:
    """Interrupted time series: post mean minus a linear pre-trend extrapolation."""
    y = np.asarray(y, float)
    t = np.arange(len(y))
    lo = 0 if trend_window is None else max(0, T0 - trend_window)
    b = np.polyfit(t[lo:T0], y[lo:T0], 1)
    return float(np.mean(y[T0:] - np.polyval(b, t[T0:])))
