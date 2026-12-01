"""Step 2: consensus-deviation (Kaunitz et al. 2017 style) on DEVELOPMENT data only, 2019/20-2023/24.

Rule (verified against the authors' code, src/strategies/beatTheBookie.m):
    edge_k = (1/avg_k − marg) · price_k − 1 ; bet the single outcome with the largest edge if edge > 0.
We implement two consensus definitions on PRE-CLOSING prices (decision-time information only):
    K(marg)  Kaunitz: p_k = 1/avg_k − marg,           marg ∈ {0.02, 0.03, 0.05}, bet if edge > 0
    P(tau)   power-devigged market-average pre-closing, bet if p_k·price_k − 1 > tau, tau ∈ {0, 0.02, 0.05}
Price sources at which the bet is "taken" (all pre-closing, same snapshot as the average):
    max_raw     football-data Max (best price across the aggregator's books; may be stale/erroneous/short-lived)
    max_cap5    min(Max, 1.05 × best named major bookmaker)  -> how much edge sits in outliers above all majors
    named_best  best of the individually named books in the file (1X2: B365, BW, VC, IW, WH, PS; O/U: B365, PS)
    soft_best   best of the named books excluding Pinnacle (Pinnacle quotes are not in the holdout after Jan 2026)
    bet365      Bet365 only (the one book present in every season incl. holdout)
Markets: 1X2 and O/U 2.5. Leagues: all 8 pooled (top 5 + E1/N1/P1), reported also by group.
=> 6 consensus rules × 5 price sources × 2 markets = 60 implementable variants.
Reference (not implementable, counted): the original closing-odds version, Max closing vs Avg closing,
6 rules × 2 markets = 12 variants.  Total 72 variants added to the tally.

Metrics: fair CLV = price · p_close − 1 with p_close = power-devigged Pinnacle closing (market-average
closing where Pinnacle is missing), flat-stake ROI at the price taken, beat-close rate (price > the same
source's closing price where it exists). Inference: matchweek-cluster bootstrap CIs and cluster t p-values;
Holm across the 60 implementable variants (per metric); White RC + Hansen SPA over the 60 weekly series.

PRE-SPECIFIED DECISION RULE (written before running): consensus deviation enters the holdout
pre-registration (test 3) only if, within the 60 implementable variants,
  (a) the SPA (consistent) p-value for ROI is < 0.05, AND
  (b) at least one variant priced at a gettable source (max_cap5, named_best, soft_best or bet365) has
      Holm-adjusted ROI p < 0.05 AND positive fair CLV with Holm-adjusted CLV p < 0.05.
Otherwise test 3 is dropped. CLV alone is not sufficient: a stale max price shows positive "CLV" by
construction even when it could never have been taken.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from p4common import CACHE, EXPANSION, OUT, SEED, TOP5, dev_dataset
from edgelab.backtest.engine import add_returns, summarise, validate_bets
from edgelab.backtest.stats import holm, reality_check_spa, weekly_matrix
from edgelab.data.access import load_odds_wide
from edgelab.data.market import market_probs, odds_matrix
from edgelab.database.db import connect
from edgelab.evaluation.compare import matchweek
from edgelab.evaluation.metrics import outcome_index

FIRST = "1920"
SEL = {"1X2": ["H", "D", "A"], "OU25": ["O", "U"]}
NAMED = {"1X2": ["bet365", "betandwin", "betvictor", "interwetten", "williamhill", "pinnacle"],
         "OU25": ["bet365", "pinnacle"]}
RULES = [("K", 0.02), ("K", 0.03), ("K", 0.05), ("P", 0.0), ("P", 0.02), ("P", 0.05)]
SOURCES = ["max_raw", "max_cap5", "named_best", "soft_best", "bet365"]
GETTABLE = {"max_cap5", "named_best", "soft_best", "bet365"}


def data():
    f = CACHE / "p4_dev_named_books.pkl"
    df = dev_dataset()
    df = df[df.season >= FIRST].copy()
    if f.exists():
        extra = pd.read_pickle(f)
    else:
        con = connect()
        specs = [(bk, "1X2", ot) for bk in ("betandwin", "betvictor", "interwetten", "williamhill")
                 for ot in ("pre_closing", "closing")]
        extra = load_odds_wide(con, df.match_id, specs)
        extra.to_pickle(f)
    return df.merge(extra, on="match_id", how="left").sort_values(["match_date", "match_id"]).reset_index(drop=True)


def raw_odds(d, book, otype, market):
    """Individual-book odds without the booksum filter (a single book's quote); NaN where missing."""
    cols = [f"{book}_{otype}_{s}" for s in SEL[market]]
    if not all(c in d.columns for c in cols):
        return np.full((len(d), len(cols)), np.nan)
    o = d[cols].to_numpy(float, copy=True)
    o[o <= 1] = np.nan
    return o


def best_of(d, books, otype, market):
    stack = np.stack([raw_odds(d, b, otype, market) for b in books])
    with np.errstate(all="ignore"):
        best = np.nanmax(stack, axis=0)
    arg = np.full(best.shape, -1)
    valid = ~np.isnan(best)
    arg[valid] = np.nanargmax(np.where(np.isnan(stack), -np.inf, stack), axis=0)[valid]
    names = np.array(books + ["none"])
    return best, names[arg]


def price_sources(d, market, otype):
    avg = odds_matrix(d, "market_avg", otype, market)
    mx = odds_matrix(d, "market_max", otype, market)
    named, named_book = best_of(d, NAMED[market], otype, market)
    soft_books = [b for b in NAMED[market] if b != "pinnacle"]
    soft, soft_book = best_of(d, soft_books, otype, market)
    b365 = raw_odds(d, "bet365", otype, market)
    cap = np.where(np.isnan(named), np.nan, np.minimum(mx, 1.05 * named))
    return avg, {"max_raw": (mx, np.full(mx.shape, "market_max")),
                 "max_cap5": (cap, np.full(mx.shape, "market_max_capped")),
                 "named_best": (named, named_book), "soft_best": (soft, soft_book),
                 "bet365": (b365, np.full(mx.shape, "bet365"))}


def consensus_edge(avg, price, rule, market):
    kind, par = rule
    if kind == "K":
        p = 1.0 / avg - par
        thr = 0.0
    else:
        p = market_probs(pd.DataFrame(avg, columns=[f"x_pre_closing_{s}" for s in SEL[market]]), "x", "pre_closing",
                         market, "power")
        thr = par
    return p * price - 1.0, thr


def select(d, market, edge, thr, price, book, otype, label, close_same, p_close, close_src, strategy):
    e = np.where(np.isnan(edge), -np.inf, edge)
    k = e.argmax(axis=1)
    rows = np.arange(len(d))
    take = e[rows, k] > thr
    y = outcome_index(d, market)
    r, kk = rows[take], k[take]
    b = pd.DataFrame({
        "strategy": strategy, "match_id": d.match_id.values[r], "league": d.league.values[r],
        "season": d.season.values[r], "match_date": d.match_date.values[r],
        "week": matchweek(d.match_date).astype(int)[r], "market": market,
        "selection": np.array(SEL[market])[kk], "price": price[r, kk], "price_book": book[r, kk],
        "price_type": otype, "price_label": label, "p_close": p_close[r, kk], "close_source": close_src[r],
        "win": (kk == y[r]).astype(float), "edge": edge[r, kk], "close_same": close_same[r, kk]})
    return b[b.price > 1]


def main():
    d = data()
    out_rows, all_bets = [], []
    for market in ("1X2", "OU25"):
        pc = market_probs(d, "pinnacle", "closing", market, "power")
        pa = market_probs(d, "market_avg", "closing", market, "power")
        miss = np.isnan(pc).any(axis=1)
        p_close = np.where(miss[:, None], pa, pc)
        close_src = np.where(miss, "market_avg_closing", "pinnacle_closing")
        avg_pre, src_pre = price_sources(d, market, "pre_closing")
        avg_cl, src_cl = price_sources(d, market, "closing")
        close_same = {"max_raw": src_cl["max_raw"][0], "max_cap5": src_cl["max_raw"][0],
                      "named_best": src_cl["named_best"][0], "soft_best": src_cl["soft_best"][0],
                      "bet365": src_cl["bet365"][0]}
        for rule in RULES:
            rname = f"{rule[0]}{rule[1]:g}"
            for s in SOURCES:
                price, book = src_pre[s]
                edge, thr = consensus_edge(avg_pre, price, rule, market)
                sid = f"{market}|{rname}|{s}|pre"
                b = select(d, market, edge, thr, price, book, "pre_closing", f"{s}_pre", close_same[s], p_close,
                           close_src, sid)
                all_bets.append(b.assign(family="implementable"))
            # reference: original closing-odds version (Max closing vs Avg closing)
            price, book = src_cl["max_raw"]
            edge, thr = consensus_edge(avg_cl, price, rule, market)
            sid = f"{market}|{rname}|max_raw|close_REF"
            b = select(d, market, edge, thr, price, book, "closing", "max_close", src_cl["max_raw"][0], p_close,
                       close_src, sid)
            all_bets.append(b.assign(family="reference_closing"))
    bets = pd.concat(all_bets, ignore_index=True)
    validate_bets(bets)
    bets = add_returns(bets, commission=0.0)   # no exchange prices in these sources
    bets["beat_close"] = (bets.price > bets.close_same).astype(float).where(bets.close_same.notna())
    bets["max_outlier"] = np.nan
    bets.to_pickle(CACHE / "p4_s2_bets.pkl")

    for sid, b in bets.groupby("strategy", sort=False):
        market, rule, src, timing = sid.split("|")
        s = summarise(b, n_boot=1000, seed=SEED)
        g = {f"roi_{t}": b[b.league.isin(L)].pl.mean() for t, L in (("top5", TOP5), ("exp", EXPANSION))}
        out_rows.append({"strategy": sid, "family": b.family.iloc[0], "market": market, "rule": rule, "source": src,
                         "timing": timing, **s, "beat_close_rate": b.beat_close.mean(), **g,
                         "mean_edge_claimed": b.edge.mean()})
    res = pd.DataFrame(out_rows)
    imp = res.family == "implementable"
    for m in ("roi", "clv"):
        res.loc[imp, f"{m}_p_holm"] = holm(res.loc[imp, f"{m}_p"].fillna(1.0))
    all_weeks = np.sort(np.unique(matchweek(d.match_date)))
    impb = bets[bets.family == "implementable"]
    spa = {m: reality_check_spa(weekly_matrix(impb, col, weeks=all_weeks), n_boot=2000, block=4, seed=SEED)
           for m, col in (("roi", "pl"), ("clv", "fair_clv"))}
    # SPA within gettable sources only (diagnostic)
    gb = impb[impb.strategy.str.split("|").str[2].isin(GETTABLE)]
    spa_get = {m: reality_check_spa(weekly_matrix(gb, col, weeks=all_weeks), n_boot=2000, block=4, seed=SEED)
               for m, col in (("roi", "pl"), ("clv", "fair_clv"))}

    # outlier diagnostics on max_raw bets: how much P/L and CLV sits where Max exceeds all named majors by > 5%
    diag = []
    for market in ("1X2", "OU25"):
        named, _ = best_of(d, NAMED[market], "pre_closing", market)
        ratio = pd.DataFrame(odds_matrix(d, "market_max", "pre_closing", market) / named, columns=SEL[market])
        ratio["match_id"] = d.match_id.values
        long = ratio.melt(id_vars="match_id", var_name="selection", value_name="max_over_named")
        mb = impb[(impb.market == market) & impb.strategy.str.contains(r"\|max_raw\|")]
        mb = mb.merge(long, on=["match_id", "selection"], how="left")
        for sid, b in mb.groupby("strategy", sort=False):
            out = b.max_over_named > 1.05
            diag.append({"strategy": sid, "n": len(b), "share_outlier_bets": out.mean(),
                         "pl_total": b.pl.sum(), "pl_from_outliers": b.pl[out].sum(),
                         "clv_total": b.fair_clv.sum(), "clv_from_outliers": b.fair_clv[out].sum(),
                         "roi_excl_outliers": b.pl[~out].mean(), "clv_excl_outliers": b.fair_clv[~out].mean(),
                         "median_max_over_named": b.max_over_named.median()})
    diag = pd.DataFrame(diag)

    # pre-specified decision
    cand = res[imp & res.source.isin(GETTABLE) & (res.roi_p_holm < 0.05) & (res.clv > 0) & (res.clv_p_holm < 0.05)]
    include = (spa["roi"]["spa_p_consistent"] < 0.05) and len(cand) > 0

    seasons = (bets[bets.family == "implementable"].groupby(["strategy", "season"]).pl.mean().unstack())
    res.to_csv(OUT / "s2_consensus_variants.csv", index=False)
    diag.to_csv(OUT / "s2_max_outlier_diagnostics.csv", index=False)
    seasons.to_csv(OUT / "s2_consensus_by_season.csv")
    pd.DataFrame([{"metric": m, "family": "all60", **v} for m, v in spa.items()] +
                 [{"metric": m, "family": "gettable48", **v} for m, v in spa_get.items()]).to_csv(
        OUT / "s2_spa.csv", index=False)

    cols = ["strategy", "n_bets", "avg_odds", "roi", "roi_lo", "roi_hi", "roi_p", "roi_p_holm", "clv", "clv_lo",
            "clv_hi", "clv_p_holm", "beat_close_rate", "roi_top5", "roi_exp"]
    pd.set_option("display.width", 250)
    lines = ["# Step 2: consensus-deviation research (development 2019/20-2023/24, all 8 leagues)", "",
             "Generated by research/phase4/s2_consensus.py. See the docstring for rules and the pre-specified "
             "decision rule.", "",
             f"Implementable variants: {int(imp.sum())}; reference (closing-odds) variants: {int((~imp).sum())}; "
             f"total added to tally: {len(res)}.", "",
             "## Implementable variants (pre-closing prices)", "", "```",
             res.loc[imp, cols].round(4).to_string(index=False), "```", "",
             "## Reference: original closing-odds version (Max close vs Avg close; NOT implementable)", "", "```",
             res.loc[~imp, cols[:-3] + ["roi_top5", "roi_exp"]].round(4).to_string(index=False), "```", "",
             "## Data-snooping-robust tests over the 60 implementable variants (weekly totals, stationary "
             "bootstrap, mean block 4 weeks, 2000 resamples)", "", "```",
             pd.DataFrame([{"metric": m, "family": "all 60", **v} for m, v in spa.items()] +
                          [{"metric": m, "family": "gettable 48", **v} for m, v in spa_get.items()]
                          ).round(4).to_string(index=False), "```", "",
             "## Are the Max prices real? Max-price bets where Max > 1.05 × best named major book", "", "```",
             diag.round(4).to_string(index=False), "```", "",
             "## Per-season ROI (implementable variants)", "", "```", seasons.round(3).to_string(), "```", "",
             f"## Pre-specified decision: include test 3 in pre-registration = **{include}**",
             f"SPA consistent p (ROI, 60 variants) = {spa['roi']['spa_p_consistent']:.4f}; "
             f"gettable variants passing Holm ROI+CLV: {len(cand)}."]
    (OUT / "s2_consensus_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
