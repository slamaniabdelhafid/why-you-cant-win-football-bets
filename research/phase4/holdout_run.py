"""THE pre-registered holdout evaluation (docs/PREREGISTRATION.md). Runs once.

    python holdout_run.py --dry-run   # rehearsal on development seasons 2022/23 + 2023/24 (no holdout access)
    python holdout_run.py             # the real run: needs the pre-registered unlock (config/holdout.yaml);
                                      # refuses to run twice (results/holdout/RUN_COMPLETE)

Everything decided in advance lives in PREREG below and in strategies.py / frozen_pipeline.py.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy import stats

from p4common import CACHE, OUT, ROOT, SEED, TOP5, dev_dataset
from frozen_pipeline import predict
from strategies import SPORTSBOOKS, benchmark_close, disagreement_bets, soft_consensus_bets
from edgelab.backtest.engine import add_returns, historical_paths, monte_carlo, stake_rules, summarise, validate_bets
from edgelab.data.access import assert_evaluable, holdout_seasons, load_matches
from edgelab.data.market import ODDS_SPECS, attach_odds, market_probs
from edgelab.database.db import connect
from edgelab.evaluation.compare import cluster_bootstrap_ci, cluster_dm, matchweek, paired_compare
from edgelab.evaluation.metrics import log_loss, outcome_index
from edgelab.models.blend import LogPoolBlend

PREREG = {
    "family_alpha_one_sided": 0.05,          # Holm across the ACTIVE tests
    "test1": {"leagues": TOP5, "market": "1X2", "b_failure_upper": 0.25},
    "test2": {"leagues": TOP5, "delta": 0.10, "clv_failure_upper": 0.01},
    "test3_active": True,                    # added by user decision before unlocking (PREREGISTRATION.md §4 amendment)
    "test3": {"leagues": ["E0", "SP1", "I1", "D1", "F1", "E1", "N1", "P1"], "tau": 0.0, "clv_failure_upper": 0.01},
}
DRY_TARGETS = ["2223", "2324"]


def file_sha256(path) -> str:
    """SHA-256 of a file with line endings normalised to LF (git on Windows may check out CRLF)."""
    return hashlib.sha256(open(path, "rb").read().replace(b"\r\n", b"\n")).hexdigest()


def verify_frozen_files() -> dict:
    """Every file listed in the pre-registration's frozen-files table must match its SHA-256 exactly."""
    doc = (ROOT / "docs" / "PREREGISTRATION.md").read_text(encoding="utf-8")
    rows = re.findall(r"\| `([^`]+)` \| `([0-9a-f]{64})` \|", doc)
    if not rows:
        raise SystemExit("no frozen-file hashes found in docs/PREREGISTRATION.md")
    bad = {}
    for rel, want in rows:
        got = file_sha256(ROOT / rel)
        if got != want:
            bad[rel] = got
    return {"checked": len(rows), "mismatches": bad}


def one_sided_mean_test(x, w):
    """H1: mean > 0. Cluster-robust t with G-1 df; two-sided 95% cluster-bootstrap CI for reporting."""
    x, w = np.asarray(x, float), np.asarray(w)
    ok = ~np.isnan(x)
    t = cluster_dm(x[ok], w[ok])
    p1 = float(stats.t.sf(t["t"], df=t["clusters"] - 1))
    lo, hi = cluster_bootstrap_ci(x[ok], w[ok], 2000, SEED)
    return {"mean": t["mean_diff"], "se": t["se"], "t": t["t"], "p_one_sided": p1, "ci_lo": lo, "ci_hi": hi,
            "n": int(ok.sum()), "clusters": t["clusters"]}


def load(dry: bool):
    if dry:
        d = dev_dataset()
        targets = DRY_TARGETS
        con = connect()
        extra = [(bk, "1X2", ot) for bk in SPORTSBOOKS for ot in ("pre_closing", "closing")]
        from edgelab.data.access import load_odds_wide
        w = load_odds_wide(con, d.match_id, [s for s in extra if s[0] not in ("bet365",)])
        d = d.merge(w, on="match_id", how="left")
        return d, d, targets
    con = connect()
    m = load_matches(con, "holdout")                       # raises HoldoutLockedError unless unlocked
    targets = holdout_seasons()
    specs = list(ODDS_SPECS) + [(bk, "1X2", ot) for bk in SPORTSBOOKS if bk != "bet365"
                                for ot in ("pre_closing", "closing")]
    d = attach_odds(con, m, specs)
    return m, d, targets


