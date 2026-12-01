"""Rebuild the per-bet tables of the pre-registered run from the downloaded Football-Data.co.uk files.

The bet tables contain bookmaker prices from Football-Data.co.uk, whose terms grant no redistribution rights, so they
are not distributed with the repository. This script regenerates them with exactly the frozen code path of
holdout_run.py (load -> frozen_pipeline.predict -> strategies.* -> engine.add_returns), and compares their SHA-256 with
results/holdout/BET_TABLES_SHA256.txt. It computes no test statistic.

    python -m edgelab ingest --fetch                      # 1. download the source files (from the repository root)
    python rebuild_bet_tables.py --dry-run                # 2a. development rehearsal seasons (no holdout access)
    python rebuild_bet_tables.py                          # 2b. holdout tables: needs the pre-registered unlock in
                                                          #     config/holdout.yaml (PREREGISTRATION.md section 7);
                                                          #     every access is logged to research/holdout_access.log

Output: research/phase4/results/{holdout,dryrun}/test*_bets.csv (gitignored) and a hash comparison.
"""
from __future__ import annotations

import argparse
import hashlib

import pandas as pd

import holdout_run as hr
from frozen_pipeline import predict
from p4common import CACHE, OUT
from strategies import disagreement_bets, soft_consensus_bets
from edgelab.backtest.engine import add_returns, validate_bets


def sha(path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main(dry: bool):
    out = OUT / ("dryrun" if dry else "holdout")
    out.mkdir(parents=True, exist_ok=True)
    m, d, targets = hr.load(dry)
    tgt = d[d.season.isin(targets) & d.ftr.notna()].copy()
    cache = CACHE / "p4_pseudo_holdout_preds.pkl"
    preds = pd.read_pickle(cache) if (dry and cache.exists()) else predict(m, targets)
    p = hr.PREREG
    t2 = tgt[tgt.league.isin(p["test2"]["leagues"])].reset_index(drop=True)
    q = t2[["match_id"]].merge(preds, on="match_id", how="left")[["elo_pi_pH", "elo_pi_pD", "elo_pi_pA"]].to_numpy()
    tables = {"test2": disagreement_bets(t2, q, p["test2"]["delta"])}
    if not dry:   # the dry run was rehearsed before test 3 was added, so it has no test-3 table
        t3 = tgt[tgt.league.isin(p["test3"]["leagues"])].reset_index(drop=True)
        tables["test3"] = soft_consensus_bets(t3, p["test3"]["tau"])
    want = {}
    for line in (OUT / "holdout" / "BET_TABLES_SHA256.txt").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            h, rel = line.split()
            want[rel.split("results/")[1]] = h
    ok = True
    for name, b in tables.items():
        validate_bets(b, allow_holdout=not dry)
        f = out / f"{name}_bets.csv"
        add_returns(b).to_csv(f, index=False)
        key = f"{out.name}/{name}_bets.csv"
        match = sha(f) == want.get(key)
        ok &= match
        print(f"{key}: {len(b)} bets, sha256 {'MATCHES' if match else 'DIFFERS from'} the published value")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    main(ap.parse_args().dry_run)
