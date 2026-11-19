"""Simulate what Google Trends returns for a latent search volume.

Google Trends reports, for one request, the share of searches for each term in a
random sample of searches, rescaled so that the largest term-period in the
request equals 100 and rounded to an integer. Small values are noisy, and values
below a privacy threshold are reported as zero. The simulator reproduces these
four features: sampling, joint normalisation within a request, rounding, and a
count threshold.
"""
from __future__ import annotations

import numpy as np


def gt_request(latent: np.ndarray, n_eff: float, rng: np.random.Generator,
               privacy_k: int = 0, round_to_int: bool = True) -> np.ndarray:
    """Return Trends values for one request.

    Parameters
    ----------
    latent : array (T,) or (T, J)
        Expected search volume, in units where 1 = a baseline period of the
        reference term. All columns are normalised jointly, as in a request
        that contains J terms.
    n_eff : float
        Expected number of sampled searches in a period with latent volume 1.
    privacy_k : int
        Counts below this threshold are reported as zero.
    """
    lat = np.asarray(latent, float)
    counts = rng.poisson(np.maximum(lat, 0) * n_eff).astype(float)
    if privacy_k > 0:
        counts[counts < privacy_k] = 0.0
    m = counts.max()
    if m <= 0:
        return np.zeros_like(lat)
    vals = 100.0 * counts / m
    return np.rint(vals) if round_to_int else vals


def gt_windows(latent: np.ndarray, win_idx: list[np.ndarray], n_eff: float, rng,
               privacy_k: int = 0) -> list[np.ndarray]:
    """Simulate one request per window (each normalised separately)."""
    return [gt_request(latent[ix], n_eff, rng, privacy_k) for ix in win_idx]


def ar1(T: int, rho: float, sd: float, rng) -> np.ndarray:
    e = rng.normal(0.0, sd * np.sqrt(1 - rho ** 2), T)
    x = np.empty(T)
    x[0] = rng.normal(0.0, sd)
    for t in range(1, T):
        x[t] = rho * x[t - 1] + e[t]
    return x
