"""Dixon-Coles (1997) goals model with time-decay weighting, fitted by penalised maximum likelihood.

Model for match i (home h, away a, league g):
  log lambda_i = mu_g + home_g + att_h + def_a        (home goals ~ Poisson(lambda))
  log nu_i     = mu_g          + att_a + def_h        (away goals ~ Poisson(nu))
  P(x, y) = tau(x, y; lambda, nu, rho) * Pois(x; lambda) * Pois(y; nu)
  tau(0,0) = 1 - lambda*nu*rho, tau(0,1) = 1 + lambda*rho, tau(1,0) = 1 + nu*rho, tau(1,1) = 1 - rho, else 1.
Objective: sum_i w_i * log P(x_i, y_i) - l2 * sum_teams (att^2 + def^2),  w_i = exp(-xi * days_before_fit).
(`def` = defensive weakness: higher concedes more.) The ridge term identifies the team effects and
shrinks teams with little data toward league average. Derivations: docs/MODELS_MATH.md §3.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import poisson

MAX_GOALS = 10


@dataclass(frozen=True)
class DCParams:
    xi: float = 0.0019          # per day (Dixon & Coles' 0.0065 per half-week ~= 0.0019 per day)
    l2: float = 1.0
    window_days: int = 1460
    rho_bounds: tuple = (-0.25, 0.25)


class DixonColes:
    def __init__(self, params: DCParams | None = None):
        self.p = params or DCParams()
        self.teams_: list[str] = []
        self.leagues_: list[str] = []
        self.w_ = None

    # ---------------------------------------------------------------- fitting
    def _split(self, w, nt, ng):
        att, dfn = w[:nt], w[nt:2 * nt]
        mu, home = w[2 * nt:2 * nt + ng], w[2 * nt + ng:2 * nt + 2 * ng]
        rho = w[-1]
        return att, dfn, mu, home, rho

    def fit(self, df: pd.DataFrame, fit_date, warm: "DixonColes | None" = None) -> "DixonColes":
        p = self.p
        d = df[(df.match_date < fit_date) & (df.match_date >= fit_date - pd.Timedelta(days=p.window_days))]
        d = d[d.fthg.notna() & d.ftag.notna()]
        self.teams_ = sorted(set(d.home_team) | set(d.away_team))
        self.leagues_ = sorted(set(d.league))
        ti = {t: i for i, t in enumerate(self.teams_)}
        gi = {g: i for i, g in enumerate(self.leagues_)}
        h = d.home_team.map(ti).to_numpy()
        a = d.away_team.map(ti).to_numpy()
        g = d.league.map(gi).to_numpy()
        x = d.fthg.to_numpy(float)
        y = d.ftag.to_numpy(float)
        days = (fit_date - d.match_date).dt.days.to_numpy(float)
        wt = np.exp(-p.xi * days)
        nt, ng = len(self.teams_), len(self.leagues_)
        self.n_train_ = len(d)
        self.eff_n_ = float(wt.sum())

        m00 = (x == 0) & (y == 0)
        m01 = (x == 0) & (y == 1)
        m10 = (x == 1) & (y == 0)
        m11 = (x == 1) & (y == 1)

        def obj(w):
            att, dfn, mu, home, rho = self._split(w, nt, ng)
            ll_ = mu[g] + home[g] + att[h] + dfn[a]
            ln_ = mu[g] + att[a] + dfn[h]
            lam, nu = np.exp(ll_), np.exp(ln_)
            tau = np.ones_like(lam)
            tau[m00] = 1 - lam[m00] * nu[m00] * rho
            tau[m01] = 1 + lam[m01] * rho
            tau[m10] = 1 + nu[m10] * rho
            tau[m11] = 1 - rho
            tau = np.maximum(tau, 1e-10)
            ll = wt * (np.log(tau) + x * ll_ - lam + y * ln_ - nu)
            f = -ll.sum() + p.l2 * (att @ att + dfn @ dfn)
            # gradient
            A = np.zeros_like(lam)
            B = np.zeros_like(lam)
            C = np.zeros_like(lam)
            A[m00] = -lam[m00] * nu[m00] * rho / tau[m00]
            B[m00] = A[m00]
            C[m00] = -lam[m00] * nu[m00] / tau[m00]
            A[m01] = lam[m01] * rho / tau[m01]
            C[m01] = lam[m01] / tau[m01]
            B[m10] = nu[m10] * rho / tau[m10]
            C[m10] = nu[m10] / tau[m10]
            C[m11] = -1.0 / tau[m11]
            gl = wt * (x - lam + A)
            gn = wt * (y - nu + B)
            g_att = np.bincount(h, gl, nt) + np.bincount(a, gn, nt)
            g_def = np.bincount(a, gl, nt) + np.bincount(h, gn, nt)
            g_mu = np.bincount(g, gl + gn, ng)
            g_home = np.bincount(g, gl, ng)
            g_rho = (wt * C).sum()
            grad = -np.concatenate([g_att, g_def, g_mu, g_home, [g_rho]])
            grad[:nt] += 2 * p.l2 * att
            grad[nt:2 * nt] += 2 * p.l2 * dfn
            return f, grad

        w0 = np.zeros(2 * nt + 2 * ng + 1)
        w0[2 * nt:2 * nt + ng] = np.log(1.3)
        w0[2 * nt + ng:2 * nt + 2 * ng] = 0.25
        if warm is not None and warm.w_ is not None:
            wa, wd, wm, wh, wr = warm._split(warm.w_, len(warm.teams_), len(warm.leagues_))
            for t, i in ti.items():
                if t in warm.teams_:
                    j = warm.teams_.index(t)
                    w0[i], w0[nt + i] = wa[j], wd[j]
            for lg, i in gi.items():
                if lg in warm.leagues_:
                    j = warm.leagues_.index(lg)
                    w0[2 * nt + i], w0[2 * nt + ng + i] = wm[j], wh[j]
            w0[-1] = wr
        bounds = [(None, None)] * (len(w0) - 1) + [self.p.rho_bounds]
        res = minimize(obj, w0, jac=True, method="L-BFGS-B", bounds=bounds,
                       options={"maxiter": 500, "gtol": 1e-6})
        self.w_ = res.x
        self.converged_ = bool(res.success)
        self.nit_ = int(res.nit)
        self._ti, self._gi = ti, gi
        att, dfn, mu, home, rho = self._split(self.w_, nt, ng)
        self.att_, self.def_, self.mu_, self.home_, self.rho_ = att, dfn, mu, home, rho
        # prior for teams absent from the training window (promoted): mean of 3 weakest
        self.new_att_ = float(np.sort(att)[:3].mean()) if nt >= 3 else 0.0
        self.new_def_ = float(np.sort(dfn)[-3:].mean()) if nt >= 3 else 0.0
        return self

    # ---------------------------------------------------------------- prediction
    def rates(self, home: np.ndarray, away: np.ndarray, league: np.ndarray):
        ah = np.array([self.att_[self._ti[t]] if t in self._ti else self.new_att_ for t in home])
        dh = np.array([self.def_[self._ti[t]] if t in self._ti else self.new_def_ for t in home])
        aa = np.array([self.att_[self._ti[t]] if t in self._ti else self.new_att_ for t in away])
        da = np.array([self.def_[self._ti[t]] if t in self._ti else self.new_def_ for t in away])
        gi = np.array([self._gi.get(g, 0) for g in league])
        lam = np.exp(self.mu_[gi] + self.home_[gi] + ah + da)
        nu = np.exp(self.mu_[gi] + aa + dh)
        return lam, nu

    @staticmethod
    def score_matrix(lam, nu, rho):
        k = np.arange(MAX_GOALS + 1)
        ph = poisson.pmf(k[None, :], lam[:, None])
        pa = poisson.pmf(k[None, :], nu[:, None])
        M = ph[:, :, None] * pa[:, None, :]
        M[:, 0, 0] *= 1 - lam * nu * rho
        M[:, 0, 1] *= 1 + lam * rho
        M[:, 1, 0] *= 1 + nu * rho
        M[:, 1, 1] *= 1 - rho
        M = np.clip(M, 0, None)
        return M / M.sum(axis=(1, 2), keepdims=True)

    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        lam, nu = self.rates(df.home_team.to_numpy(), df.away_team.to_numpy(), df.league.to_numpy())
        M = self.score_matrix(lam, nu, self.rho_)
        i, j = np.meshgrid(np.arange(MAX_GOALS + 1), np.arange(MAX_GOALS + 1), indexing="ij")
        pH = (M * (i > j)).sum(axis=(1, 2))
        pD = (M * (i == j)).sum(axis=(1, 2))
        pA = (M * (i < j)).sum(axis=(1, 2))
        pO = (M * ((i + j) > 2.5)).sum(axis=(1, 2))
        return pd.DataFrame({"match_id": df.match_id.values, "pH": pH, "pD": pD, "pA": pA,
                             "pO": pO, "pU": 1 - pO, "lam": lam, "nu": nu})


def fit_segments(dates: pd.Series) -> pd.Series:
    """Refit schedule: two segments per ISO week (Mon-Thu, Fri-Sun). Key per match date."""
    d = pd.to_datetime(dates)
    iso = d.dt.isocalendar()
    return iso.year.astype(int) * 1000 + iso.week.astype(int) * 10 + (d.dt.weekday >= 4).astype(int)


def walk_forward_dc(matches: pd.DataFrame, target_seasons: list[str], params: DCParams,
                    log_every: int = 0) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Out-of-sample DC predictions for target seasons, refitting per segment, per pool."""
    preds, diags = [], []
    for pool, pm in matches.groupby("pool"):
        pm = pm.sort_values("match_date")
        tgt = pm[pm.season.isin(target_seasons)]
        model = None
        for seg, sm in tgt.groupby(fit_segments(tgt.match_date), sort=True):
            fit_date = sm.match_date.min()
            model = DixonColes(params).fit(pm, fit_date, warm=model)
            preds.append(model.predict(sm))
            diags.append({"pool": pool, "fit_date": fit_date, "n_train": model.n_train_, "eff_n": model.eff_n_,
                          "converged": model.converged_, "nit": model.nit_, "rho": model.rho_,
                          "home": float(np.mean(model.home_)), "mu": float(np.mean(model.mu_))})
    return pd.concat(preds, ignore_index=True), pd.DataFrame(diags)