def test1(d, preds, out):
    p = PREREG["test1"]
    x = d[d.league.isin(p["leagues"])].merge(preds, on="match_id", how="inner").reset_index(drop=True)
    M, src = benchmark_close(x, "1X2")
    Q = x[["ens_pH", "ens_pD", "ens_pA"]].to_numpy()
    ok = ~np.isnan(M).any(axis=1) & ~np.isnan(Q).any(axis=1)
    x, M, Q, src = x[ok].reset_index(drop=True), M[ok], Q[ok], src[ok]
    y = outcome_index(x, "1X2")
    cl = matchweek(x.match_date)
    bl = LogPoolBlend(True).fit(M, Q, y, cl)
    z = bl.b / bl.b_se
    res = {"n_matches": len(x), "benchmark_sources": pd.Series(src).value_counts().to_dict(),
           "b": bl.b, "b_se": bl.b_se, "z": z, "p_one_sided": float(stats.norm.sf(z)),
           "b_ci95": [bl.b - 1.959964 * bl.b_se, bl.b + 1.959964 * bl.b_se], "a": bl.a}
    # descriptive secondaries (no alpha spent)
    t = paired_compare(log_loss(Q, y), log_loss(M, y), cl, 2000, SEED)
    res["raw_dLL_ens_minus_market"] = {k: t[k] for k in ("mean_diff", "ci_low", "ci_high", "p_value")}
    fz = json.loads((OUT / "frozen_blend.json").read_text())
    fb, fr = LogPoolBlend(True), LogPoolBlend(False)
    fb.theta_, fb.K_ = np.array(fz["blend_theta"]), 3
    fr.theta_, fr.K_ = np.array(fz["recal_theta"]), 3
    t2 = paired_compare(log_loss(fb.predict_proba(M, Q), y), log_loss(fr.predict_proba(M), y), cl, 2000, SEED)
    res["frozen_blend_minus_frozen_recal"] = {k: t2[k] for k in ("mean_diff", "ci_low", "ci_high", "p_value")}
    seg = pd.DataFrame({"src": src, "d": log_loss(Q, y) - log_loss(M, y)}).groupby("src").d.agg(["mean", "count"])
    res["raw_dLL_by_benchmark_source"] = seg.round(5).to_dict("index")
    # market sharpness on common matches (descriptive; pre-registered as part of test 1 secondaries)
    sharp = {}
    for book in ("pinnacle", "betfair_exchange", "market_avg"):
        P = market_probs(x, book, "closing", "1X2", "power")
        sharp[book] = P
    common = np.all([~np.isnan(P).any(axis=1) for P in sharp.values()], axis=0)
    res["sharpness_common_matches"] = {"n": int(common.sum()), **{b: float(log_loss(P[common], y[common]).mean())
                                                                   for b, P in sharp.items()}} if common.any() else {}
    # O/U 2.5 descriptive
    MO, _ = benchmark_close(x, "OU25")
    QO = x[["ens_pO", "ens_pU"]].to_numpy()
    k = ~np.isnan(MO).any(axis=1) & ~np.isnan(QO).any(axis=1)
    yo = outcome_index(x, "OU25")
    to = paired_compare(log_loss(QO[k], yo[k]), log_loss(MO[k], yo[k]), cl[k], 2000, SEED)
    res["ou25_raw_dLL_ens_minus_market"] = {"n": int(k.sum()), **{kk: to[kk] for kk in ("mean_diff", "ci_low", "ci_high")}}
    return res


