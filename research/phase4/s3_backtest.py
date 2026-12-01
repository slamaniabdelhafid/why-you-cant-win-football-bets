"""Step 3: backtests of the strategies carried forward (development data only), risk of ruin, drawdowns,
odds-range break-even tables, holdout power, and the frozen blend coefficients for test 1.

Strategies:
  H-DISAGREE  pre-registered test 2 (Phase 3 E6 rule, elo_pi, delta 0.10, pre-closing prices), top 5, 2012/13-2023/24
  C-SOFT      consensus deviation at named-sportsbook prices (Step 2 1X2|P0|soft_best|pre), 8 leagues, 2019/20-2023/24.
              EXCLUDED from the pre-registration by the Step 2 pre-specified rule (ROI not significant); shown
              because its CLV is the strongest signal found.
  REF-FAV     reference only (user's odds range): every outcome at 1.10-1.30, top 5, 2012/13-2023/24.
No new strategy variants are created here (H-DISAGREE and C-SOFT re-run already-counted variants; REF-FAV is
the Phase 1 descriptive variant #1 / E7 at pre-closing prices).
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy.stats import norm

from p4common import CACHE, OUT, SEED, TOP5, dev_dataset
from s2_consensus import data as s2_data
from strategies import disagreement_bets, favourites_bets, soft_consensus_bets
from edgelab.backtest.engine import (add_returns, historical_paths, monte_carlo, odds_range_table, stake_rules,
                                     summarise, validate_bets)
from edgelab.data.market import market_probs
from edgelab.evaluation.compare import cluster_dm, matchweek
from edgelab.evaluation.metrics import log_loss, outcome_index
from edgelab.models.blend import LogPoolBlend

HOLDOUT_SEASONS = 2
Z_A = norm.ppf(1 - 0.025)      # one-sided alpha 0.025 (Bonferroni over the 2 pre-registered tests)


def deff(x, w):
    x, w = np.asarray(x, float), np.asarray(w)
    ok = ~np.isnan(x)
    x, w = x[ok], w[ok]
    t = cluster_dm(x, w)
    return float(t["se"] ** 2 * len(x) / x.var(ddof=1))


def power(effect, sd, n, design):
    return float(norm.cdf(abs(effect) / (sd * np.sqrt(design / n)) - Z_A))


def frozen_blend():
    """Test 1 frozen coefficients: log-pool blend of ens + market and market-only recalibration, fitted on
    ALL development 1X2 top-5 matches 2012/13-2023/24 (Pinnacle closing, power; avg-closing fallback)."""
    df = dev_dataset()
    d = df[df.league.isin(TOP5) & (df.season >= "1213")].copy()
    ens = sum(pd.read_pickle(CACHE / f"pred_{m}.pkl").set_index("match_id")[["pH", "pD", "pA"]]
              for m in ("elo_pi", "dc", "lgbm")) / 3
    d = d.merge(ens.reset_index(), on="match_id")
    P = market_probs(d, "pinnacle", "closing", "1X2", "power")
    P2 = market_probs(d, "market_avg", "closing", "1X2", "power")
    miss = np.isnan(P).any(axis=1)
    P[miss] = P2[miss]
    ok = ~np.isnan(P).any(axis=1)
    d, M = d[ok], P[ok]
    Q = d[["pH", "pD", "pA"]].to_numpy()
    y = outcome_index(d, "1X2")
    cl = matchweek(d.match_date)
    bl = LogPoolBlend(True).fit(M, Q, y, cl)
    rc = LogPoolBlend(False).fit(M, None, y, cl)
    coef = {"blend_theta": bl.theta_.tolist(), "recal_theta": rc.theta_.tolist(), "blend_a": bl.a, "blend_b": bl.b,
            "blend_b_se": bl.b_se, "n": int(len(d)), "fitted_on": "dev 1X2 top5 2012/13-2023/24, ens + Pinnacle close power"}
    # power for test 1 from the Phase 3 season walk-forward OOS blends (per-match sd and design effect)
    from c3_compare import blend_walk_forward
    seasons = sorted(d.season.unique())
    Pb, Pr = blend_walk_forward(d.reset_index(drop=True), M, Q, y, seasons)
    k = ~np.isnan(Pb).any(axis=1)
    dd = log_loss(Pb[k], y[k]) - log_loss(Pr[k], y[k])
    sd, de = float(dd.std(ddof=1)), deff(dd, cl[k])
    coef["oos_d_mean"], coef["oos_d_sd"], coef["oos_deff"] = float(dd.mean()), sd, de
    n_h = int(round(len(d) / len(seasons) * HOLDOUT_SEASONS))
    coef["holdout_n_expected"] = n_h
    coef["power"] = {f"{e:g}": power(e, sd, n_h, de) for e in (0.0005, 0.001, 0.002, 0.005)}
    coef["min_detectable_80"] = float((Z_A + norm.ppf(0.8)) * sd * np.sqrt(de / n_h))
    d_raw = log_loss(Q, y) - log_loss(M, y)
    coef["raw_ens_minus_market_dev"] = float(d_raw.mean())
    # primary statistic of test 1 = encompassing weight b fitted ON the holdout; its SE scales ~ 1/sqrt(n)
    se_h = bl.b_se * np.sqrt(len(d) / n_h)
    coef["b_se_holdout_expected"] = float(se_h)
    coef["power_b"] = {f"{bb:g}": float(norm.cdf(bb / se_h - Z_A)) for bb in (0.1, 0.25, 0.4, 0.5)}
    coef["p_failure_criterion_if_b_equals_dev"] = float(norm.cdf((0.25 - bl.b) / se_h - 1.959964))
    (OUT / "frozen_blend.json").write_text(json.dumps(coef, indent=2))
    return coef


def main():
    df = dev_dataset()
    top = df[df.league.isin(TOP5) & (df.season >= "1213")].copy().reset_index(drop=True)
    q = top[["match_id"]].merge(pd.read_pickle(CACHE / "pred_elo_pi.pkl"), on="match_id", how="left")
    strategies = {
        "H-DISAGREE": disagreement_bets(top, q[["pH", "pD", "pA"]].to_numpy()),
        "C-SOFT": soft_consensus_bets(s2_data()),
        "REF-FAV": favourites_bets(top),
    }
    n_seasons = {"H-DISAGREE": 12, "C-SOFT": 5, "REF-FAV": 12}
    summ, paths, mc, odds_tabs, seas, pw = [], [], [], [], [], []
    for name, b in strategies.items():
        validate_bets(b)
        b = add_returns(b)
        b.to_pickle(CACHE / f"p4_bets_{name}.pkl")
        s = summarise(b, n_boot=2000, seed=SEED)
        s["beat_close_rate_note"] = "n/a"
        summ.append({"strategy": name, **s, "bets_per_season": len(b) / n_seasons[name],
                     "price_books": b.price_book.value_counts().head(6).to_dict(),
                     "close_sources": b.close_source.value_counts().to_dict()})
        paths.append(historical_paths(b).assign(strategy=name))
        per_season = int(round(len(b) / n_seasons[name]))
        for rule in stake_rules():
            for mode in ("bootstrap", "market"):
                for horizon in (per_season, 500):
                    mc.append({"strategy": name, **monte_carlo(b, rule, horizon, 5000, mode, seed=SEED)})
        odds_tabs.append(odds_range_table(b).assign(strategy=name))
        seas.append(b.groupby("season").agg(n=("pl", "size"), roi=("pl", "mean"), clv=("fair_clv", "mean"))
                    .assign(strategy=name).reset_index())
        n_h = per_season * HOLDOUT_SEASONS
        sd_c, de_c = b.fair_clv.std(), deff(b.fair_clv, b.week.to_numpy())
        sd_r, de_r = b.pl.std(), deff(b.pl, b.week.to_numpy())
        pw.append({"strategy": name, "holdout_bets_expected": n_h, "sd_clv": sd_c, "deff_clv": de_c,
                   "power_clv_obs": power(s["clv"], sd_c, n_h, de_c) if s["clv"] > 0 else 0.0,
                   "power_clv_1pct": power(0.01, sd_c, n_h, de_c), "power_clv_2pct": power(0.02, sd_c, n_h, de_c),
                   "sd_pl": sd_r, "deff_pl": de_r, "power_roi_2pct": power(0.02, sd_r, n_h, de_r),
                   "power_roi_4pct": power(0.04, sd_r, n_h, de_r),
                   "mde80_clv": (Z_A + norm.ppf(0.8)) * sd_c * np.sqrt(de_c / n_h),
                   "mde80_roi": (Z_A + norm.ppf(0.8)) * sd_r * np.sqrt(de_r / n_h)})
    summ, paths, mc = pd.DataFrame(summ), pd.concat(paths), pd.DataFrame(mc)
    odds_tabs, seas, pw = pd.concat(odds_tabs), pd.concat(seas), pd.DataFrame(pw)
    for name, t in (("summary", summ), ("paths", paths), ("monte_carlo", mc), ("odds_ranges", odds_tabs),
                    ("by_season", seas), ("holdout_power", pw)):
        t.to_csv(OUT / f"s3_backtest_{name}.csv", index=False)
    fb = frozen_blend()
    pd.set_option("display.width", 250)
    cols = ["strategy", "n_bets", "bets_per_season", "avg_odds", "win_rate", "breakeven_win_rate", "roi", "roi_lo",
            "roi_hi", "roi_p", "clv", "clv_lo", "clv_hi", "clv_p"]
    lines = ["# Step 3: backtests of carried-forward strategies (development data only)", "",
             "Generated by research/phase4/s3_backtest.py. Stakes: fixed $5 (≈17% of $30: VERY HIGH RISK, research "
             "parameter only), flat 1% ($0.30) and 2% ($0.60) of the starting bankroll, never escalated.", "",
             "## Performance (flat stake per unit; matchweek-cluster bootstrap 95% CI; two-sided cluster t p)", "",
             "```", summ[cols].round(4).to_string(index=False), "```", "",
             "Price sources / closing benchmark sources:", "",
             *[f"- {r.strategy}: prices {r.price_books}; close {r.close_sources}" for r in summ.itertuples()], "",
             "## Historical sequential bankroll paths from $30", "", "```",
             paths[["strategy", "rule", "stake", "n_bets", "final", "profit", "ruined", "ruined_at_bet", "max_dd",
                    "max_dd_pct"]].round(3).to_string(index=False), "```", "",
             "## Monte Carlo (5,000 paths): risk of ruin and drawdowns", "",
             "bootstrap = resample whole matchweeks of realised bets; market = each bet wins with its fair closing "
             "probability (\"the closing line is right\").", "", "```",
             mc[["strategy", "rule", "mode", "horizon_bets", "risk_of_ruin", "p_loss", "final_q05", "final_median",
                 "final_q95", "max_dd_median", "max_dd_q95", "max_dd_pct_median", "max_dd_pct_q95"]].round(3)
             .to_string(index=False), "```", "",
             "## Break-even by odds range", "", "```", odds_tabs.round(4).to_string(index=False), "```", "",
             "## By season", "", "```", seas.round(4).to_string(index=False), "```", "",
             f"## Holdout power ({HOLDOUT_SEASONS} seasons; one-sided α = 0.025; design effect from development)", "",
             "```", pw.round(4).to_string(index=False), "```", "",
             "## Test 1 frozen blend (fitted on development only)", "", "```", json.dumps(fb, indent=2), "```"]
    (OUT / "s3_backtest_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
