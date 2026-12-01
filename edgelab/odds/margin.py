"""Margin (overround) removal: decimal odds -> probabilities summing to 1.

All functions take an (n, k) array of decimal odds (rows = events, columns = outcomes) and return
(n, k) probabilities. Rows with any non-finite or <= 1 odds give NaN. Maths in docs/MODELS_MATH.md §1.

Notation: pi_i = 1/o_i (implied), B = sum_i pi_i (booksum, >1 with margin).
  proportional : p_i = pi_i / B
  additive     : p_i = pi_i - (B-1)/k                      (can go negative -> NaN row)
  power        : p_i = pi_i^c,  c solves sum pi_i^c = 1     (c > 1 when B > 1)
  shin         : p_i = (sqrt(z^2 + 4(1-z) pi_i^2 / B) - z) / (2(1-z)),  z in [0,1) solves sum p_i = 1
  odds_ratio   : p_i = pi_i / (c + pi_i - c*pi_i),  c solves sum p_i = 1   (constant odds ratio OR=c)
Root-finding is vectorised bisection (monotone in the parameter), 100 iterations -> ~1e-15 tolerance.
"""
from __future__ import annotations

import numpy as np

METHODS = ("proportional", "additive", "power", "shin", "odds_ratio")


def _prep(odds) -> tuple[np.ndarray, np.ndarray]:
    o = np.asarray(odds, dtype=float)
    if o.ndim == 1:
        o = o[None, :]
    valid = np.isfinite(o).all(axis=1) & (o > 1.0).all(axis=1)
    pi = np.where(valid[:, None], 1.0 / np.where(o > 0, o, np.nan), np.nan)
    return pi, valid


def _bisect(f, lo, hi, n_iter=100):
    """Vectorised bisection for an increasing function f(param) -> sum_p - 1 (per row)."""
    lo, hi = lo.copy(), hi.copy()
    for _ in range(n_iter):
        mid = 0.5 * (lo + hi)
        val = f(mid)
        up = val > 0
        hi = np.where(up, mid, hi)
        lo = np.where(up, lo, mid)
    return 0.5 * (lo + hi)


def proportional(odds) -> np.ndarray:
    pi, _ = _prep(odds)
    return pi / pi.sum(axis=1, keepdims=True)


def additive(odds) -> np.ndarray:
    pi, _ = _prep(odds)
    k = pi.shape[1]
    p = pi - (pi.sum(axis=1, keepdims=True) - 1.0) / k
    p[(p <= 0).any(axis=1)] = np.nan
    return p


def power(odds) -> np.ndarray:
    pi, valid = _prep(odds)
    n = pi.shape[0]
    safe = np.where(valid[:, None], pi, 0.5)
    # sum pi^c is decreasing in c (pi<1), so search on g(c) = 1 - sum(pi^c), increasing in c
    c = _bisect(lambda c: 1.0 - (safe ** c[:, None]).sum(axis=1), np.full(n, 0.2), np.full(n, 5.0))
    p = safe ** c[:, None]
    p[~valid] = np.nan
    return p / p.sum(axis=1, keepdims=True)  # remove residual numerical error


def shin(odds, return_z: bool = False):
    pi, valid = _prep(odds)
    n = pi.shape[0]
    safe = np.where(valid[:, None], pi, 0.5)
    B = safe.sum(axis=1, keepdims=True)

    def probs(z):
        z = z[:, None]
        return (np.sqrt(z ** 2 + 4.0 * (1.0 - z) * safe ** 2 / B) - z) / (2.0 * (1.0 - z))

    # sum p(z) is decreasing in z; at z=0 sum = sum(pi)/sqrt(B) = sqrt(B) >= 1 -> root in [0, 1)
    z = _bisect(lambda z: 1.0 - probs(z).sum(axis=1), np.zeros(n), np.full(n, 0.999))
    p = probs(z)
    p[~valid] = np.nan
    p = p / p.sum(axis=1, keepdims=True)
    return (p, np.where(valid, z, np.nan)) if return_z else p


def odds_ratio(odds) -> np.ndarray:
    pi, valid = _prep(odds)
    n = pi.shape[0]
    safe = np.where(valid[:, None], pi, 0.5)

    def probs(c):
        c = c[:, None]
        return safe / (c + safe - c * safe)

    # sum p(c) decreasing in c; c=1 gives sum = B >= 1
    c = _bisect(lambda c: 1.0 - probs(c).sum(axis=1), np.full(n, 0.5), np.full(n, 10.0))
    p = probs(c)
    p[~valid] = np.nan
    return p / p.sum(axis=1, keepdims=True)


def remove_margin(odds, method: str = "shin") -> np.ndarray:
    return {"proportional": proportional, "additive": additive, "power": power,
            "shin": shin, "odds_ratio": odds_ratio}[method](odds)


def booksum(odds) -> np.ndarray:
    pi, _ = _prep(odds)
    return pi.sum(axis=1)
