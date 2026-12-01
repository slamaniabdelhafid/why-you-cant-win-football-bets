"""Paired comparison of two forecasters on the same matches.

d_i = loss_model_i - loss_benchmark_i  (negative = model better).
Matches in the same matchweek share shocks (and the same market information flow), so inference
treats matchweek clusters as the unit:
  * cluster (block) bootstrap CI of mean(d): resample whole matchweeks with replacement;
  * Diebold-Mariano-style statistic with cluster-robust variance:
        t = mean(d) / sqrt( sum_g (sum_{i in g} (d_i - mean d))^2 ) * n
    compared with Student-t(G-1) (G = number of clusters; HLN-style small-sample caution).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def matchweek(dates: pd.Series) -> np.ndarray:
    d = pd.to_datetime(dates)
    iso = d.dt.isocalendar()
    return (iso.year.astype(int) * 100 + iso.week.astype(int)).to_numpy()


def cluster_dm(d: np.ndarray, clusters: np.ndarray) -> dict:
    d = np.asarray(d, float)
    n = len(d)
    mean = d.mean()
    s = pd.Series(d - mean).groupby(clusters).sum().to_numpy()
    G = len(s)
    var = (s ** 2).sum() / n ** 2 * G / max(G - 1, 1)  # small-sample cluster correction
    se = np.sqrt(var)
    t = mean / se if se > 0 else np.nan
    p = 2 * stats.t.sf(abs(t), df=max(G - 1, 1))
    return {"mean_diff": mean, "se": se, "t": t, "p_value": p, "n": n, "clusters": G}


def cluster_bootstrap_ci(d: np.ndarray, clusters: np.ndarray, n_boot: int = 2000, seed: int = 0,
                         alpha: float = 0.05) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    g = pd.Series(np.asarray(d, float)).groupby(clusters)
    sums, counts = g.sum().to_numpy(), g.count().to_numpy()
    G = len(sums)
    idx = rng.integers(0, G, size=(n_boot, G))
    boot = sums[idx].sum(axis=1) / counts[idx].sum(axis=1)
    return float(np.quantile(boot, alpha / 2)), float(np.quantile(boot, 1 - alpha / 2))


def paired_compare(loss_model: np.ndarray, loss_bench: np.ndarray, clusters: np.ndarray,
                   n_boot: int = 2000, seed: int = 0) -> dict:
    d = np.asarray(loss_model) - np.asarray(loss_bench)
    out = cluster_dm(d, clusters)
    out["ci_low"], out["ci_high"] = cluster_bootstrap_ci(d, clusters, n_boot, seed)
    return out
