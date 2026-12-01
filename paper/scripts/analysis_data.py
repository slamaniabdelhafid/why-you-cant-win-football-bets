"""Paper-specific derived data (committed to paper/generated/data/). Run before make_numbers/tables/figures.

Sections
  coverage     database counts per league-season (matches, Pinnacle-closing coverage, bookmakers quoting)
  dev_panels   development (2012/13-2023/24) reliability tables and log-loss differences by season/league with
               matchweek-cluster bootstrap CIs (re-derived from the Phase 3 caches; no new models)
  placebo      development placebos: same matches and price source, random outcome / all outcomes
  holdout_x    EXPLORATORY / POST-HOC breakdowns of the committed holdout bet tables (no database access,
               no new confirmatory test): bookmaker, league, season, odds band, benchmark, quarter
  theory       ROI-vs-CLV consistency, closing-line calibration on the selected bets, Kelly growth, ruin
  power        power curves for the three pre-registered tests and bets-needed curves
  fan          Monte Carlo bankroll fan charts ($5 vs 1%) from the holdout bet tables

    python analysis_data.py [section ...]
"""
from __future__ import annotations

import json
import sqlite3
import sys

import numpy as np
import pandas as pd
from scipy import stats

from pcommon import DATA, HO, HO_BETS, P4, ROOT, SEED

N_BOOT = 2000


def jdump(obj, name):
    (DATA / name).write_text(json.dumps(obj, indent=2, default=float), encoding="utf-8")


# --------------------------------------------------------------------------------------------- coverage
def coverage():
    con = sqlite3.connect(ROOT / "data" / "edgelab.sqlite")
    m = pd.read_sql("SELECT match_id, league, season FROM matches WHERE fthg IS NOT NULL", con)
    o = pd.read_sql("SELECT DISTINCT o.match_id, o.bookmaker, o.odds_type FROM odds o WHERE o.market='1X2'", con)
    ou = pd.read_sql("SELECT DISTINCT match_id FROM odds WHERE market='OU25' AND odds_type='closing'", con)
    con.close()
    o = o.merge(m, on="match_id")
    cov = m.groupby(["league", "season"]).size().rename("matches").to_frame()
    for bk, ot, col in (("pinnacle", "closing", "pinnacle_close"), ("betfair_exchange", "closing", "bfx_close"),
                        ("market_avg", "closing", "avg_close")):
        s = o[(o.bookmaker == bk) & (o.odds_type == ot)].groupby(["league", "season"]).match_id.nunique()
        cov[col] = s
    cov["ou_close"] = m[m.match_id.isin(ou.match_id)].groupby(["league", "season"]).size()
    cov = cov.fillna(0).astype(int).reset_index()
    cov.to_csv(DATA / "coverage_league_season.csv", index=False)
    named = o[(o.odds_type == "pre_closing") & ~o.bookmaker.isin(
        ["pinnacle", "betfair_exchange", "market_avg", "market_max", "betbrain_avg", "betbrain_max"])]
    share = named.groupby(["season", "bookmaker"]).match_id.nunique().unstack(fill_value=0)
    share = share.div(m.groupby("season").size(), axis=0).fillna(0)
    share.reset_index().to_csv(DATA / "books_share_by_season.csv", index=False)
    print("coverage:", len(cov), "league-seasons")


