"""C3: every model vs the closing market on identical development matches.

Benchmark: power-devigged Pinnacle closing odds (1X2: 2012/13-2023/24; O/U 2.5: 2019/20-2023/24).
For each model: log loss, Brier, RPS, ECE, calibration intercept/slope; paired per-match differences vs
market with matchweek-cluster bootstrap CI and cluster-robust DM test; by league and by season.
Information test: out-of-sample (season walk-forward) log-pooling blend of market + model vs
(a) the raw market and (b) a market-only recalibration fitted the same way; plus the full-period
blend weight b on the model with cluster-robust SE.
"""
from __future__ import annotations

import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common import CACHE, OUT, TOP5, dev_dataset  # noqa: E402
from edgelab.data.access import assert_no_holdout_targets  # noqa: E402
from edgelab.data.market import market_probs  # noqa: E402
from edgelab.evaluation.compare import matchweek, paired_compare  # noqa: E402
from edgelab.evaluation.metrics import (brier, calibration_slope, ece, log_loss, outcome_index,  # noqa: E402
                                        reliability_table, rps)
from edgelab.models.blend import LogPoolBlend  # noqa: E402

MODELS_1X2 = ["elo", "pi", "elo_pi", "dc", "lr", "lgbm", "ens"]
MODELS_OU = ["dc", "lr", "lgbm", "ens"]
COLS = {"1X2": ["pH", "pD", "pA"], "OU25": ["pO", "pU"]}
FIRST = {"1X2": "1213", "OU25": "1920"}


def load_preds(market):
    names = MODELS_1X2 if market == "1X2" else MODELS_OU
    out = {}
    for n in names:
        if n == "ens":
            continue
        p = CACHE / f"pred_{n}.pkl"
        if p.exists():
            d = pd.read_pickle(p)
            if all(c in d.columns for c in COLS[market]):
                out[n] = d[["match_id"] + COLS[market]]
    ens_members = [k for k in ("elo_pi", "dc", "lgbm") if k in out] if market == "1X2" else \
        [k for k in ("dc", "lgbm") if k in out]
    if len(ens_members) >= 2:
        base = out[ens_members[0]].set_index("match_id")
        acc = sum(out[k].set_index("match_id").reindex(base.index)[COLS[market]].to_numpy() for k in ens_members)
        out["ens"] = pd.DataFrame(acc / len(ens_members), columns=COLS[market]).assign(match_id=base.index.values)
    return out


def market_frame(df, market):
    d = df[df.season >= FIRST[market]].copy()
    P = market_probs(d, "pinnacle", "closing", market, "power")
    # fallback to market average where Pinnacle missing (rare in development seasons)
    P2 = market_probs(d, "market_avg", "closing", market, "power")
    miss = np.isnan(P).any(axis=1)
    P[miss] = P2[miss]
    d["bench_src"] = np.where(miss, "market_avg", "pinnacle")
    for j, c in enumerate(COLS[market]):
        d[f"m_{c}"] = P[:, j]
    return d[~np.isnan(P).any(axis=1)]


def metrics_row(P, y):
    a, b = calibration_slope(P, y)
    return {"log_loss": log_loss(P, y).mean(), "brier": brier(P, y).mean(), "rps": rps(P, y).mean(),
            "ece": ece(P, y), "cal_int": a, "cal_slope": b, "acc": (P.argmax(1) == y).mean()}


def blend_walk_forward(d, M, Q, y, seasons):
    """Season walk-forward: fit on all earlier evaluation seasons, predict the next."""
    Pb = np.full_like(M, np.nan)
    Pr = np.full_like(M, np.nan)
    for s in seasons[1:]:
        tr = (d.season < s).to_numpy()
        te = (d.season == s).to_numpy()
        if tr.sum() < 500 or te.sum() == 0:
            continue
        Pb[te] = LogPoolBlend(True).fit(M[tr], Q[tr], y[tr]).predict_proba(M[te], Q[te])
        Pr[te] = LogPoolBlend(False).fit(M[tr], None, y[tr]).predict_proba(M[te])
    return Pb, Pr