def betting_test(b, failure_upper, name, out):
    validate_bets(b, allow_holdout=not ARGS.dry_run)
    b = add_returns(b)
    b.to_csv(out / f"{name}_bets.csv", index=False)
    clv = one_sided_mean_test(b.fair_clv, b.week)
    s = summarise(b, 2000, SEED)
    paths = historical_paths(b)
    mc = [monte_carlo(b, r, max(len(b), 1), 2000, mode, seed=SEED) for r in stake_rules() for mode in ("bootstrap", "market")]
    pd.DataFrame(mc).to_csv(out / f"{name}_monte_carlo.csv", index=False)
    paths.to_csv(out / f"{name}_paths.csv", index=False)
    return {"n_bets": len(b), "clv_test": clv, "summary": s, "failure_upper": failure_upper,
            "close_sources": b.close_source.value_counts().to_dict(),
            "price_books": b.price_book.value_counts().to_dict(),
            "by_season": b.groupby("season").agg(n=("pl", "size"), roi=("pl", "mean"), clv=("fair_clv", "mean"))
            .round(5).to_dict("index")}


def holm_decide(results):
    a = PREREG["family_alpha_one_sided"]
    ps = {k: (v["p_one_sided"] if k == "test1" else v["clv_test"]["p_one_sided"]) for k, v in results.items()}
    order = sorted(ps, key=ps.get)
    m, adj, running = len(order), {}, 0.0
    for i, k in enumerate(order):
        running = max(running, min(1.0, (m - i) * ps[k]))
        adj[k] = running
    verdict = {}
    for k, v in results.items():
        if adj[k] < a:
            verdict[k] = "SUCCESS"
        else:
            upper = v["b_ci95"][1] if k == "test1" else v["clv_test"]["ci_hi"]
            lim = PREREG["test1"]["b_failure_upper"] if k == "test1" else v["failure_upper"]
            verdict[k] = "FAILURE" if upper < lim else "INCONCLUSIVE"
    return adj, verdict


def main():
    out = OUT / ("dryrun" if ARGS.dry_run else "holdout")
    out.mkdir(parents=True, exist_ok=True)
    marker = out / "RUN_COMPLETE"
    if marker.exists() and not ARGS.dry_run:
        raise SystemExit("The pre-registered holdout run has already been completed. It runs once.")
    frozen = verify_frozen_files() if (ROOT / "docs" / "PREREGISTRATION.md").exists() else {"checked": 0}
    if not ARGS.dry_run and (frozen["checked"] == 0 or frozen["mismatches"]):
        raise SystemExit(f"frozen files differ from the pre-registration: {frozen}")
    print("frozen-file check:", frozen)
    m, d, targets = load(ARGS.dry_run)
    tgt = d[d.season.isin(targets) & d.ftr.notna()].copy()
    if not ARGS.dry_run:
        assert_evaluable(tgt, allow_holdout=True)
    cache = CACHE / "p4_pseudo_holdout_preds.pkl"
    preds = pd.read_pickle(cache) if (ARGS.dry_run and cache.exists()) else predict(m, targets)
    preds.to_pickle(out / "predictions.pkl")
    results = {"test1": test1(tgt, preds, out)}
    t2 = tgt[tgt.league.isin(PREREG["test2"]["leagues"])].reset_index(drop=True)
    q = t2[["match_id"]].merge(preds, on="match_id", how="left")[["elo_pi_pH", "elo_pi_pD", "elo_pi_pA"]].to_numpy()
    results["test2"] = betting_test(disagreement_bets(t2, q, PREREG["test2"]["delta"]),
                                    PREREG["test2"]["clv_failure_upper"], "test2", out)
    if PREREG["test3_active"]:
        t3 = tgt[tgt.league.isin(PREREG["test3"]["leagues"])].reset_index(drop=True)
        results["test3"] = betting_test(soft_consensus_bets(t3, PREREG["test3"]["tau"]),
                                        PREREG["test3"]["clv_failure_upper"], "test3", out)
    adj, verdict = holm_decide(results)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    report = {"mode": "dry-run (development seasons)" if ARGS.dry_run else "HOLDOUT", "targets": targets,
              "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "git_head": commit,
              "frozen_file_check": frozen, "prereg": PREREG, "holm_adjusted_p": adj, "verdict": verdict, "results": results}
    (out / "results.json").write_text(json.dumps(report, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    if not ARGS.dry_run:
        marker.write_text(report["run_at_utc"])
    print(json.dumps({"verdict": verdict, "holm_adjusted_p": adj}, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ARGS = ap.parse_args()
    main()
