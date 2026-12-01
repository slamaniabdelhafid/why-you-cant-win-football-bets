"""Ordered logit mapping covariates -> 1X2 probabilities (Hvattum & Arntzen 2010).

Ordering A < D < H on the latent home-strength scale eta = x @ beta:
  P(A) = sigma(theta1 - eta),  P(A or D) = sigma(theta2 - eta),  P(H) = 1 - sigma(theta2 - eta)
with theta2 = theta1 + exp(delta) to keep the cutpoints ordered. Optional per-group (league) shifts of
both cutpoints model league-specific home advantage / draw rates. Fitted by maximum likelihood.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

Y_MAP = {"H": 2, "D": 1, "A": 0}


class OrderedLogit:
    def __init__(self, l2: float = 1e-4):
        self.l2 = l2
        self.params_ = None
        self.groups_ = None

    def _unpack(self, w, k, g):
        beta = w[:k]
        t1, dlt = w[k], w[k + 1]
        shifts = np.concatenate([[0.0], w[k + 2:k + 2 + g - 1]]) if g > 1 else np.zeros(1)
        dshift = np.concatenate([[0.0], w[k + 1 + g:k + 1 + 2 * g - 1]]) if g > 1 else np.zeros(1)
        return beta, t1, dlt, shifts, dshift

    def _probs(self, w, X, gi, k, g):
        beta, t1, dlt, shifts, dshift = self._unpack(w, k, g)
        eta = X @ beta
        th1 = t1 + shifts[gi]
        th2 = th1 + np.exp(dlt + dshift[gi])
        pA = expit(th1 - eta)
        pAD = expit(th2 - eta)
        P = np.column_stack([1 - pAD, pAD - pA, pA])  # H, D, A
        return np.clip(P, 1e-12, 1.0)

    def fit(self, X, y_ftr, groups=None):
        X = np.atleast_2d(np.asarray(X, float))
        if X.shape[0] == 1 and len(y_ftr) != 1:
            X = X.T
        y = np.array([{"H": 0, "D": 1, "A": 2}[v] for v in y_ftr])  # column index in (H, D, A)
        if groups is None:
            groups = np.zeros(len(y), dtype=object)
        self.groups_ = list(dict.fromkeys(groups))
        gi = np.array([self.groups_.index(v) for v in groups])
        k, g = X.shape[1], len(self.groups_)
        self._mu, self._sd = X.mean(axis=0), X.std(axis=0) + 1e-12
        Xs = (X - self._mu) / self._sd
        w0 = np.zeros(k + 2 + 2 * (g - 1))
        w0[k] = -1.0

        def nll(w):
            P = self._probs(w, Xs, gi, k, g)
            return -np.log(P[np.arange(len(y)), y]).sum() + self.l2 * (w[:k] ** 2).sum() + \
                1e-3 * (w[k + 2:] ** 2).sum()

        res = minimize(nll, w0, method="L-BFGS-B")
        self.params_, self.k_, self.g_ = res.x, k, g
        self.converged_ = bool(res.success)
        return self

    def predict_proba(self, X, groups=None) -> np.ndarray:
        X = np.atleast_2d(np.asarray(X, float))
        if X.shape[1] != self.k_:
            X = X.T
        Xs = (X - self._mu) / self._sd
        if groups is None:
            gi = np.zeros(len(Xs), dtype=int)
        else:  # unseen group -> base group 0
            gi = np.array([self.groups_.index(v) if v in self.groups_ else 0 for v in groups])
        return self._probs(self.params_, Xs, gi, self.k_, self.g_)
