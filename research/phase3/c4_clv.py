"""C4: Historical closing-line value of model-driven selections (research only).

Rule (each a STRATEGY VARIANT, all counted): back outcome k when  q_k * o_pre_k - 1 > threshold,
where q = model probability (out-of-sample walk-forward) and o_pre = PRE-CLOSING odds.
Price sources: Pinnacle pre-closing (2012/13+), market-average pre-closing (2019/20+).
Metrics per variant:
  fair CLV  = o_pre * p_close - 1, p_close = power-devigged Pinnacle CLOSING probability
              (expected return if the closing line is the truth; the primary evidence)
  beat_close = share of bets whose o_pre > same-book closing odds
  realised  = flat-stake ROI at o_pre (noisy)
Baseline: every priced outcome (no model) -> what "random" selection achieves vs the close.
Timing caveat: pre-closing odds are collected Fri/Tue afternoon; models use results up to the day
before the match, so a Saturday prediction could use a Friday-evening result the odds didn't know (rare).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from common import CACHE, OUT, TOP5, dev_dataset
from edgelab.data.market import market_probs, odds_matrix
from edgelab.evaluation.compare import cluster_bootstrap_ci, cluster_dm, matchweek
from edgelab.evaluation.metrics import outcome_index

MODELS = {"1X2": ["elo_pi", "dc", "lgbm", "ens"], "OU25": ["dc", "lgbm", "ens"]}
COLS = {"1X2": ["pH", "pD", "pA"], "OU25": ["pO", "pU"]}
THRESHOLDS = [0.0, 0.02, 0.05, 0.10]
PRICES = {"pinnacle_pre": ("pinnacle", "pre_closing", "1213"), "avg_pre": ("market_avg", "pre_closing", "1920")}
ODDS_BINS = [1.0, 1.3, 1.6, 2.0, 3.0, 5.0, 1000]


def load_model(name, market):
    if name == "ens":
        members = ["elo_pi", "dc", "lgbm"] if market == "1X2" else ["dc", "lgbm"]
        ps = [pd.read_pickle(CACHE / f"pred_{m}.pkl").set_index("match_id")[COLS[market]] for m in members]
        idx = ps[0].index
        for p in ps[1:]:
            idx = idx.intersection(p.index)
        return (sum(p.loc[idx] for p in ps) / len(ps)).reset_index()
    return pd.read_pickle(CACHE / f"pred_{name}.pkl")[["match_id"] + COLS[market]]


def long_bets(d, market, q, o_pre, o_close_same, p_close):
    """One row per (match, outcome) with everything needed."""
    n, k = o_pre.shape
    y = outcome_index(d, market)
    rows = pd.DataFrame({
        "match_id": np.repeat(d.match_id.values, k), "league": np.repeat(d.league.values, k),
        "season": np.repeat(d.season.values, k), "week": np.repeat(matchweek(d.match_date), k),
        "sel": np.tile(np.arange(k), n), "o_pre": o_pre.reshape(-1), "o_close": o_close_same.reshape(-1),
        "p_close": p_close.reshape(-1), "q": q.reshape(-1) if q is not None else np.nan,
        "win": (np.tile(np.arange(k), n) == np.repeat(y, k)).astype(float)})
    rows["edge_pre"] = rows.q * rows.o_pre - 1
    rows["fair_clv"] = rows.o_pre * rows.p_close - 1
    rows["beat_close"] = (rows.o_pre > rows.o_close).astype(float)
    rows["pl"] = rows.win * rows.o_pre - 1
    return rows.dropna(subset=["o_pre", "o_close", "p_close"])


def summarise(b, label):
    if len(b) == 0:
        return {**label, "n_bets": 0}
    t = cluster_dm(b.fair_clv.to_numpy(), b.week.to_numpy())
    lo, hi = cluster_bootstrap_ci(b.fair_clv.to_numpy(), b.week.to_numpy(), 1000)
    r = cluster_dm(b.pl.to_numpy(), b.week.to_numpy())
    rlo, rhi = cluster_bootstrap_ci(b.pl.to_numpy(), b.week.to_numpy(), 1000)
    return {**label, "n_bets": len(b), "avg_odds": b.o_pre.mean(), "mean_fair_clv": t["mean_diff"],
            "clv_lo": lo, "clv_hi": hi, "clv_p": t["p_value"], "beat_close_rate": b.beat_close.mean(),
            "roi_pre": r["mean_diff"], "roi_lo": rlo, "roi_hi": rhi, "roi_p": r["p_value"],
            "win_rate": b.win.mean(), "breakeven_win_rate": (1 / b.o_pre).mean(), "sd_pl": b.pl.std(),
            "sd_clv": b.fair_clv.std()}


def main():
    df = dev_dataset()
    df = df[df.league.isin(TOP5)]
    out, by_odds = [], []
    n_variants = 0
    for market in ("1X2", "OU25"):
        for pname, (bk, otype, first) in PRICES.items():
            first_m = max(first, "1920" if market == "OU25" else "1213")
            d = df[df.season >= first_m].copy()
            o_pre = odds_matrix(d, bk, otype, market)
            o_close_same = odds_matrix(d, bk, "closing", market)
            p_close = market_probs(d, "pinnacle", "closing", market, "power")
            base = long_bets(d, market, None, o_pre, o_close_same, p_close)
            out.append(summarise(base, {"market": market, "price": pname, "model": "ALL_OUTCOMES", "threshold": np.nan}))
            for m in MODELS[market]:
                pr = load_model(m, market)
                dm = d.merge(pr, on="match_id", how="inner")
                idx = d.match_id.isin(dm.match_id).to_numpy()
                q = dm[COLS[market]].to_numpy()
                rows = long_bets(dm, market, q, o_pre[idx], o_close_same[idx], p_close[idx])
                for th in THRESHOLDS:
                    n_variants += 1
                    b = rows[rows.edge_pre > th]
                    lab = {"market": market, "price": pname, "model": m, "threshold": th}
                    out.append(summarise(b, lab))
                    if th == 0.02 and pname == "pinnacle_pre":
                        b = b.assign(odds_bin=pd.cut(b.o_pre, ODDS_BINS))
                        for ob, g in b.groupby("odds_bin", observed=True):
                            by_odds.append(summarise(g, {**lab, "odds_bin": str(ob)}))
    res = pd.DataFrame(out)
    res.to_csv(OUT / "c4_clv.csv", index=False)
    bo = pd.DataFrame(by_odds)
    bo.to_csv(OUT / "c4_clv_by_odds.csv", index=False)
    cols = ["market", "price", "model", "threshold", "n_bets", "avg_odds", "mean_fair_clv", "clv_lo", "clv_hi",
            "clv_p", "beat_close_rate", "roi_pre", "roi_lo", "roi_hi"]
    pd.set_option("display.width", 250)
    print(res[cols].round(4).to_string(index=False))
    print("strategy variants evaluated in C4:", n_variants)
    lines = ["# C4: historical CLV of model selections at pre-closing odds (top 5, development seasons)", "",
             f"Strategy variants evaluated: {n_variants} (+ {len(PRICES) * 2} no-model baselines). "
             "fair CLV = o_pre × p_close(Pinnacle closing, power) − 1. ROI = flat-stake realised at o_pre.", "",
             "```", res[cols].round(4).to_string(index=False), "```", "",
             "## By odds range (threshold 0.02, Pinnacle pre-closing price)", "", "```",
             bo[["market", "model", "odds_bin", "n_bets", "mean_fair_clv", "clv_lo", "clv_hi", "roi_pre",
                 "win_rate", "breakeven_win_rate"]].round(4).to_string(index=False), "```"]
    (OUT / "c4_summary.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
