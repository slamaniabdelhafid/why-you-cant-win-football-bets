"""C1: Which margin-removal method gives the best-calibrated probabilities? (development data only)

For each (bookmaker, market, period) set, all methods are scored on the SAME matches:
log loss, Brier, RPS, ECE, calibration slope; paired cluster tests vs proportional; and
favourite/longshot reliability by odds bucket (one-vs-rest over every priced outcome).
Output: research/phase3/results/c1_*.csv and c1_summary.md
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from common import OUT, TOP5, dev_dataset, fmt
from edgelab.data.market import odds_matrix
from edgelab.evaluation.compare import matchweek, paired_compare
from edgelab.evaluation.metrics import calibration_slope, ece, log_loss, brier, rps, outcome_index
from edgelab.odds.margin import METHODS, remove_margin

SETS = [  # (label, bookmaker, market, first_season)
    ("pinnacle_close_1x2", "pinnacle", "1X2", "1213"),
    ("avg_close_1x2", "market_avg", "1X2", "1920"),
    ("b365_close_1x2", "bet365", "1X2", "1920"),
    ("pinnacle_close_ou", "pinnacle", "OU25", "1920"),
    ("avg_close_ou", "market_avg", "OU25", "1920"),
    ("pinnacle_pre_1x2", "pinnacle", "1X2", "1213"),
]
ODDS_BUCKETS = [1.0, 1.3, 1.6, 2.0, 2.6, 3.5, 5.0, 8.0, 15.0, 1000]


def evaluate_set(df, label, bk, market, first, leagues, tag):
    d = df[(df.season >= first) & df.league.isin(leagues)].copy()
    otype = "pre_closing" if "_pre_" in label else "closing"
    O = odds_matrix(d, bk, otype, market)
    ok = ~np.isnan(O).any(axis=1)
    d, O = d[ok], O[ok]
    y = outcome_index(d, market)
    cl = matchweek(d.match_date)
    probs = {m: remove_margin(O, m) for m in METHODS}
    # additive can produce NaN rows (negative probs); score all methods on the common set
    common = np.all([~np.isnan(p).any(axis=1) for p in probs.values()], axis=0)
    rows, rel = [], []
    base_ll = log_loss(probs["proportional"][common], y[common])
    base_rps = rps(probs["proportional"][common], y[common])
    for m, P in probs.items():
        P, yy = P[common], y[common]
        ll, r = log_loss(P, yy), rps(P, yy)
        a, b = calibration_slope(P, yy)
        t_ll = paired_compare(ll, base_ll, cl[common], n_boot=1000)
        t_rps = paired_compare(r, base_rps, cl[common], n_boot=1000)
        rows.append({"set": label, "leagues": tag, "method": m, "n": int(common.sum()),
                     "n_dropped_additive": int((~common).sum()), "log_loss": ll.mean(),
                     "brier": brier(P, yy).mean(), "rps": r.mean(), "ece": ece(P, yy), "cal_intercept": a,
                     "cal_slope": b, "dLL_vs_prop": t_ll["mean_diff"], "dLL_ci_low": t_ll["ci_low"],
                     "dLL_ci_high": t_ll["ci_high"], "dLL_p": t_ll["p_value"], "dRPS_vs_prop": t_rps["mean_diff"],
                     "dRPS_p": t_rps["p_value"]})
        # favourite-longshot reliability: every priced outcome, bucketed by its decimal odds
        Oc = O[common]
        hit = np.zeros_like(P)
        hit[np.arange(len(yy)), yy] = 1
        b_idx = np.digitize(Oc.reshape(-1), ODDS_BUCKETS) - 1
        flat = pd.DataFrame({"bucket": b_idx, "p": P.reshape(-1), "hit": hit.reshape(-1)})
        g = flat.groupby("bucket").agg(n=("hit", "size"), mean_p=("p", "mean"), freq=("hit", "mean"))
        g["se"] = np.sqrt(g.mean_p * (1 - g.mean_p) / g.n)
        g["z"] = (g.freq - g.mean_p) / g.se
        g["odds_range"] = [f"{ODDS_BUCKETS[i]:.1f}-{ODDS_BUCKETS[i + 1]:.1f}" for i in g.index]
        g["set"], g["method"], g["leagues"] = label, m, tag
        rel.append(g.reset_index())
    return pd.DataFrame(rows), pd.concat(rel)


def main():
    df = dev_dataset()
    allres, allrel = [], []
    for leagues, tag in ((TOP5, "top5"), (["E1", "N1", "P1"], "expansion")):
        for label, bk, market, first in SETS:
            r, rel = evaluate_set(df, label, bk, market, first, leagues, tag)
            allres.append(r)
            allrel.append(rel)
            print(r[["set", "leagues", "method", "n", "log_loss", "rps", "ece", "cal_slope", "dLL_vs_prop", "dLL_p"]]
                  .to_string(index=False))
    res, rel = pd.concat(allres), pd.concat(allrel)
    res.to_csv(OUT / "c1_margin_methods.csv", index=False)
    rel.to_csv(OUT / "c1_flb_reliability.csv", index=False)

    # sharpness of different books on identical matches (top5, 2019/20-2023/24, method = shin for 1X2)
    d = df[(df.season >= "1920") & df.league.isin(TOP5)]
    books = {}
    for market, method in (("1X2", "shin"), ("OU25", "proportional")):
        mats = {bk: odds_matrix(d, bk, "closing", market) for bk in ("pinnacle", "market_avg", "bet365", "market_max")}
        ok = np.all([~np.isnan(v).any(axis=1) for v in mats.values()], axis=0)
        y = outcome_index(d[ok], market)
        cl = matchweek(d[ok].match_date)
        base = log_loss(remove_margin(mats["pinnacle"][ok], method), y)
        for bk, O in mats.items():
            ll = log_loss(remove_margin(O[ok], method), y)
            t = paired_compare(ll, base, cl, n_boot=1000)
            books[(market, bk)] = {"n": int(ok.sum()), "log_loss": ll.mean(), "d_vs_pinnacle": t["mean_diff"],
                                   "ci": (t["ci_low"], t["ci_high"]), "p": t["p_value"]}
    bk_df = pd.DataFrame(books).T
    bk_df.to_csv(OUT / "c1_book_sharpness.csv")
    print(bk_df.to_string())

    # write markdown summary
    lines = ["# C1 margin-removal results (generated by research/phase3/c1_margin_removal.py)", ""]
    for (s, tag), g in res.groupby(["set", "leagues"], sort=False):
        lines += [f"## {s} ({tag}, n={g.n.iloc[0]})", "",
                  "| method | log loss | Brier | RPS | ECE | cal. slope | ΔLL vs prop [95% CI] | p |",
                  "|---|---|---|---|---|---|---|---|"]
        for r in g.sort_values("log_loss").itertuples():
            lines.append(f"| {r.method} | {r.log_loss:.5f} | {r.brier:.5f} | {r.rps:.5f} | {r.ece:.4f} | "
                         f"{r.cal_slope:.3f} | {r.dLL_vs_prop:+.5f} [{r.dLL_ci_low:+.5f}, {r.dLL_ci_high:+.5f}] | "
                         f"{r.dLL_p:.3g} |")
        lines.append("")
    lines += ["## Book sharpness on identical matches (top 5, 2019/20-2023/24)", "", "```", bk_df.to_string(), "```", ""]
    fl = rel[(rel.leagues == "top5") & (rel.set == "pinnacle_close_1x2")].pivot_table(
        index="odds_range", columns="method", values="z", sort=False)
    nn = rel[(rel.leagues == "top5") & (rel.set == "pinnacle_close_1x2") & (rel.method == "shin")].set_index("odds_range")
    lines += ["## Favourite-longshot: (observed - predicted)/SE by odds bucket, Pinnacle closing 1X2 top5", "",
              "```", fl.join(nn[["n", "freq"]]).round(2).to_string(), "```", ""]
    (OUT / "c1_summary.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
