"""Proper scoring rules and calibration diagnostics (per-match arrays so tests can be paired).

Probabilities P: (n, K) with columns in outcome order (1X2: H, D, A; OU: O, U). Outcomes y: int index.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

EPS = 1e-15
OUTCOMES = {"1X2": ["H", "D", "A"], "OU25": ["O", "U"]}


def outcome_index(df: pd.DataFrame, market: str) -> np.ndarray:
    if market == "1X2":
        return df["ftr"].map({"H": 0, "D": 1, "A": 2}).to_numpy()
    if market == "OU25":
        return np.where((df["fthg"] + df["ftag"]) > 2.5, 0, 1)
    raise ValueError(market)


def one_hot(y: np.ndarray, k: int) -> np.ndarray:
    o = np.zeros((len(y), k))
    o[np.arange(len(y)), y] = 1.0
    return o


def log_loss(P: np.ndarray, y: np.ndarray) -> np.ndarray:
    return -np.log(np.clip(P[np.arange(len(y)), y], EPS, 1.0))


def brier(P: np.ndarray, y: np.ndarray) -> np.ndarray:
    return ((P - one_hot(y, P.shape[1])) ** 2).sum(axis=1)


def rps(P: np.ndarray, y: np.ndarray) -> np.ndarray:
    k = P.shape[1]
    if k < 3:
        return brier(P, y) / 2.0  # for binary RPS == Brier/2 (one cumulative threshold)
    cp = np.cumsum(P, axis=1)[:, :-1]
    co = np.cumsum(one_hot(y, k), axis=1)[:, :-1]
    return ((cp - co) ** 2).sum(axis=1) / (k - 1)


def score_all(P: np.ndarray, y: np.ndarray) -> dict[str, float]:
    return {"n": int(len(y)), "log_loss": float(log_loss(P, y).mean()), "brier": float(brier(P, y).mean()),
            "rps": float(rps(P, y).mean()), "accuracy": float((P.argmax(axis=1) == y).mean())}


def reliability_table(P: np.ndarray, y: np.ndarray, n_bins: int = 10, labels=None) -> pd.DataFrame:
    """One-vs-rest reliability per outcome with equal-width bins."""
    k = P.shape[1]
    labels = labels or [str(i) for i in range(k)]
    O = one_hot(y, k)
    rows = []
    edges = np.linspace(0, 1, n_bins + 1)
    for j in range(k):
        b = np.clip(np.digitize(P[:, j], edges) - 1, 0, n_bins - 1)
        for i in range(n_bins):
            m = b == i
            if m.sum() == 0:
                continue
            rows.append({"outcome": labels[j], "bin": i, "n": int(m.sum()), "mean_pred": P[m, j].mean(),
                         "obs_freq": O[m, j].mean(),
                         "se": np.sqrt(max(P[m, j].mean() * (1 - P[m, j].mean()), 1e-12) / m.sum())})
    return pd.DataFrame(rows)


def ece(P: np.ndarray, y: np.ndarray, n_bins: int = 10) -> float:
    t = reliability_table(P, y, n_bins)
    return float((t.n * (t.mean_pred - t.obs_freq).abs()).sum() / t.n.sum())


def calibration_slope(P: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """Pooled one-vs-rest logistic recalibration: logit(obs) = a + b*logit(p). Perfect: a=0, b=1."""
    import statsmodels.api as sm
    k = P.shape[1]
    p = np.clip(P.reshape(-1), 1e-6, 1 - 1e-6)
    o = one_hot(y, k).reshape(-1)
    x = np.log(p / (1 - p))
    if k == 2:  # outcomes are complementary; use the first column only
        p, o = np.clip(P[:, 0], 1e-6, 1 - 1e-6), one_hot(y, 2)[:, 0]
        x = np.log(p / (1 - p))
    res = sm.GLM(o, sm.add_constant(x), family=sm.families.Binomial()).fit()
    return float(res.params[0]), float(res.params[1])
