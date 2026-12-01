import numpy as np
import pandas as pd
from scipy.optimize import approx_fprime

from edgelab.models.dixon_coles import DCParams, DixonColes
from edgelab.models.ordered_logit import OrderedLogit

from .conftest import synthetic_matches


def _sim_dc(seed=0, n_teams=10, seasons=("1011", "1112", "1213")):
    m = synthetic_matches(n_teams=n_teams, seasons=seasons, seed=seed)
    rng = np.random.default_rng(seed)
    att = rng.normal(0, 0.3, n_teams)
    dfn = rng.normal(0, 0.3, n_teams)
    idx = {f"T{i}": i for i in range(n_teams)}
    h = m.home_team.map(idx).to_numpy()
    a = m.away_team.map(idx).to_numpy()
    lam = np.exp(0.15 + 0.25 + att[h] + dfn[a])
    nu = np.exp(0.15 + att[a] + dfn[h])
    m["fthg"] = rng.poisson(lam)
    m["ftag"] = rng.poisson(nu)
    return m, att, dfn


def test_dc_gradient_matches_numeric():
    m, _, _ = _sim_dc(1, 6, ("1011",))
    dc = DixonColes(DCParams(xi=0.002, l2=0.5))
    fit_date = m.match_date.max() + pd.Timedelta(days=1)
    dc.fit(m, fit_date)
    # rebuild the objective at a random point via a second fit's closure is awkward; instead perturb
    # parameters and compare analytic vs numeric gradient through scipy on the private objective.
    import edgelab.models.dixon_coles as mod
    captured = {}
    orig = mod.minimize

    def spy(fun, x0, **kw):
        captured["fun"] = fun
        captured["x0"] = x0
        return orig(fun, x0, **kw)

    mod.minimize = spy
    try:
        DixonColes(DCParams(xi=0.002, l2=0.5)).fit(m, fit_date)
    finally:
        mod.minimize = orig
    f = captured["fun"]
    x = captured["x0"] + np.random.default_rng(0).normal(0, 0.1, captured["x0"].size)
    x[-1] = -0.05
    _, g = f(x)
    num = approx_fprime(x, lambda z: f(z)[0], 1e-6)
    assert np.allclose(g, num, rtol=1e-3, atol=1e-3)


def test_dc_recovers_parameters():
    m, att, dfn = _sim_dc(2, 10, ("1011", "1112", "1213", "1314"))
    dc = DixonColes(DCParams(xi=0.0, l2=0.01, window_days=5000)).fit(m, m.match_date.max() + pd.Timedelta(days=1))
    assert dc.converged_
    est = np.array([dc.att_[dc._ti[f"T{i}"]] for i in range(10)])
    assert np.corrcoef(est, att)[0, 1] > 0.85
    assert abs(dc.home_[0] - 0.25) < 0.1


def test_dc_probabilities_valid():
    m, _, _ = _sim_dc(3, 8, ("1011", "1112"))
    dc = DixonColes().fit(m, m.match_date.max() + pd.Timedelta(days=1))
    p = dc.predict(m.head(20).assign(home_team=["T0"] * 19 + ["NEWTEAM"]))
    assert np.allclose(p[["pH", "pD", "pA"]].sum(axis=1), 1)
    assert np.allclose(p.pO + p.pU, 1)
    assert ((p[["pH", "pD", "pA", "pO"]] > 0) & (p[["pH", "pD", "pA", "pO"]] < 1)).all().all()


def test_ordered_logit_monotone_and_valid():
    rng = np.random.default_rng(0)
    x = rng.normal(0, 1, 5000)
    lat = 0.8 * x + rng.logistic(size=x.size)
    y = np.where(lat > 0.6, "H", np.where(lat > -0.4, "D", "A"))
    ol = OrderedLogit().fit(x[:, None], y)
    P = ol.predict_proba(np.array([[-2.0], [0.0], [2.0]]))
    assert np.allclose(P.sum(axis=1), 1)
    assert P[0, 0] < P[1, 0] < P[2, 0]   # P(home) increases with x
    assert P[0, 2] > P[1, 2] > P[2, 2]


def test_blend_detects_information_and_its_absence():
    from edgelab.models.blend import LogPoolBlend
    rng = np.random.default_rng(5)
    n = 20000
    truth = rng.dirichlet([4, 2.5, 3], n)
    y = np.array([rng.choice(3, p=p) for p in truth])
    noise = lambda s: (lambda z: z / z.sum(axis=1, keepdims=True))(truth * np.exp(rng.normal(0, s, truth.shape)))
    market = noise(0.3)
    informative = noise(0.3)          # independent noisy view of the truth -> adds information
    useless = rng.dirichlet([4, 2.5, 3], n)
    cl = np.repeat(np.arange(n // 10), 10)
    b_inf = LogPoolBlend().fit(market, informative, y, cl)
    b_use = LogPoolBlend().fit(market, useless, y, cl)
    assert b_inf.b / b_inf.b_se > 4
    assert abs(b_use.b / b_use.b_se) < 3
    P = b_inf.predict_proba(market, informative)
    assert np.allclose(P.sum(axis=1), 1)