# --------------------------------------------------------------------------------------------- dev panels
def dev_panels():
    from c3_compare import COLS, load_preds, market_frame
    from common import TOP5, dev_dataset
    from edgelab.evaluation.compare import matchweek, paired_compare
    from edgelab.evaluation.metrics import log_loss, outcome_index, reliability_table

    df = dev_dataset()
    d = market_frame(df[df.league.isin(TOP5)], "1X2")
    preds = load_preds("1X2")
    keep = ["elo_pi", "dc", "lgbm", "ens"]
    for n in keep:
        d = d.merge(preds[n].rename(columns={c: f"{n}_{c}" for c in COLS["1X2"]}), on="match_id", how="inner")
    d = d.sort_values("match_date").reset_index(drop=True)
    y = outcome_index(d, "1X2")
    cl = matchweek(d.match_date)
    M = d[[f"m_{c}" for c in COLS["1X2"]]].to_numpy()
    rel = [reliability_table(M, y, 10, ["H", "D", "A"]).assign(model="market")]
    ll_mkt = log_loss(M, y)
    rows = []
    for n in keep:
        Q = d[[f"{n}_{c}" for c in COLS["1X2"]]].to_numpy()
        rel.append(reliability_table(Q, y, 10, ["H", "D", "A"]).assign(model=n))
        dl = log_loss(Q, y) - ll_mkt
        for by in ("season", "league"):
            for k, idx in d.groupby(by).groups.items():
                idx = np.asarray(idx)
                t = paired_compare(dl[idx], np.zeros(len(idx)), cl[idx], N_BOOT, SEED)
                rows.append({"model": n, "by": by, "key": k, "n": len(idx), "dLL": t["mean_diff"],
                             "lo": t["ci_low"], "hi": t["ci_high"]})
    pd.concat(rel).to_csv(DATA / "dev_reliability_1x2_top5.csv", index=False)
    pd.DataFrame(rows).to_csv(DATA / "dev_dll_by_group.csv", index=False)
    print("dev panels:", len(d), "matches")


# --------------------------------------------------------------------------------------------- placebo
def placebo():
    """Development placebos for H-DISAGREE and C-SOFT: the same price source on (a) a random outcome of the
    same matches, (b) every outcome of every eligible match. Shows how much of the CLV comes from selection."""
    from common import CACHE, TOP5, dev_dataset
    from s2_consensus import data as s2_data
    from strategies import SEL, SPORTSBOOKS, benchmark_close
    from edgelab.data.market import odds_matrix

    rng = np.random.default_rng(SEED)
    out, per_bet = [], []

    def add(name, kind, price, pc, rows_idx, wk):
        if kind == "random_outcome":
            k = rng.integers(0, 3, len(rows_idx))
            pr, pp = price[rows_idx, k], pc[rows_idx, k]
            w = wk[rows_idx]
        else:
            pr, pp = price[rows_idx].ravel(), pc[rows_idx].ravel()
            w = np.repeat(wk[rows_idx], 3)
        clv = pr * pp - 1
        ok = ~np.isnan(clv)
        from edgelab.evaluation.compare import cluster_bootstrap_ci
        lo, hi = cluster_bootstrap_ci(clv[ok], w[ok], 1000, SEED)
        out.append({"strategy": name, "placebo": kind, "n": int(ok.sum()), "clv": float(clv[ok].mean()),
                    "lo": lo, "hi": hi})
        per_bet.append(pd.DataFrame({"strategy": name, "set": kind, "fair_clv": clv[ok]}))

    from edgelab.evaluation.compare import matchweek
    df = dev_dataset()
    top = df[df.league.isin(TOP5) & (df.season >= "1213")].reset_index(drop=True)
    o_pin, o_avg = odds_matrix(top, "pinnacle", "pre_closing", "1X2"), odds_matrix(top, "market_avg", "pre_closing", "1X2")
    use_pin = ~np.isnan(o_pin).any(axis=1)
    price = np.where(use_pin[:, None], o_pin, o_avg)
    pc, _ = benchmark_close(top, "1X2")
    wk = matchweek(top.match_date)
    hb = pd.read_pickle(CACHE / "p4_bets_H-DISAGREE.pkl")
    idx = np.flatnonzero(top.match_id.isin(hb.match_id).to_numpy())
    add("H-DISAGREE", "random_outcome", price, pc, idx, wk)
    add("H-DISAGREE", "all_outcomes_all_matches", price, pc, np.arange(len(top)), wk)
    per_bet.append(pd.DataFrame({"strategy": "H-DISAGREE", "set": "strategy", "fair_clv": hb.fair_clv.dropna()}))
    out.append({"strategy": "H-DISAGREE", "placebo": "strategy", "n": int(hb.fair_clv.notna().sum()),
                "clv": float(hb.fair_clv.mean())})

    d = s2_data()
    stack = []
    for bk in SPORTSBOOKS:
        cols = [f"{bk}_pre_closing_{s}" for s in SEL["1X2"]]
        if all(c in d.columns for c in cols):
            o = d[cols].to_numpy(float, copy=True)
            o[o <= 1] = np.nan
            stack.append(o)
    S = np.stack(stack)
    best = np.where(np.isnan(S), -np.inf, S).max(axis=0)
    best[np.isinf(best)] = np.nan
    pc2, _ = benchmark_close(d, "1X2")
    wk2 = matchweek(d.match_date)
    cb = pd.read_pickle(CACHE / "p4_bets_C-SOFT.pkl")
    idx2 = np.flatnonzero(d.match_id.isin(cb.match_id).to_numpy())
    add("C-SOFT", "random_outcome", best, pc2, idx2, wk2)
    elig = np.flatnonzero(~np.isnan(best).any(axis=1))
    add("C-SOFT", "all_outcomes_all_matches", best, pc2, elig, wk2)
    per_bet.append(pd.DataFrame({"strategy": "C-SOFT", "set": "strategy", "fair_clv": cb.fair_clv.dropna()}))
    out.append({"strategy": "C-SOFT", "placebo": "strategy", "n": len(cb), "clv": float(cb.fair_clv.mean())})
    pd.DataFrame(out).to_csv(DATA / "dev_placebo.csv", index=False)
    pd.concat(per_bet).to_csv(DATA / "dev_placebo_per_bet.csv.gz", index=False)
    print(pd.DataFrame(out).round(4).to_string())


