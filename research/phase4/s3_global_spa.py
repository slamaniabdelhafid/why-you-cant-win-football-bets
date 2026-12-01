"""Step 3: data-snooping adjustment over ALL strategy variants tried on development data (tally #2-#162).

Rebuilds the flat-stake bet sets of every counted variant exactly as the original scripts defined them
(Phase 3 C4: 56 model rules + 4 no-model baselines; E6: 16; E7: 13; Phase 4 Step 2: 72), forms weekly P/L
and weekly fair-CLV totals on the common calendar of development matchweeks (2012/13-2023/24), and runs
White's Reality Check and Hansen's SPA over the whole family. Variant #1 (Phase 1 descriptive) touched the
holdout seasons and is not re-run; its development part is E7's 1.10-1.30 Pinnacle-closing variant.
Fair CLV is only defined where a closing benchmark exists; E6/E7 closing-price variants have CLV = 0 by
construction against their own close and are excluded from the CLV family.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from p4common import CACHE, OUT, SEED, TOP5, dev_dataset
from c4_clv import MODELS, PRICES, THRESHOLDS, load_model, long_bets
from c3_compare import COLS
from c6_iterations import long_frame
from edgelab.backtest.stats import bonferroni_threshold, holm, reality_check_spa, weekly_matrix
from edgelab.data.market import market_probs, odds_matrix
from edgelab.evaluation.compare import cluster_dm, matchweek


def c4_variants(df):
    out = []
    for market in ("1X2", "OU25"):
        for pname, (bk, otype, first) in PRICES.items():
            first_m = max(first, "1920" if market == "OU25" else "1213")
            d = df[df.season >= first_m].copy()
            o_pre = odds_matrix(d, bk, otype, market)
            o_cs = odds_matrix(d, bk, "closing", market)
            p_close = market_probs(d, "pinnacle", "closing", market, "power")
            base = long_bets(d, market, None, o_pre, o_cs, p_close)
            out.append(base.assign(strategy=f"C4|{market}|{pname}|ALL"))
            for m in MODELS[market]:
                dm = d.merge(load_model(m, market), on="match_id", how="inner")
                idx = d.match_id.isin(dm.match_id).to_numpy()
                rows = long_bets(dm, market, dm[COLS[market]].to_numpy(), o_pre[idx], o_cs[idx], p_close[idx])
                for th in THRESHOLDS:
                    out.append(rows[rows.edge_pre > th].assign(strategy=f"C4|{market}|{pname}|{m}|{th}"))
    b = pd.concat(out, ignore_index=True)
    return b[["strategy", "week", "pl", "fair_clv"]]


def e6_e7_variants(df):
    out = []
    d0 = df[df.season >= "1213"]
    for m in ("elo_pi", "dc", "lgbm", "ens"):
        d = d0.merge(load_model(m, "1X2"), on="match_id")
        q = d[COLS["1X2"]].to_numpy()
        pc = market_probs(d, "pinnacle", "closing", "1X2", "power")
        for price, otype in (("pinnacle_close", "closing"), ("pinnacle_pre", "pre_closing")):
            o = odds_matrix(d, "pinnacle", otype, "1X2")
            mp = market_probs(d, "pinnacle", otype, "1X2", "power")
            L = long_frame(d, "1X2", {"o": o, "mp": mp, "q": q, "pc": pc}).dropna(subset=["o", "mp", "q"])
            for delta in (0.05, 0.10):
                b = L[(L.mp - L.q) > delta]
                clv = (b.o * b.pc - 1) if otype == "pre_closing" else np.nan
                out.append(pd.DataFrame({"strategy": f"E6|{m}|{price}|{delta}", "week": b.week,
                                         "pl": b.win * b.o - 1, "fair_clv": clv}))
    L = long_frame(d0, "1X2", {"o_pc": odds_matrix(d0, "pinnacle", "closing", "1X2"),
                               "o_ac": odds_matrix(d0, "market_avg", "closing", "1X2"),
                               "o_pp": odds_matrix(d0, "pinnacle", "pre_closing", "1X2"),
                               "p_c": market_probs(d0, "pinnacle", "closing", "1X2", "power")})
    for lo, hi in ((1.10, 1.20), (1.20, 1.30), (1.10, 1.30), (1.30, 1.50)):
        for price in ("o_pc", "o_ac", "o_pp"):
            b = L[(L[price] >= lo) & (L[price] <= hi)].dropna(subset=[price, "p_c"])
            if price == "o_ac":
                b = b[b.season >= "1920"]
            clv = (b[price] * b.p_c - 1) if price == "o_pp" else np.nan
            out.append(pd.DataFrame({"strategy": f"E7|{lo:.2f}-{hi:.2f}|{price}", "week": b.week,
                                     "pl": b.win * b[price] - 1, "fair_clv": clv}))
    d = d0.merge(load_model("ens", "1X2"), on="match_id")
    Lq = long_frame(d, "1X2", {"o_pp": odds_matrix(d, "pinnacle", "pre_closing", "1X2"),
                               "p_pre": market_probs(d, "pinnacle", "pre_closing", "1X2", "power"),
                               "p_c": market_probs(d, "pinnacle", "closing", "1X2", "power"),
                               "q": d[COLS["1X2"]].to_numpy()})
    b = Lq[(Lq.o_pp >= 1.10) & (Lq.o_pp <= 1.30) & (Lq.q > Lq.p_pre)].dropna(subset=["o_pp"])
    out.append(pd.DataFrame({"strategy": "E7|1.10-1.30|o_pp|ens_filter", "week": b.week,
                             "pl": b.win * b.o_pp - 1, "fair_clv": b.o_pp * b.p_c - 1}))
    return pd.concat(out, ignore_index=True)


def main():
    df = dev_dataset()
    top = df[df.league.isin(TOP5)]
    s2 = pd.read_pickle(CACHE / "p4_s2_bets.pkl")
    s2 = s2.assign(strategy="S2|" + s2.strategy, fair_clv=np.where(s2.price_type == "closing", np.nan, s2.fair_clv))
    allb = pd.concat([c4_variants(top), e6_e7_variants(top), s2[["strategy", "week", "pl", "fair_clv"]]],
                     ignore_index=True)
    allb["week"] = allb.week.astype(int)
    weeks = np.sort(np.unique(matchweek(df[df.season >= "1213"].match_date)))
    names = allb.strategy.unique()
    fam = pd.Series(names).str.split("|").str[0].value_counts().to_dict()
    per = []
    for s, b in allb.groupby("strategy", sort=False):
        r = cluster_dm(b.pl.to_numpy(float), b.week.to_numpy()) if len(b) > 1 else {"mean_diff": np.nan, "p_value": 1.0}
        c = b.fair_clv.dropna()
        rc = cluster_dm(c.to_numpy(float), b.week[c.index].to_numpy()) if len(c) > 1 else {"mean_diff": np.nan, "p_value": np.nan}
        per.append({"strategy": s, "n_bets": len(b), "roi": r["mean_diff"], "roi_p": r["p_value"],
                    "clv": rc["mean_diff"], "clv_p": rc["p_value"]})
    per = pd.DataFrame(per)
    per["roi_p_holm_all"] = holm(per.roi_p.fillna(1.0))
    ok_clv = per.clv_p.notna()
    per.loc[ok_clv, "clv_p_holm_all"] = holm(per.loc[ok_clv, "clv_p"])
    K_total = 161 + 1  # variants #2-#162 here, plus #1 (Phase 1)
    bonf = bonferroni_threshold(0.05, K_total)
    roi_res = reality_check_spa(weekly_matrix(allb, "pl", weeks=weeks), n_boot=2000, block=4, seed=SEED)
    clvb = allb.dropna(subset=["fair_clv"])
    clv_res = reality_check_spa(weekly_matrix(clvb, "fair_clv", weeks=weeks), n_boot=2000, block=4, seed=SEED)
    per.to_csv(OUT / "s3_all_variants.csv", index=False)
    spa = pd.DataFrame([{"metric": "ROI (weekly P/L)", **roi_res}, {"metric": "fair CLV", **clv_res}])
    spa.to_csv(OUT / "s3_global_spa.csv", index=False)
    pd.set_option("display.width", 250)
    top_roi = per[per.roi > 0].sort_values("roi_p").head(10)
    top_clv = per[per.clv > 0].sort_values("clv_p").head(15)
    lines = ["# Step 3: data-snooping adjustment over all variants tried (development data)", "",
             "Generated by research/phase4/s3_global_spa.py.", "",
             f"Variants rebuilt: {len(names)} ({fam}); S2 has 72 counted variants, one of which (OU25|P0.05|max_cap5) placed "
             f"no bets. With that and Phase 1 variant #1 the tally is {K_total}.",
             f"Bonferroni threshold over the whole tally: 0.05 / {K_total} = {bonf:.2e}.", "",
             f"Weekly calendar: {len(weeks)} development matchweeks (2012/13-2023/24); stationary bootstrap, mean "
             "block 4 weeks, 2,000 resamples.", "", "```", spa.round(4).to_string(index=False), "```", "",
             f"Variants with POSITIVE ROI and Holm p < 0.05 (over all {len(per)}): "
             f"{int(((per.roi > 0) & (per.roi_p_holm_all < 0.05)).sum())}; positive ROI with raw p < Bonferroni: "
             f"{int(((per.roi > 0) & (per.roi_p < bonf)).sum())}. (Significantly NEGATIVE ROI: "
             f"{int(((per.roi < 0) & (per.roi_p_holm_all < 0.05)).sum())}.)",
             f"Variants with positive CLV and CLV Holm p < 0.05: "
             f"{int(((per.clv > 0) & (per.clv_p_holm_all < 0.05)).sum())} "
             f"(all from family: {sorted(set(per[(per.clv > 0) & (per.clv_p_holm_all < 0.05)].strategy.str.split('|').str[0]))}).",
             "", "Best positive-ROI variants (raw p):", "", "```", top_roi.round(4).to_string(index=False), "```", "",
             "Best positive-CLV variants:", "", "```", top_clv.round(4).to_string(index=False), "```"]
    (OUT / "s3_global_spa.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
