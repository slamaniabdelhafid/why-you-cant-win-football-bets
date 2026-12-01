"""Leakage tests: features for a match must depend only on matches on strictly earlier dates.

Two independent checks:
  1. Perturbation: scramble every result/stat on or after date D; features of matches on D must not change.
  2. Truncation: recompute features from (matches before D) + (target with its result blanked) and
     assert they're identical to the full-history features.
Both run on synthetic data and on random real development matches.
"""
import numpy as np
import pandas as pd
import pytest

from edgelab.data.access import load_matches
from edgelab.features.build import build_features
from edgelab.features.form import season_team_counts

from .conftest import synthetic_matches

RESULT_COLS = ["fthg", "ftag", "hs", "as", "hst", "ast"]


def _feature_cols(f: pd.DataFrame) -> list[str]:
    skip = {"match_id", "league", "season", "match_date", "home_team", "away_team", "feature_version"}
    return [c for c in f.columns if c not in skip]


def _assert_same(a: pd.DataFrame, b: pd.DataFrame, ids) -> None:
    cols = _feature_cols(a)
    x = a.set_index("match_id").loc[ids, cols].astype(float)
    y = b.set_index("match_id").loc[ids, cols].astype(float)
    diff = ~np.isclose(x.values, y.values, rtol=0, atol=1e-9, equal_nan=True)
    if diff.any():
        r, c = np.argwhere(diff)[0]
        raise AssertionError(f"leak in feature {cols[c]} for match {ids[r]}: {x.values[r, c]} vs {y.values[r, c]}")


def _perturb_from(m: pd.DataFrame, date, rng) -> pd.DataFrame:
    p = m.copy()
    mask = p.match_date >= date
    for c in RESULT_COLS:
        if c in p:
            p.loc[mask, c] = rng.integers(0, 9, mask.sum())
    return p


def _truncate_to(m: pd.DataFrame, target_id) -> pd.DataFrame:
    t = m[m.match_id == target_id].copy()
    d = t.match_date.iloc[0]
    for c in RESULT_COLS:
        if c in t:
            t[c] = np.nan
    return pd.concat([m[m.match_date < d], t], ignore_index=True)


def test_leakage_synthetic_perturbation():
    m = synthetic_matches(n_teams=8, seasons=("1011", "1112", "1213"), seed=1)
    tc = season_team_counts(m)
    full = build_features(m, team_counts=tc)
    rng = np.random.default_rng(0)
    for date in rng.choice(m.match_date.unique(), 5, replace=False):
        pert = build_features(_perturb_from(m, date, rng), team_counts=tc)
        ids = m.loc[m.match_date == date, "match_id"].tolist()
        _assert_same(full, pert, ids)


def test_leakage_synthetic_truncation():
    m = synthetic_matches(n_teams=8, seasons=("1011", "1112"), seed=2)
    tc = season_team_counts(m)
    full = build_features(m, team_counts=tc)
    for tid in np.random.default_rng(3).choice(m.match_id, 8, replace=False):
        trunc = build_features(_truncate_to(m, tid), team_counts=tc)
        _assert_same(full, trunc, [tid])


def test_perturbation_detects_a_leak():
    """Sanity check of the test itself: a deliberately leaky feature must be caught."""
    m = synthetic_matches(n_teams=6, seasons=("1011",), seed=4)
    tc = season_team_counts(m)

    def leaky(mm):
        f = build_features(mm, team_counts=tc)
        return f.assign(h_gf_l5=f.match_id.map(mm.set_index("match_id").fthg))  # uses own result

    date = sorted(m.match_date.unique())[5]
    ids = m.loc[m.match_date == date, "match_id"].tolist()
    with pytest.raises(AssertionError):
        _assert_same(leaky(m), leaky(_perturb_from(m, date, np.random.default_rng(1))), ids)


@pytest.mark.slow
def test_leakage_real_random_matches(real_con):
    """Random development matches from the real DB, one pool at a time (pools are independent)."""
    all_matches = load_matches(real_con, "development")
    rng = np.random.default_rng(20261130)
    for pool in ("ENG", "ITA"):
        m = all_matches[all_matches.pool == pool].reset_index(drop=True)
        tc = season_team_counts(m)
        full = build_features(m, team_counts=tc)
        for tid in rng.choice(m.match_id, 4, replace=False):
            _assert_same(full, build_features(_truncate_to(m, tid), team_counts=tc), [tid])
        date = rng.choice(m.match_date.unique())
        pert = build_features(_perturb_from(m, date, rng), team_counts=tc)
        _assert_same(full, pert, m.loc[m.match_date == date, "match_id"].tolist())


def test_leakage_pi_and_tuned_elo_perturbation():
    from edgelab.features.elo import EloParams, compute_elo
    from edgelab.features.pi import PiParams, compute_pi
    m = synthetic_matches(n_teams=8, seasons=("1011", "1112", "1213"), seed=7)
    rng = np.random.default_rng(8)
    for fn in (lambda d: compute_pi(d, PiParams(lam=0.035, gamma=0.9, season_regression=0.1)),
               lambda d: compute_elo(d, EloParams(k=10, home_adv=20, gd_lambda=0.75, season_regression=0.0))):
        full = fn(m).set_index("match_id")
        for date in rng.choice(m.match_date.unique(), 4, replace=False):
            pert = fn(_perturb_from(m, date, rng)).set_index("match_id")
            ids = m.loc[m.match_date == date, "match_id"]
            assert np.allclose(full.loc[ids].to_numpy(float), pert.loc[ids].to_numpy(float), equal_nan=True)


def test_leakage_dixon_coles_walk_forward():
    from edgelab.models.dixon_coles import DCParams, walk_forward_dc
    m = synthetic_matches(n_teams=8, seasons=("1011", "1112"), seed=9)
    rng = np.random.default_rng(10)
    p = DCParams(xi=0.002, l2=1.0)
    full, _ = walk_forward_dc(m, ["1112"], p)
    full = full.set_index("match_id")
    dates = sorted(m[m.season == "1112"].match_date.unique())
    for date in rng.choice(dates[2:], 3, replace=False):
        pert, _ = walk_forward_dc(_perturb_from(m, date, rng), ["1112"], p)
        ids = m.loc[m.match_date == date, "match_id"]
        a = full.loc[ids, ["pH", "pD", "pA", "pO"]].to_numpy()
        b = pert.set_index("match_id").loc[ids, ["pH", "pD", "pA", "pO"]].to_numpy()
        assert np.allclose(a, b, atol=1e-6)