# --------------------------------------------------------------------------------------------- holdout exploratory
def load_ho(name):
    b = pd.read_csv(HO_BETS / f"{name}_bets.csv", parse_dates=["match_date"], dtype={"season": str})
    b["quarter"] = b.match_date.dt.to_period("Q").astype(str)
    b["odds_band"] = pd.cut(b.price, [1, 1.5, 2, 3, 5, 1000], right=False,
                            labels=["1.00-1.49", "1.50-1.99", "2.00-2.99", "3.00-4.99", "5.00+"]).astype(str)
    return b


def holdout_x():
    from edgelab.backtest.engine import summarise
    rows = []
    for name, test in (("test2", "H-DISAGREE"), ("test3", "C-SOFT")):
        b = load_ho(name)
        for by in ("all", "season", "league", "price_book", "close_source", "odds_band", "quarter"):
            groups = [("all", b)] if by == "all" else list(b.groupby(by))
            for k, g in groups:
                s = summarise(g, N_BOOT, SEED) if g.week.nunique() > 1 else {}
                rows.append({"test": test, "by": by, "key": k, "n": len(g), "avg_odds": g.price.mean(),
                             "roi": g.pl.mean(), "roi_lo": s.get("roi_lo"), "roi_hi": s.get("roi_hi"),
                             "clv": g.fair_clv.mean(), "clv_lo": s.get("clv_lo"), "clv_hi": s.get("clv_hi"),
                             "clv_p": s.get("clv_p")})
        if test == "C-SOFT":
            b["edge_band"] = pd.cut(b.edge, [0, 0.01, 0.02, 0.05, 10], right=False,
                                    labels=["0-1%", "1-2%", "2-5%", "5%+"]).astype(str)
            b["book_x_edge"] = np.where(b.price_book == "1xbet", "1xBet", "other") + " / " + b.edge_band
            for by in ("edge_band", "book_x_edge"):
                for k, g in b.groupby(by):
                    s = summarise(g, N_BOOT, SEED) if g.week.nunique() > 1 else {}
                    rows.append({"test": test, "by": by, "key": k, "n": len(g), "avg_odds": g.price.mean(),
                                 "roi": g.pl.mean(), "roi_lo": s.get("roi_lo"), "roi_hi": s.get("roi_hi"),
                                 "clv": g.fair_clv.mean(), "clv_lo": s.get("clv_lo"), "clv_hi": s.get("clv_hi"),
                                 "clv_p": s.get("clv_p"), "clv_sum": g.fair_clv.sum()})
            for lab, g in (("excluding claimed edge 5%+", b[b.edge < 0.05]), ("excluding 1xBet", b[b.price_book != "1xbet"]),
                           ("1xBet only", b[b.price_book == "1xbet"]),
                           ("2024/25 excluding 1xBet", b[(b.season == "2425") & (b.price_book != "1xbet")]),
                           ("Pinnacle benchmark, 2025/26", b[(b.season == "2526") & (b.close_source == "pinnacle_closing")]),
                           ("non-Pinnacle benchmark, 2025/26", b[(b.season == "2526") & (b.close_source != "pinnacle_closing")])):
                s = summarise(g, N_BOOT, SEED)
                rows.append({"test": test, "by": "subset", "key": lab, "n": len(g), "avg_odds": g.price.mean(),
                             "roi": g.pl.mean(), "roi_lo": s.get("roi_lo"), "roi_hi": s.get("roi_hi"),
                             "clv": g.fair_clv.mean(), "clv_lo": s.get("clv_lo"), "clv_hi": s.get("clv_hi"),
                             "clv_p": s.get("clv_p"), "clv_sum": g.fair_clv.sum()})
    pd.DataFrame(rows).to_csv(DATA / "holdout_exploratory.csv", index=False)
    # development C-SOFT by bookmaker, for comparison with the holdout
    from common import CACHE
    cb = pd.read_pickle(CACHE / "p4_bets_C-SOFT.pkl")
    dv = []
    for k, g in cb.groupby("price_book"):
        s = summarise(g, N_BOOT, SEED)
        dv.append({"key": k, "n": len(g), "clv": g.fair_clv.mean(), "clv_lo": s.get("clv_lo"), "clv_hi": s.get("clv_hi")})
    pd.DataFrame(dv).to_csv(DATA / "dev_csoft_by_book.csv", index=False)
    print("holdout exploratory rows:", len(rows))


