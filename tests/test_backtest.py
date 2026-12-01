"""Backtester, multiple-testing statistics and the holdout guard (which must not be bypassable)."""
import hashlib

import numpy as np
import pandas as pd
import pytest
import yaml

from edgelab.backtest.engine import (StakeRule, add_returns, bankroll_path, monte_carlo, stake_rules, summarise,
                                     validate_bets)
from edgelab.backtest.stats import reality_check_spa, stationary_bootstrap_indices, weekly_matrix
from edgelab.data import access
from edgelab.data.access import HoldoutLockedError, assert_evaluable, holdout_unlocked, load_matches


def bets(n=200, season="2122", price=2.0, p_win=0.5, seed=0, book="bet365"):
    rng = np.random.default_rng(seed)
    dates = pd.Timestamp("2021-08-14") + pd.to_timedelta(np.arange(n) // 5 * 7, unit="D")
    return pd.DataFrame({
        "strategy": "s", "match_id": np.arange(n), "league": "E0", "season": season, "match_date": dates,
        "week": dates.isocalendar().week.to_numpy().astype(int) + 100 * dates.year.to_numpy(), "market": "1X2",
        "selection": "H", "price": price, "price_book": book, "price_type": "pre_closing",
        "price_label": "bet365_pre", "p_close": 1 / price, "close_source": "pinnacle_closing",
        "win": (rng.random(n) < p_win).astype(float)})


# ------------------------------------------------------------------ holdout guard
def test_holdout_scope_locked_by_default():
    assert holdout_unlocked() is False
    with pytest.raises(HoldoutLockedError):
        load_matches(None, "holdout")


@pytest.mark.parametrize("season", ["2425", "2526"])
def test_evaluation_gate_refuses_holdout(season):
    df = pd.DataFrame({"season": [season]})
    with pytest.raises(HoldoutLockedError):
        assert_evaluable(df)
    with pytest.raises(HoldoutLockedError):          # asking for it explicitly is not enough while locked
        assert_evaluable(df, allow_holdout=True)


def test_evaluation_gate_refuses_live_and_accepts_dev():
    with pytest.raises(HoldoutLockedError):
        assert_evaluable(pd.DataFrame({"season": ["2627"]}), allow_holdout=True)
    assert_evaluable(pd.DataFrame({"season": ["2324", "1213"]}))


def test_backtester_refuses_holdout_bets():
    for allow in (False, True):
        with pytest.raises(HoldoutLockedError):
            validate_bets(bets(season="2425"), allow_holdout=allow)
    validate_bets(bets(season="2324"))


def test_unlock_requires_enabled_flag_and_exact_prereg_hash(tmp_path):
    doc = tmp_path / "docs" / "PREREGISTRATION.md"
    doc.parent.mkdir()
    doc.write_text("pre-registration v1", encoding="utf-8")
    h = hashlib.sha256(doc.read_bytes()).hexdigest()
    cfg = tmp_path / "holdout.yaml"

    def write(enabled, sha):
        cfg.write_text(yaml.safe_dump({"holdout_seasons": ["2425", "2526"], "holdout_unlock": {
            "enabled": enabled, "prereg_file": "docs/PREREGISTRATION.md", "prereg_sha256": sha}}), encoding="utf-8")

    write(False, h)
    assert holdout_unlocked(cfg, tmp_path) is False
    write(True, "")
    assert holdout_unlocked(cfg, tmp_path) is False
    write(True, "0" * 64)
    assert holdout_unlocked(cfg, tmp_path) is False
    write("true", h)                                  # a string is not the boolean True
    assert holdout_unlocked(cfg, tmp_path) is False
    write(True, h)
    assert holdout_unlocked(cfg, tmp_path) is True
    doc.write_text("pre-registration v1 (edited after unlock)", encoding="utf-8")
    assert holdout_unlocked(cfg, tmp_path) is False   # editing the pre-registration re-locks


def test_unlock_is_read_from_disk_not_cached(monkeypatch):
    calls = []
    real = access.holdout_unlocked
    monkeypatch.setattr(access, "holdout_unlocked", lambda *a, **k: calls.append(1) or real(*a, **k))
    for _ in range(2):
        with pytest.raises(HoldoutLockedError):
            assert_evaluable(pd.DataFrame({"season": ["2425"]}), allow_holdout=True)
    assert len(calls) == 2


def test_real_config_unlock_disabled():
    cfg = yaml.safe_load(open(access.CONFIG_DIR / "holdout.yaml", encoding="utf-8"))
    assert cfg["holdout_seasons"] == ["2425", "2526"]
    assert cfg["holdout_unlock"]["enabled"] is False


# ------------------------------------------------------------------ engine
def test_validate_rejects_bad_tables():
    b = bets()
    with pytest.raises(ValueError):
        validate_bets(b.drop(columns=["price_label"]))
    with pytest.raises(ValueError):
        validate_bets(b.assign(price=1.0))
    with pytest.raises(ValueError):
        validate_bets(b.assign(price_type="live"))
    with pytest.raises(ValueError):
        validate_bets(b.assign(win=np.nan))


def test_returns_and_exchange_commission():
    b = add_returns(bets(4, price=3.0).assign(win=[1, 0, 1, 0]), commission=0.05)
    assert np.allclose(b.pl, [2, -1, 2, -1])
    e = add_returns(bets(2, price=3.0, book="betfair_exchange").assign(win=[1, 0]), commission=0.05)
    assert np.allclose(e.pl, [1.9, -1]) and np.allclose(e.net_price, 2.9)
    assert np.allclose(e.fair_clv, 2.9 / 3 - 1)


def test_stake_rules_are_constant_and_match_config():
    r = {x.name: x.stake for x in stake_rules(30)}
    assert r == {"fixed_5": 5.0, "flat_1pct": 0.3, "flat_2pct": 0.6}


def test_bankroll_path_never_escalates_and_stops_at_ruin():
    p = bankroll_path(np.array([-1.0] * 10), 5.0, 30.0)
    assert p["ruined"] and p["ruined_at_bet"] == 6 and p["final"] == 0.0
    steps = np.diff(bankroll_path(np.array([-1, -1, 1, -1, 1.0]), 5.0, 30.0)["path"])
    assert set(np.abs(steps)) == {5.0}                # same stake after losses and wins
    q = bankroll_path(np.array([1.0, -1.0, -1.0]), 5.0, 30.0)
    assert q["max_dd"] == 10.0 and np.isclose(q["max_dd_pct"], 10 / 35)


def test_monte_carlo_fair_market_has_zero_drift_and_bounded_ruin():
    b = add_returns(bets(400, price=2.0, p_win=0.5))
    r = monte_carlo(b, StakeRule("flat", 0.3), 400, 4000, "market", 30.0, seed=1)
    assert r["risk_of_ruin"] == 0.0 and abs(r["final_median"] - 30.0) < 1.0
    hi = monte_carlo(b, StakeRule("fixed_5", 5.0), 400, 4000, "market", 30.0, seed=1)
    assert 0.5 < hi["risk_of_ruin"] < 1.0             # a fair game at 17% stakes is very likely to ruin


def test_summarise_ci_contains_truth():
    b = add_returns(bets(3000, price=2.0, p_win=0.55, seed=3))
    s = summarise(b, n_boot=500)
    assert s["roi_lo"] < 0.10 < s["roi_hi"] and s["clv"] == pytest.approx(0.0)


# ------------------------------------------------------------------ multiple testing
def test_weekly_matrix_fills_zero_weeks():
    b = pd.DataFrame({"strategy": ["a", "a", "b"], "week": [1, 1, 3], "pl": [1.0, -1.0, 2.0]})
    m = weekly_matrix(b, "pl", weeks=np.array([1, 2, 3]))
    assert m.loc[2].tolist() == [0.0, 0.0] and m.loc[1, "a"] == 0.0 and m.loc[3, "b"] == 2.0


def test_stationary_bootstrap_shape_and_range():
    idx = stationary_bootstrap_indices(50, 20, 4.0, np.random.default_rng(0))
    assert idx.shape == (20, 50) and idx.min() >= 0 and idx.max() < 50


def test_spa_size_under_null():
    # least-favourable null (all means 0): rejection rate at 5% should be near 5% (simulation: RC 2.5%, SPA 6.5%)
    rej_rc = rej_spa = 0
    n = 60
    for s in range(n):
        X = np.random.default_rng(1000 + s).normal(0, 1, (200, 20))
        r = reality_check_spa(X, n_boot=300, seed=s)
        rej_rc += r["rc_p"] < 0.05
        rej_spa += r["spa_p_consistent"] < 0.05
    assert rej_rc / n <= 0.12 and rej_spa / n <= 0.15


def test_spa_detects_signal():
    null = np.random.default_rng(5).normal(0, 1, (300, 40))
    sig = null.copy()
    sig[:, 7] += 0.4
    r1 = reality_check_spa(sig, n_boot=1000, seed=1)
    assert r1["spa_p_consistent"] < 0.01 and r1["best"] == 7
    assert r1["spa_p_lower"] <= r1["spa_p_consistent"] <= r1["spa_p_upper"]
