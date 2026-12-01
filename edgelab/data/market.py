"""Market (bookmaker) probabilities for evaluation and benchmarking."""
from __future__ import annotations

import sqlite3

import numpy as np
import pandas as pd

from edgelab.data.access import load_odds_wide
from edgelab.odds.margin import booksum, remove_margin
from edgelab.settings import get_settings

SEL = {"1X2": ["H", "D", "A"], "OU25": ["O", "U"]}
ODDS_SPECS = [(bk, mk, ot) for bk in ("pinnacle", "market_avg", "market_max", "bet365", "betfair_exchange",
                                      "betbrain_avg")
              for mk in ("1X2", "OU25") for ot in ("closing", "pre_closing")]


def attach_odds(con: sqlite3.Connection, matches: pd.DataFrame, specs=None) -> pd.DataFrame:
    w = load_odds_wide(con, matches.match_id, specs or ODDS_SPECS)
    return matches.merge(w, on="match_id", how="left")


def odds_matrix(df: pd.DataFrame, bookmaker: str, odds_type: str, market: str) -> np.ndarray:
    cols = [f"{bookmaker}_{odds_type}_{s}" for s in SEL[market]]
    if not all(c in df.columns for c in cols):
        return np.full((len(df), len(cols)), np.nan)
    o = df[cols].to_numpy(dtype=float, copy=True)
    # exclude implausible books (validation thresholds) -> NaN rows
    th = get_settings().leagues["quality_thresholds"]
    lo, hi = th["overround_1x2"] if market == "1X2" else th["overround_ou"]
    bs = booksum(o)
    lo_eff = lo - 0.01 if bookmaker in ("betfair_exchange", "market_max", "betbrain_max") else lo
    if bookmaker in ("market_max", "betbrain_max"):
        lo_eff = 0.9  # best-of-market books can legitimately sum below 1
    bad = ~((bs >= lo_eff) & (bs <= hi))
    o[bad] = np.nan
    return o


def market_probs(df: pd.DataFrame, bookmaker: str, odds_type: str, market: str, method: str) -> np.ndarray:
    return remove_margin(odds_matrix(df, bookmaker, odds_type, market), method)