def reliability_plot(tables: dict, title, path):
    fig, axes = plt.subplots(1, len(next(iter(tables.values())).outcome.unique()), figsize=(13, 4.2))
    axes = np.atleast_1d(axes)
    for ax, oc in zip(axes, next(iter(tables.values())).outcome.unique()):
        for name, t in tables.items():
            tt = t[(t.outcome == oc) & (t.n >= 30)]
            ax.errorbar(tt.mean_pred, tt.obs_freq, yerr=1.96 * tt.se, marker="o", ms=3, capsize=2, label=name)
        ax.plot([0, 1], [0, 1], "k--", lw=0.8)
        ax.set_title(f"{title}: outcome {oc}")
        ax.set_xlabel("predicted probability")
        ax.set_ylabel("observed frequency")
        ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def run(market, leagues, tag, lines):
    df = dev_dataset()
    df = df[df.league.isin(leagues)]
    d = market_frame(df, market)
    preds = load_preds(market)
    for n, p in preds.items():
        d = d.merge(p.rename(columns={c: f"{n}_{c}" for c in COLS[market]}), on="match_id", how="inner")
    assert_no_holdout_targets(d)
    d = d.sort_values("match_date").reset_index(drop=True)
    y = outcome_index(d, market)
    cl = matchweek(d.match_date)
    M = d[[f"m_{c}" for c in COLS[market]]].to_numpy()
    seasons = sorted(d.season.unique())
    rows, by_lg, by_se, blends = [], [], [], []
    mrow = {"model": "MARKET", **metrics_row(M, y)}
    rows.append(mrow)
    ll_m, rps_m = log_loss(M, y), rps(M, y)
    rel = {"market": reliability_table(M, y, 10, COLS[market])}
    for n in preds:
        Q = d[[f"{n}_{c}" for c in COLS[market]]].to_numpy()
        ll_q, rps_q = log_loss(Q, y), rps(Q, y)
        t = paired_compare(ll_q, ll_m, cl, n_boot=2000)
        tr = paired_compare(rps_q, rps_m, cl, n_boot=2000)
        rows.append({"model": n, **metrics_row(Q, y), "dLL": t["mean_diff"], "dLL_lo": t["ci_low"],
                     "dLL_hi": t["ci_high"], "dLL_p": t["p_value"], "dRPS": tr["mean_diff"], "dRPS_p": tr["p_value"]})
        dd = pd.DataFrame({"league": d.league, "season": d.season, "d": ll_q - ll_m})
        by_lg.append(dd.groupby("league").d.agg(["mean", "count"]).assign(model=n))
        by_se.append(dd.groupby("season").d.mean().rename(n))
        # information test
        Pb, Pr = blend_walk_forward(d, M, Q, y, seasons)
        ok = ~np.isnan(Pb).any(axis=1)
        tb = paired_compare(log_loss(Pb[ok], y[ok]), ll_m[ok], cl[ok], n_boot=2000)
        tbr = paired_compare(log_loss(Pb[ok], y[ok]), log_loss(Pr[ok], y[ok]), cl[ok], n_boot=2000)
        full = LogPoolBlend(True).fit(M, Q, y, cl)
        blends.append({"model": n, "n_oos": int(ok.sum()), "oos_blend_minus_market": tb["mean_diff"],
                       "ci": f"[{tb['ci_low']:+.5f}, {tb['ci_high']:+.5f}]", "p_vs_market": tb["p_value"],
                       "oos_blend_minus_recal": tbr["mean_diff"],
                       "ci_recal": f"[{tbr['ci_low']:+.5f}, {tbr['ci_high']:+.5f}]", "p_vs_recal": tbr["p_value"],
                       "full_a": full.a, "full_b": full.b, "full_b_se": full.b_se, "full_b_z": full.b / full.b_se})
        if n in ("dc", "lgbm", "elo_pi"):
            rel[n] = reliability_table(Q, y, 10, COLS[market])
    res = pd.DataFrame(rows)
    bl = pd.DataFrame(blends)
    lg = pd.concat(by_lg).reset_index().pivot(index="league", columns="model", values="mean")
    se = pd.concat(by_se, axis=1)
    res.to_csv(OUT / f"c3_{market}_{tag}_models.csv", index=False)
    bl.to_csv(OUT / f"c3_{market}_{tag}_blend.csv", index=False)
    lg.to_csv(OUT / f"c3_{market}_{tag}_by_league.csv")
    se.to_csv(OUT / f"c3_{market}_{tag}_by_season.csv")
    reliability_plot(rel, f"{market} {tag}", OUT / f"c3_reliability_{market}_{tag}.png")
    src = d.bench_src.value_counts().to_dict()
    lines += [f"## {market}: {tag} (n = {len(d)}, seasons {seasons[0]}-{seasons[-1]}, benchmark source {src})", "",
              "### Scores (lower is better except accuracy); Δ = model - market, matchweek-cluster 95% CI", "",
              "| model | log loss | Brier | RPS | ECE | cal slope | acc | ΔLL [95% CI] | p | ΔRPS | p |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res.itertuples():
        if r.model == "MARKET":
            lines.append(f"| **market** | {r.log_loss:.5f} | {r.brier:.5f} | {r.rps:.5f} | {r.ece:.4f} | "
                         f"{r.cal_slope:.3f} | {r.acc:.3f} | | | | |")
        else:
            lines.append(f"| {r.model} | {r.log_loss:.5f} | {r.brier:.5f} | {r.rps:.5f} | {r.ece:.4f} | "
                         f"{r.cal_slope:.3f} | {r.acc:.3f} | {r.dLL:+.5f} [{r.dLL_lo:+.5f}, {r.dLL_hi:+.5f}] | "
                         f"{r.dLL_p:.2g} | {r.dRPS:+.5f} | {r.dRPS_p:.2g} |")
    lines += ["", "### Information test (out-of-sample season walk-forward blends)", "",
              "| model | n | blend − market ΔLL [CI] | p | blend − recalibrated market ΔLL [CI] | p | "
              "full-period weight b (SE, z) |", "|---|---|---|---|---|---|---|"]
    for r in bl.itertuples():
        lines.append(f"| {r.model} | {r.n_oos} | {r.oos_blend_minus_market:+.5f} {r.ci} | {r.p_vs_market:.2g} | "
                     f"{r.oos_blend_minus_recal:+.5f} {r.ci_recal} | {r.p_vs_recal:.2g} | "
                     f"{r.full_b:.3f} ({r.full_b_se:.3f}, {r.full_b_z:.2f}) |")
    lines += ["", "### Mean ΔLL (model − market) by league", "", "```", lg.round(4).to_string(), "```", "",
              "### Mean ΔLL (model − market) by season", "", "```", se.round(4).to_string(), "```", ""]
    print("\n".join(lines[-40:]))


def main():
    lines = ["# C3: models vs closing market (development data, out-of-sample walk-forward predictions)",
             "", "Generated by research/phase3/c3_compare.py. Benchmark = power-devigged Pinnacle closing "
             "(market-average closing fallback).", ""]
    for market in ("1X2", "OU25"):
        for leagues, tag in ((TOP5, "top5"), (["E1", "N1", "P1"], "expansion")):
            run(market, leagues, tag, lines)
    (OUT / "c3_summary.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
