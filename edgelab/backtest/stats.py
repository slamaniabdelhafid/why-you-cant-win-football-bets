"""Inference for betting strategies: block bootstrap, White's Reality Check, Hansen's SPA, Holm.

Conventions
-----------
* A strategy's evidence series is its **weekly total** of a per-bet quantity (P/L per unit stake, or fair CLV),
  on a common calendar of matchweeks (0 in weeks with no bets). Mean weekly total > 0  <=>  ROI (CLV) > 0.
  The benchmark is "do not bet" (0), so d_{k,t} is the series itself.
* Matchweeks are the resampling unit (bets in the same week share information shocks). Weeks are resampled
  with the stationary bootstrap of Politis & Romano (1994), mean block length `block` weeks, so residual
  serial dependence across weeks is kept too.
* White (2000) Reality Check: V = max_k sqrt(T)·mean_k, bootstrap V* = max_k sqrt(T)(mean*_k − mean_k).
* Hansen (2005) SPA: studentised, with the "consistent" recentring
  mu_c,k = mean_k · 1{ sqrt(T) mean_k / omega_k >= −sqrt(2 log log T) }; p_l <= p_c <= p_u
  (p_u is the studentised RC). We report p_c as the SPA p-value and p_u as the conservative bound.
H0 (all tests): no strategy in the family has a positive expected weekly total.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests


def weekly_matrix(bets: pd.DataFrame, value: str, key: str = "strategy", week: str = "week",
                  weeks: np.ndarray | None = None) -> pd.DataFrame:
    """T x K matrix of weekly sums of `value` per strategy (0 where a strategy did not bet that week)."""
    m = bets.pivot_table(index=week, columns=key, values=value, aggfunc="sum", fill_value=0.0)
    if weeks is not None:
        m = m.reindex(np.asarray(weeks), fill_value=0.0)
    return m.sort_index()


def stationary_bootstrap_indices(T: int, n_boot: int, block: float, rng: np.random.Generator) -> np.ndarray:
    """(n_boot, T) indices: geometric block lengths with mean `block`, wrapping around (Politis-Romano)."""
    p = 1.0 / block
    idx = np.empty((n_boot, T), dtype=np.int64)
    idx[:, 0] = rng.integers(0, T, n_boot)
    new = rng.random((n_boot, T)) < p
    starts = rng.integers(0, T, (n_boot, T))
    for t in range(1, T):
        idx[:, t] = np.where(new[:, t], starts[:, t], (idx[:, t - 1] + 1) % T)
    return idx


def reality_check_spa(X: np.ndarray | pd.DataFrame, n_boot: int = 2000, block: float = 4.0,
                      seed: int = 0) -> dict:
    """White RC and Hansen SPA p-values for H0: max_k E[X_k] <= 0. X is T x K (weeks x strategies)."""
    names = list(X.columns) if isinstance(X, pd.DataFrame) else list(range(np.shape(X)[1]))
    X = np.asarray(X, float)
    T, K = X.shape
    rng = np.random.default_rng(seed)
    idx = stationary_bootstrap_indices(T, n_boot, block, rng)
    mean = X.mean(0)
    boot_means = np.stack([X[i].mean(0) for i in idx])            # n_boot x K
    rootT = np.sqrt(T)
    omega = np.sqrt(T) * boot_means.std(0, ddof=1)
    omega = np.where(omega > 0, omega, np.inf)
    # White RC (non-studentised, recentred at the sample mean)
    v = max(rootT * mean.max(), 0.0)
    v_star = np.maximum((rootT * (boot_means - mean)).max(1), 0.0)
    p_rc = float((v_star >= v).mean())
    # Hansen SPA (studentised)
    t_obs = max((rootT * mean / omega).max(), 0.0)
    thresh = -np.sqrt(2 * np.log(np.log(T))) if T > 15 else -np.inf
    mu_c = mean * ((rootT * mean / omega) >= thresh)
    mu_l = np.maximum(mean, 0.0)

    def p_for(mu):
        z = rootT * (boot_means - mu) / omega
        return float((np.maximum(z.max(1), 0.0) >= t_obs).mean())

    best = int(np.argmax(rootT * mean / omega))
    return {"T_weeks": T, "K": K, "best": names[best], "best_mean": float(mean[best]),
            "rc_p": p_rc, "spa_p_consistent": p_for(mu_c), "spa_p_lower": p_for(mu_l),
            "spa_p_upper": p_for(mean), "n_boot": n_boot, "block": block}


def holm(pvalues, alpha: float = 0.05) -> np.ndarray:
    return multipletests(np.asarray(pvalues, float), alpha=alpha, method="holm")[1]


def bonferroni_threshold(alpha: float, n_tests: int) -> float:
    return alpha / max(int(n_tests), 1)
