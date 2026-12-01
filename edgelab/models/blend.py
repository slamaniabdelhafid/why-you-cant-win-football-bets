"""Logarithmic-pooling blend of market and model probabilities (the "information test").

For outcome k of K:  p_k ∝ exp( c_k + a * log m_k + b * log q_k ),  c_0 = 0,
m = market (devigged) probabilities, q = model probabilities. This is a conditional logit with
per-outcome features z_k = [e_k (k>=1), log m_k, log q_k]. If the model carries information beyond
the market, b > 0 and the blend beats the market out of sample. With b fixed at 0 the same family
is a pure recalibration of the market, which is the fair benchmark for "did the model add anything".

Fitted by maximum likelihood (Newton with analytic gradient/Hessian). Cluster-robust (sandwich)
covariance with matchweek clusters gives a z-test for b.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


class LogPoolBlend:
    def __init__(self, use_model: bool = True, l2: float = 1e-6):
        self.use_model = use_model
        self.l2 = l2

    def _Z(self, M, Q):
        n, K = M.shape
        feats = [np.broadcast_to(np.eye(K)[None, :, 1:], (n, K, K - 1))]
        feats.append(np.log(np.clip(M, 1e-12, 1))[:, :, None])
        if self.use_model:
            feats.append(np.log(np.clip(Q, 1e-12, 1))[:, :, None])
        return np.concatenate(feats, axis=2)  # (n, K, d)

    @staticmethod
    def _probs(Z, th):
        u = Z @ th
        u -= u.max(axis=1, keepdims=True)
        e = np.exp(u)
        return e / e.sum(axis=1, keepdims=True)

    def fit(self, M, Q, y, clusters=None, max_iter=50):
        Z = self._Z(np.asarray(M, float), None if Q is None else np.asarray(Q, float))
        n, K, d = Z.shape
        th = np.zeros(d)
        th[K - 1] = 1.0  # a = 1 (start at market)
        idx = np.arange(n)
        for _ in range(max_iter):
            P = self._probs(Z, th)
            zbar = (P[:, :, None] * Z).sum(axis=1)               # (n, d)
            S = Z[idx, y] - zbar                                 # per-obs score
            g = S.sum(axis=0) - 2 * self.l2 * th
            ZZ = np.einsum("nk,nki,nkj->ij", P, Z, Z)
            H = -(ZZ - zbar.T @ zbar) - 2 * self.l2 * np.eye(d)
            step = np.linalg.solve(H, g)
            th = th - step
            if np.abs(step).max() < 1e-9:
                break
        self.theta_ = th
        P = self._probs(Z, th)
        zbar = (P[:, :, None] * Z).sum(axis=1)
        S = Z[idx, y] - zbar
        ZZ = np.einsum("nk,nki,nkj->ij", P, Z, Z)
        Hinv = np.linalg.inv(ZZ - zbar.T @ zbar)
        if clusters is None:
            meat = S.T @ S
        else:
            Sg = pd.DataFrame(S).groupby(np.asarray(clusters)).sum().to_numpy()
            meat = Sg.T @ Sg
        self.cov_ = Hinv @ meat @ Hinv
        self.se_ = np.sqrt(np.diag(self.cov_))
        self.K_ = K
        return self

    @property
    def a(self):
        return self.theta_[self.K_ - 1]

    @property
    def b(self):
        return self.theta_[self.K_] if self.use_model else 0.0

    @property
    def b_se(self):
        return self.se_[self.K_] if self.use_model else np.nan

    def predict_proba(self, M, Q=None):
        return self._probs(self._Z(np.asarray(M, float), None if Q is None else np.asarray(Q, float)), self.theta_)
