"""Backtesting engine (also used by the paper-trading engine in Phase 5).

A *bet table* has one row per bet with the columns in BET_COLUMNS. Every bet records the price used, which
bookmaker/aggregate it came from (`price_book`), whether it is a pre-closing or closing price
(`price_type`), and a human label (`price_label`, e.g. "max_pre", "pinnacle_pre", "named_best_pre").
`p_close` is the fair (devigged) closing probability of the selection from the benchmark book named in
`close_source`; it defines fair CLV = net_price · p_close − 1 (the bet's expected return if the closing
line is the truth).

Staking (never escalates):
  fixed_5    $5 per bet (≈17% of a $30 bankroll: VERY HIGH RISK, research parameter only)
  flat_1pct  1% of the *starting* bankroll ($0.30) per bet, no compounding
  flat_2pct  2% of the *starting* bankroll ($0.60) per bet, no compounding
Ruin = bankroll falls below the next stake (cannot place the next bet).

Holdout guard: `validate_bets` refuses bets on holdout seasons unless the pre-registered unlock is active
(edgelab.data.access.assert_evaluable), and refuses live seasons always.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from edgelab.data.access import assert_evaluable
from edgelab.evaluation.compare import cluster_bootstrap_ci, cluster_dm
from edgelab.settings import get_settings

BET_COLUMNS = ["strategy", "match_id", "league", "season", "match_date", "week", "market", "selection",
               "price", "price_book", "price_type", "price_label", "p_close", "close_source", "win"]
PRICE_TYPES = {"pre_closing", "closing"}
EXCHANGES = {"betfair_exchange"}


@dataclass(frozen=True)
class StakeRule:
    name: str
    stake: float          # currency per bet, constant (no escalation, no compounding)


def stake_rules(bankroll: float | None = None) -> list[StakeRule]:
    s = get_settings().raw["bankroll"]
    b = float(bankroll if bankroll is not None else s["starting"])
    rules = [StakeRule("fixed_5", float(s["fixed_stake"]))]
    rules += [StakeRule(f"flat_{int(round(p * 100))}pct", round(b * p, 2)) for p in s["flat_pct_stakes"]]
    return rules


def validate_bets(bets: pd.DataFrame, allow_holdout: bool = False) -> pd.DataFrame:
    missing = [c for c in BET_COLUMNS if c not in bets.columns]
    if missing:
        raise ValueError(f"bet table missing columns {missing}")
    if not (bets.price > 1).all():
        raise ValueError("all prices must be > 1")
    if not set(bets.price_type.unique()) <= PRICE_TYPES:
        raise ValueError(f"price_type must be in {PRICE_TYPES}")
    if bets.win.isna().any() or not set(bets.win.unique()) <= {0, 1, 0.0, 1.0}:
        raise ValueError("win must be 0/1 (unsettled bets are not backtestable)")
    assert_evaluable(bets, allow_holdout=allow_holdout)
    return bets


def add_returns(bets: pd.DataFrame, commission: float | None = None) -> pd.DataFrame:
    """pl = profit per unit stake; exchange winnings are net of commission. fair_clv uses the net price."""
    c = get_settings().raw["exchange_commission"] if commission is None else commission
    b = bets.copy()
    is_ex = b.price_book.isin(EXCHANGES).to_numpy()
    net_price = np.where(is_ex, 1 + (b.price - 1) * (1 - c), b.price)
    b["net_price"] = net_price
    b["pl"] = b.win * (net_price - 1) - (1 - b.win)
    b["fair_clv"] = net_price * b.p_close - 1
    return b.sort_values(["match_date", "match_id", "selection"]).reset_index(drop=True)


def summarise(b: pd.DataFrame, n_boot: int = 2000, seed: int = 0) -> dict:
    """ROI and fair CLV with matchweek-cluster bootstrap CIs and cluster-robust t-test p-values."""
    if len(b) == 0:
        return {"n_bets": 0}
    w = b.week.to_numpy()
    out = {"n_bets": len(b), "n_weeks": int(pd.Series(w).nunique()), "avg_odds": b.price.mean(),
           "win_rate": b.win.mean(), "breakeven_win_rate": (1 / b.net_price).mean()}
    for name, col in (("roi", "pl"), ("clv", "fair_clv")):
        x = b[col].to_numpy(float)
        ok = ~np.isnan(x)
        if ok.sum() < 2:
            continue
        t = cluster_dm(x[ok], w[ok])
        lo, hi = cluster_bootstrap_ci(x[ok], w[ok], n_boot, seed)
        out.update({name: t["mean_diff"], f"{name}_lo": lo, f"{name}_hi": hi, f"{name}_p": t["p_value"],
                    f"{name}_se": t["se"], f"{name}_n": int(ok.sum())})
    return out


def bankroll_path(pl_units: np.ndarray, stake: float, bankroll: float) -> dict:
    """Sequential flat-stake path. Stops (ruin) when bankroll < stake before a bet."""
    bank = np.empty(len(pl_units) + 1)
    bank[0] = bankroll
    ruined_at = None
    for i, r in enumerate(pl_units):
        if bank[i] < stake - 1e-12:
            ruined_at = i
            bank[i + 1:] = bank[i]
            break
        bank[i + 1] = bank[i] + stake * r
    peak = np.maximum.accumulate(bank)
    dd = peak - bank
    return {"final": bank[-1], "ruined": ruined_at is not None, "ruined_at_bet": ruined_at,
            "max_dd": dd.max(), "max_dd_pct": float((dd / peak).max()), "path": bank}


def _sim_paths(units: np.ndarray, stake: float, bankroll: float) -> dict:
    """Vectorised version of bankroll_path for many sequences (n_sims x n_bets of per-unit returns)."""
    n_sims, n = units.shape
    bank = np.full(n_sims, bankroll, float)
    peak = bank.copy()
    max_dd = np.zeros(n_sims)
    max_ddp = np.zeros(n_sims)
    ruined = np.zeros(n_sims, bool)
    for j in range(n):
        ruined |= bank < stake - 1e-12
        bank = np.where(ruined, bank, bank + stake * units[:, j])
        peak = np.maximum(peak, bank)
        dd = peak - bank
        max_dd = np.maximum(max_dd, dd)
        max_ddp = np.maximum(max_ddp, dd / peak)
    ruined |= bank < stake - 1e-12
    return {"final": bank, "ruined": ruined, "max_dd": max_dd, "max_dd_pct": max_ddp}


def monte_carlo(b: pd.DataFrame, rule: StakeRule, n_bets: int, n_sims: int = 5000, mode: str = "bootstrap",
                bankroll: float | None = None, seed: int = 0) -> dict:
    """Risk of ruin and drawdown distribution over a horizon of `n_bets` bets.

    mode='bootstrap': resample whole matchweeks of the strategy's realised bets (keeps within-week
                      dependence and the realised edge, whatever it is).
    mode='market'   : each bet wins with its fair closing probability p_close (the "market is right"
                      scenario: expected ROI = mean fair CLV, typically negative).
    """
    rng = np.random.default_rng(seed)
    bank0 = float(bankroll if bankroll is not None else get_settings().raw["bankroll"]["starting"])
    if mode == "bootstrap":
        groups = [g.to_numpy() for _, g in b.groupby("week", sort=True).pl]
        G = len(groups)
        per_week = np.mean([len(g) for g in groups])
        draws = int(np.ceil(n_bets / per_week * 1.5)) + 5
        units = np.empty((n_sims, n_bets))
        for s in range(n_sims):
            seq = np.concatenate([groups[i] for i in rng.integers(0, G, draws)])
            while len(seq) < n_bets:
                seq = np.concatenate([seq, groups[rng.integers(0, G)]])
            units[s] = seq[:n_bets]
    elif mode == "market":
        ok = b.dropna(subset=["p_close"])
        pick = rng.integers(0, len(ok), (n_sims, n_bets))
        price = ok.net_price.to_numpy()[pick]
        win = rng.random((n_sims, n_bets)) < ok.p_close.to_numpy()[pick]
        units = np.where(win, price - 1, -1.0)
    else:
        raise ValueError(mode)
    r = _sim_paths(units, rule.stake, bank0)
    q = lambda x: np.quantile(x, [0.05, 0.5, 0.95])  # noqa: E731
    return {"rule": rule.name, "stake": rule.stake, "mode": mode, "horizon_bets": n_bets, "n_sims": n_sims,
            "risk_of_ruin": float(r["ruined"].mean()), "p_loss": float((r["final"] < bank0).mean()),
            "final_q05": q(r["final"])[0], "final_median": q(r["final"])[1], "final_q95": q(r["final"])[2],
            "max_dd_median": q(r["max_dd"])[1], "max_dd_q95": q(r["max_dd"])[2],
            "max_dd_pct_median": q(r["max_dd_pct"])[1], "max_dd_pct_q95": q(r["max_dd_pct"])[2]}


def historical_paths(b: pd.DataFrame, bankroll: float | None = None) -> pd.DataFrame:
    """The realised sequential path for each stake rule (in bet order)."""
    bank0 = float(bankroll if bankroll is not None else get_settings().raw["bankroll"]["starting"])
    rows = []
    for rule in stake_rules(bank0):
        p = bankroll_path(b.pl.to_numpy(), rule.stake, bank0)
        rows.append({"rule": rule.name, "stake": rule.stake, "n_bets": len(b), "final": p["final"],
                     "profit": p["final"] - bank0, "ruined": p["ruined"], "ruined_at_bet": p["ruined_at_bet"],
                     "max_dd": p["max_dd"], "max_dd_pct": p["max_dd_pct"]})
    return pd.DataFrame(rows)


def odds_range_table(b: pd.DataFrame, bins=(1.0, 1.3, 1.6, 2.0, 2.6, 3.5, 5.0, 1000.0)) -> pd.DataFrame:
    """Break-even analysis by odds range: win rate vs break-even win rate, ROI, CLV."""
    t = b.assign(odds_bin=pd.cut(b.price, list(bins)))
    g = t.groupby("odds_bin", observed=True)
    return pd.DataFrame({"n_bets": g.size(), "avg_odds": g.price.mean(), "win_rate": g.win.mean(),
                         "breakeven": g.net_price.apply(lambda x: (1 / x).mean()), "roi": g.pl.mean(),
                         "clv": g.fair_clv.mean()}).reset_index()