# --------------------------------------------------------------------------------------------- theory
def kelly_growth(price, p, fs):
    """Expected log growth per bet of staking fraction f on bets with decimal odds `price` and win prob `p`."""
    price, p = np.asarray(price)[None, :], np.asarray(p)[None, :]
    f = np.asarray(fs)[:, None]
    with np.errstate(invalid="ignore", divide="ignore"):
        g = p * np.log1p(f * (price - 1)) + (1 - p) * np.log1p(-f)
    return np.nanmean(g, axis=1)


def theory():
    from common import CACHE
    res = {}
    sets = {"test2_holdout": load_ho("test2"), "test3_holdout": load_ho("test3"),
            "H-DISAGREE_dev": pd.read_pickle(CACHE / "p4_bets_H-DISAGREE.pkl"),
            "C-SOFT_dev": pd.read_pickle(CACHE / "p4_bets_C-SOFT.pkl")}
    from edgelab.evaluation.compare import cluster_dm
    for name, b in sets.items():
        b = b.dropna(subset=["p_close"])
        o, p = b.net_price.to_numpy(), b.p_close.to_numpy()
        var_unit = p * (1 - p) * o ** 2                      # Var of one-unit return if the closing line is right
        exp_roi = float(np.mean(o * p - 1))                   # = mean fair CLV (net of commission)
        se_indep = float(np.sqrt(var_unit.sum()) / len(b))
        t = cluster_dm((b.pl - (o * p - 1)).to_numpy(), b.week.to_numpy())   # realised minus expected, clustered
        wins, ew = float(b.win.sum()), float(p.sum())
        res[name] = {
            "n": len(b), "roi": float(b.pl.mean()), "clv": exp_roi, "sd_unit_return": float(np.sqrt(var_unit.mean())),
            "se_roi_indep": se_indep, "z_roi_minus_clv_indep": (float(b.pl.mean()) - exp_roi) / se_indep,
            "z_roi_minus_clv_cluster": t["t"], "p_two_sided_cluster": t["p_value"],
            "wins": wins, "expected_wins_close": ew, "z_wins": (wins - ew) / float(np.sqrt((p * (1 - p)).sum())),
            "win_rate": wins / len(b), "mean_p_close": ew / len(b), "avg_odds": float(b.price.mean()),
            "sd_clv": float(b.fair_clv.std()), "mean_var_unit": float(var_unit.mean())}
        fs = np.r_[np.linspace(0, 0.06, 241), 0.10, 0.1667, 0.2]
        g = kelly_growth(o, p, fs)
        fstar = float(fs[:241][np.argmax(g[:241])])
        res[name]["kelly_fstar"] = fstar
        res[name]["kelly_fstar_approx"] = exp_roi / float(var_unit.mean())
        res[name]["growth_per_bet"] = {f"{f:.4f}": float(v) for f, v in zip(fs, g)}
        mu, s2 = exp_roi, float(var_unit.mean())
        res[name]["ruin_diffusion"] = {str(k): float(np.exp(-2 * mu * k / s2)) if mu > 0 else 1.0 for k in (6, 50, 100)}
    jdump(res, "theory.json")
    # ROI variance table: sd of one-season ROI at given odds when there is no edge
    rows = []
    for odds in (1.2, 1.5, 2.0, 2.6, 4.0):
        p = 1 / odds
        sd = np.sqrt(p * (1 - p)) * odds
        for n in (100, 350, 1000, 5000):
            rows.append({"odds": odds, "n": n, "sd_unit": sd, "sd_roi": sd / np.sqrt(n), "ci95_halfwidth": 1.96 * sd / np.sqrt(n)})
    pd.DataFrame(rows).to_csv(DATA / "roi_noise_table.csv", index=False)
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "growth_per_bet"} for k, v in res.items()}, indent=1, default=float))


