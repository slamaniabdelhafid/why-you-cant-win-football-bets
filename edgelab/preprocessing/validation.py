"""Data validation and per league-season data-quality report."""
from __future__ import annotations

import sqlite3

import numpy as np
import pandas as pd

from edgelab.database.db import utcnow
from edgelab.settings import get_settings

ODDS_SETS = [  # (label, bookmaker, market, odds_type, n_outcomes)
    ("pin_close_1x2", "pinnacle", "1X2", "closing", 3),
    ("avg_close_1x2", "market_avg", "1X2", "closing", 3),
    ("b365_close_1x2", "bet365", "1X2", "closing", 3),
    ("bfe_close_1x2", "betfair_exchange", "1X2", "closing", 3),
    ("pin_pre_1x2", "pinnacle", "1X2", "pre_closing", 3),
    ("avg_pre_1x2", "market_avg", "1X2", "pre_closing", 3),
    ("bbavg_pre_1x2", "betbrain_avg", "1X2", "pre_closing", 3),
    ("pin_close_ou", "pinnacle", "OU25", "closing", 2),
    ("avg_close_ou", "market_avg", "OU25", "closing", 2),
    ("avg_pre_ou", "market_avg", "OU25", "pre_closing", 2),
    ("bbavg_pre_ou", "betbrain_avg", "OU25", "pre_closing", 2),
]


def run_validation(con: sqlite3.Connection) -> pd.DataFrame:
    s = get_settings()
    th = s.leagues["quality_thresholds"]
    m = pd.read_sql("SELECT * FROM matches", con)
    m["match_date"] = pd.to_datetime(m["match_date"])
    cur = s.raw["seasons"]["current"]
    recs: list[dict] = []

    def add(lg, se, name, value, passed, detail=""):
        recs.append({"league": lg, "season": se, "check_name": name, "value": float(value),
                     "passed": int(bool(passed)), "detail": detail})

    # odds overround per set, computed in SQL for speed
    ovr = {}
    for label, bk, market, otype, n in ODDS_SETS:
        q = ("SELECT m.league, m.season, o.match_id, COUNT(*) AS n, SUM(1.0/o.price) AS booksum "
             "FROM odds o JOIN matches m USING(match_id) WHERE o.bookmaker=? AND o.market=? AND o.odds_type=? "
             "GROUP BY o.match_id")
        ovr[label] = (pd.read_sql(q, con, params=(bk, market, otype)), n, market)

    for (lg, se), g in m.groupby(["league", "season"]):
        n = len(g)
        teams = pd.unique(pd.concat([g.home_team, g.away_team]))
        expected = len(teams) * (len(teams) - 1)
        complete = se != cur
        add(lg, se, "n_matches", n, (n == expected) or not complete, f"expected {expected} ({len(teams)} teams)")
        miss = g.fthg.isna() | g.ftag.isna() | g.ftr.isna()
        add(lg, se, "missing_result_frac", miss.mean(), miss.mean() <= th["max_missing_result_frac"] or not complete)
        gg = g[~miss]
        bad_score = (gg.fthg < 0) | (gg.ftag < 0) | (gg.fthg > th["max_goals_per_team"]) | (gg.ftag > th["max_goals_per_team"])
        ftr_calc = np.where(gg.fthg > gg.ftag, "H", np.where(gg.fthg < gg.ftag, "A", "D"))
        bad_ftr = gg.ftr != ftr_calc
        bad_ht = (gg.hthg > gg.fthg) | (gg.htag > gg.ftag)
        add(lg, se, "impossible_scores", bad_score.sum(), bad_score.sum() == 0)
        add(lg, se, "ftr_inconsistent", bad_ftr.sum(), bad_ftr.sum() == 0)
        add(lg, se, "ht_gt_ft_goals", bad_ht.fillna(False).sum(), bad_ht.fillna(False).sum() == 0)
        sot = ((gg.hst > gg.hs) | (gg.ast > gg["as"])).fillna(False)
        add(lg, se, "shots_on_target_gt_shots", sot.sum(), sot.sum() == 0)
        dup = g.duplicated(["home_team", "away_team"]).sum()
        add(lg, se, "duplicate_fixtures", dup, dup == 0)
        long = pd.concat([g[["match_date", "home_team"]].rename(columns={"home_team": "t"}),
                          g[["match_date", "away_team"]].rename(columns={"away_team": "t"})])
        twice = long.duplicated(["match_date", "t"]).sum()
        add(lg, se, "team_twice_same_date", twice, twice == 0)
        y0 = 2000 + int(se[:2])
        out_rng = ((g.match_date < f"{y0}-07-01") | (g.match_date > f"{y0 + 1}-08-31")).sum()
        add(lg, se, "dates_outside_season", out_rng, out_rng == 0)
        for label, (d, k, market) in ovr.items():
            dd = d[(d.league == lg) & (d.season == se)]
            full = dd[dd.n == k]
            cov = len(full) / n if n else 0.0
            add(lg, se, f"coverage_{label}", cov, True)
            lo, hi = th["overround_1x2"] if market == "1X2" else th["overround_ou"]
            bad = ((full.booksum < lo) | (full.booksum > hi)).sum()
            add(lg, se, f"implausible_overround_{label}", bad, bad == 0,
                f"median booksum {full.booksum.median():.4f}" if len(full) else "no data")
        pin = [r for r in recs if r["league"] == lg and r["season"] == se and r["check_name"] == "coverage_pin_close_1x2"][0]["value"]
        avg = [r for r in recs if r["league"] == lg and r["season"] == se and r["check_name"] == "coverage_avg_close_1x2"][0]["value"]
        best = max(pin, avg)
        add(lg, se, "closing_1x2_coverage_best", best, best >= th["min_closing_1x2_coverage"],
            "pinnacle" if pin >= avg else "market_avg")

    rep = pd.DataFrame(recs)
    rep.insert(0, "run_at_utc", utcnow())
    with con:
        con.execute("DELETE FROM data_quality")
        rep.to_sql("data_quality", con, if_exists="append", index=False)
    return rep


def write_report(rep: pd.DataFrame, path) -> None:
    fails = rep[(rep.passed == 0)]
    hard = fails[~fails.check_name.str.startswith(("closing_1x2_coverage_best",))]
    lines = ["# Data-quality report", "", f"Generated {rep.run_at_utc.iloc[0]} by `python -m edgelab validate`.", "",
             f"League-seasons checked: {rep.groupby(['league', 'season']).ngroups}. "
             f"Failed checks: {len(fails)} ({len(hard)} excluding closing-odds coverage).", "",
             "## Failed checks (excluding expected low closing-odds coverage)", "",
             "| league | season | check | value | detail |", "|---|---|---|---|---|"]
    for r in hard.itertuples():
        lines.append(f"| {r.league} | {r.season} | {r.check_name} | {r.value:g} | {r.detail} |")
    lines += ["", "## Closing 1X2 coverage (best of Pinnacle / market average) below threshold", "",
              "| league | season | coverage | source |", "|---|---|---|---|"]
    for r in fails[fails.check_name == "closing_1x2_coverage_best"].itertuples():
        lines.append(f"| {r.league} | {r.season} | {r.value:.2f} | {r.detail} |")
    cov = rep[rep.check_name.str.startswith("coverage_")].pivot_table(
        index=["league"], columns="check_name", values="value", aggfunc="mean").round(2)
    lines += ["", "## Mean odds coverage by league (all seasons)", "", "```", cov.to_string(), "```"]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
