"""Strategy definitions carried forward from development data. The holdout run uses exactly these functions.

Each function returns a bet table in the edgelab.backtest.engine BET_COLUMNS format.

Odds-source rules (identical on development and holdout data):
  closing benchmark p_close (fair, power devig), per match, first available of:
      Pinnacle closing  ->  Betfair Exchange closing  ->  market-average closing
  (Pinnacle quotes stop in 2025/26: E0 2026-01-08, SP1 2026-01-12, I1/D1 2026-01-14, F1 2026-01-04; the
   fallback happens automatically because those rows have no Pinnacle odds. Betfair Exchange odds are devigged
   as quoted; commission is applied to returns, not to probabilities.)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from p4common import TOP5  # noqa: F401  (sets sys.path)
from edgelab.data.market import SEL, market_probs, odds_matrix
from edgelab.evaluation.compare import matchweek
from edgelab.evaluation.metrics import outcome_index

NON_SPORTSBOOK = {"pinnacle", "betfair_exchange", "market_avg", "market_max", "betbrain_avg", "betbrain_max"}
SPORTSBOOKS = ["1xbet", "bet365", "betandwin", "betfair", "betfred", "betmgm", "betvictor", "coral",
               "interwetten", "ladbrokes", "paddypower", "skybet", "williamhill"]


def benchmark_close(d: pd.DataFrame, market: str) -> tuple[np.ndarray, np.ndarray]:
    P = np.full((len(d), len(SEL[market])), np.nan)
    src = np.full(len(d), "none", dtype=object)
    for book in ("pinnacle", "betfair_exchange", "market_avg"):
        Q = market_probs(d, book, "closing", market, "power")
        fill = np.isnan(P).any(axis=1) & ~np.isnan(Q).any(axis=1)
        P[fill] = Q[fill]
        src[fill] = f"{book}_closing"
    return P, src


def _bets(d, market, mask, price, book, label, p_close, close_src, strategy, extra=None):
    r, k = np.nonzero(mask)
    y = outcome_index(d, market)
    b = pd.DataFrame({
        "strategy": strategy, "match_id": d.match_id.values[r], "league": d.league.values[r],
        "season": d.season.values[r], "match_date": pd.to_datetime(d.match_date.values[r]),
        "week": matchweek(d.match_date).astype(int)[r], "market": market,
        "selection": np.array(SEL[market])[k], "price": price[r, k], "price_book": np.asarray(book)[r, k],
        "price_type": "pre_closing", "price_label": np.asarray(label)[r, k], "p_close": p_close[r, k],
        "close_source": close_src[r], "win": (k == y[r]).astype(float)})
    for name, arr in (extra or {}).items():
        b[name] = np.asarray(arr)[r, k]
    return b


def disagreement_bets(d: pd.DataFrame, q: np.ndarray, delta: float = 0.10,
                      strategy: str = "H-DISAGREE") -> pd.DataFrame:
    """Back outcome k when the power-devigged pre-closing market probability exceeds the elo_pi model
    probability by more than delta. Market/price source: Pinnacle pre-closing where all three prices exist,
    otherwise market-average pre-closing. Several outcomes of one match may qualify (as in Phase 3 E6)."""
    o_pin = odds_matrix(d, "pinnacle", "pre_closing", "1X2")
    m_pin = market_probs(d, "pinnacle", "pre_closing", "1X2", "power")
    o_avg = odds_matrix(d, "market_avg", "pre_closing", "1X2")
    m_avg = market_probs(d, "market_avg", "pre_closing", "1X2", "power")
    use_pin = ~np.isnan(m_pin).any(axis=1)
    o = np.where(use_pin[:, None], o_pin, o_avg)
    m = np.where(use_pin[:, None], m_pin, m_avg)
    book = np.where(use_pin[:, None], "pinnacle", "market_avg") * np.ones_like(o, dtype=object)
    label = np.where(use_pin[:, None], "pinnacle_pre", "avg_pre") * np.ones_like(o, dtype=object)
    p_close, src = benchmark_close(d, "1X2")
    with np.errstate(invalid="ignore"):
        mask = ((m - q) > delta) & ~np.isnan(o) & ~np.isnan(q)
    return _bets(d, "1X2", mask, o, book, label, p_close, src, strategy, {"m_pre": m, "q": q})


def soft_consensus_bets(d: pd.DataFrame, tau: float = 0.0, strategy: str = "C-SOFT") -> pd.DataFrame:
    """Consensus deviation at named sportsbook prices (Step 2 variant 1X2|P0|soft_best|pre).
    Consensus p = power-devigged market-average pre-closing. Price = best pre-closing quote among the named
    sportsbooks present in the row (SPORTSBOOKS: excludes Pinnacle, exchanges and aggregates). Bet the single
    outcome with the largest edge p·price − 1 if it exceeds tau."""
    avg = odds_matrix(d, "market_avg", "pre_closing", "1X2")
    p = market_probs(d, "market_avg", "pre_closing", "1X2", "power")
    stack, names = [], []
    for bk in SPORTSBOOKS:
        cols = [f"{bk}_pre_closing_{s}" for s in SEL["1X2"]]
        if all(c in d.columns for c in cols):
            o = d[cols].to_numpy(float, copy=True)
            o[o <= 1] = np.nan
            stack.append(o)
            names.append(bk)
    S = np.stack(stack)
    filled = np.where(np.isnan(S), -np.inf, S)
    arg = filled.argmax(axis=0)
    best = np.take_along_axis(filled, arg[None], 0)[0]
    best[np.isinf(best)] = np.nan
    book = np.array(names, dtype=object)[arg]
    edge = p * best - 1
    e = np.where(np.isnan(edge), -np.inf, edge)
    k = e.argmax(axis=1)
    mask = np.zeros_like(e, dtype=bool)
    rows = np.arange(len(d))
    mask[rows, k] = e[rows, k] > tau
    mask &= ~np.isnan(avg)
    p_close, src = benchmark_close(d, "1X2")
    label = np.full(best.shape, "sportsbook_best_pre", dtype=object)
    return _bets(d, "1X2", mask, best, book, label, p_close, src, strategy, {"edge": edge})


def favourites_bets(d: pd.DataFrame, lo: float = 1.10, hi: float = 1.30, strategy: str = "REF-FAV") -> pd.DataFrame:
    """Reference (not a hypothesis): back every outcome priced lo..hi at Pinnacle pre-closing (else average)."""
    o_pin = odds_matrix(d, "pinnacle", "pre_closing", "1X2")
    o_avg = odds_matrix(d, "market_avg", "pre_closing", "1X2")
    use_pin = ~np.isnan(o_pin).any(axis=1)
    o = np.where(use_pin[:, None], o_pin, o_avg)
    book = np.where(use_pin[:, None], "pinnacle", "market_avg") * np.ones_like(o, dtype=object)
    label = np.where(use_pin[:, None], "pinnacle_pre", "avg_pre") * np.ones_like(o, dtype=object)
    p_close, src = benchmark_close(d, "1X2")
    with np.errstate(invalid="ignore"):
        mask = (o >= lo) & (o <= hi)
    return _bets(d, "1X2", mask, o, book, label, p_close, src, strategy)