# --------------------------------------------------------------------------------------------- power
def power():
    r = json.loads((HO / "results.json").read_text())["results"]
    se_b = r["test1"]["b_se"]
    se2, se3 = r["test2"]["clv_test"]["se"], r["test3"]["clv_test"]["se"]
    ser2, ser3 = r["test2"]["summary"]["roi_se"], r["test3"]["summary"]["roi_se"]
    rows = []
    for alpha, lab in ((0.05 / 3, "Holm first step (alpha/3)"), (0.05, "alpha = 0.05")):
        z = stats.norm.ppf(1 - alpha)
        for eff in np.linspace(0, 0.6, 121):
            rows.append({"test": "test1_b", "alpha": lab, "effect": eff, "power": stats.norm.sf(z - eff / se_b)})
        for eff in np.linspace(0, 0.03, 121):
            rows.append({"test": "test2_clv", "alpha": lab, "effect": eff, "power": stats.norm.sf(z - eff / se2)})
            rows.append({"test": "test3_clv", "alpha": lab, "effect": eff, "power": stats.norm.sf(z - eff / se3)})
        for eff in np.linspace(0, 0.3, 121):
            rows.append({"test": "test2_roi", "alpha": lab, "effect": eff, "power": stats.norm.sf(z - eff / ser2)})
            rows.append({"test": "test3_roi", "alpha": lab, "effect": eff, "power": stats.norm.sf(z - eff / ser3)})
    pd.DataFrame(rows).to_csv(DATA / "power_curves.csv", index=False)
    # minimum detectable effects (80% power, one-sided alpha 0.05 and alpha/3)
    mde = {}
    for alpha in (0.05, 0.05 / 3):
        k = stats.norm.ppf(1 - alpha) + stats.norm.ppf(0.8)
        mde[f"{alpha:.4f}"] = {"test1_b": k * se_b, "test2_clv": k * se2, "test3_clv": k * se3,
                               "test2_roi": k * ser2, "test3_roi": k * ser3}
    # bets needed (independent bets, one-sided 0.05, 80%) to detect an edge e in ROI vs in CLV at odds o
    b3 = load_ho("test3")
    sd_clv3 = float(b3.fair_clv.std())
    need = []
    k = stats.norm.ppf(0.95) + stats.norm.ppf(0.8)
    for odds in (1.5, 2.0, 2.6, 4.0):
        for e in (0.005, 0.01, 0.02, 0.05):
            p = (1 + e) / odds
            sd = np.sqrt(p * (1 - p)) * odds
            need.append({"odds": odds, "edge": e, "n_roi": (k * sd / e) ** 2, "n_clv": (k * sd_clv3 / e) ** 2})
    pd.DataFrame(need).to_csv(DATA / "bets_needed.csv", index=False)
    jdump({"mde": mde, "sd_clv_test3_holdout": sd_clv3}, "power.json")
    print(json.dumps(mde, indent=1))


# --------------------------------------------------------------------------------------------- fan charts
def fan():
    from edgelab.backtest.engine import bankroll_path
    rng = np.random.default_rng(SEED)
    rows, actual = [], []
    for name in ("test2", "test3"):
        b = load_ho(name)   # row order as written by the holdout run (same order as its bankroll paths)
        n = len(b)
        groups = [g.to_numpy() for _, g in b.groupby("week", sort=True).pl]
        units = {"bootstrap": np.empty((2000, n)), "market": None}
        per_week = np.mean([len(g) for g in groups])
        for s in range(2000):
            seq = np.concatenate([groups[i] for i in rng.integers(0, len(groups), int(n / per_week * 1.5) + 5)])
            while len(seq) < n:
                seq = np.concatenate([seq, groups[rng.integers(0, len(groups))]])
            units["bootstrap"][s] = seq[:n]
        pick = rng.integers(0, n, (2000, n))
        win = rng.random((2000, n)) < b.p_close.to_numpy()[pick]
        units["market"] = np.where(win, b.net_price.to_numpy()[pick] - 1, -1.0)
        for stake in (5.0, 0.30):
            for mode, U in units.items():
                bank = np.full(2000, 30.0)
                ruined = np.zeros(2000, bool)
                qs = [np.quantile(bank, [0.05, 0.25, 0.5, 0.75, 0.95])]
                for j in range(n):
                    ruined |= bank < stake - 1e-12
                    bank = np.where(ruined, bank, bank + stake * U[:, j])
                    qs.append(np.quantile(bank, [0.05, 0.25, 0.5, 0.75, 0.95]))
                qs = np.array(qs)
                for j in range(0, n + 1):
                    rows.append({"test": name, "stake": stake, "mode": mode, "bet": j, "q05": qs[j, 0], "q25": qs[j, 1],
                                 "q50": qs[j, 2], "q75": qs[j, 3], "q95": qs[j, 4]})
            pth = bankroll_path(b.pl.to_numpy(), stake, 30.0)
            path = pth["path"]
            actual.append(pd.DataFrame({"test": name, "stake": stake, "bet": np.arange(len(path)), "bankroll": path}))
    pd.DataFrame(rows).to_csv(DATA / "fan_quantiles.csv.gz", index=False)
    pd.concat(actual).to_csv(DATA / "actual_paths.csv", index=False)
    print("fan rows", len(rows))


def spa_size():
    """Size of the RC/SPA implementation under the least-favourable null (all means zero) and power under one signal."""
    from edgelab.backtest.stats import reality_check_spa
    n = 200
    rej = {"rc": 0, "spa": 0}
    for s in range(n):
        X = np.random.default_rng(SEED + s).normal(0, 1, (200, 20))
        r = reality_check_spa(X, n_boot=500, seed=s)
        rej["rc"] += r["rc_p"] < 0.05
        rej["spa"] += r["spa_p_consistent"] < 0.05
    jdump({"n_datasets": n, "T": 200, "K": 20, "n_boot": 500, "size_rc": rej["rc"] / n, "size_spa": rej["spa"] / n}, "spa_size.json")
    print(rej)


SECTIONS = {"spa_size": spa_size, "coverage": coverage, "dev_panels": dev_panels, "placebo": placebo, "holdout_x": holdout_x,
            "theory": theory, "power": power, "fan": fan}

if __name__ == "__main__":
    for s in (sys.argv[1:] or SECTIONS):
        SECTIONS[s]()
