"""Command-line entry point:  python -m edgelab <command>

  ingest    [--fetch] [--force] [--leagues E0 SP1 ...] [--seasons 2324 ...]
  validate  writes research/data_quality_report.md and the data_quality table
  features  [--scope development|live] builds and stores the as-of-kickoff feature table
"""
from __future__ import annotations

import argparse
import collections
import logging
import sys

from edgelab.database.db import connect
from edgelab.settings import get_settings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="edgelab")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("ingest")
    p.add_argument("--fetch", action="store_true", help="download missing files / refresh current season")
    p.add_argument("--force", action="store_true")
    p.add_argument("--leagues", nargs="*")
    p.add_argument("--seasons", nargs="*")
    sub.add_parser("validate")
    p = sub.add_parser("features")
    p.add_argument("--scope", default="development", choices=["development", "live"])
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    con = connect()

    if args.cmd == "ingest":
        from edgelab.ingestion.football_data import ingest_all
        res = ingest_all(con, args.leagues, args.seasons, fetch=args.fetch, force=args.force)
        print(dict(collections.Counter(r["status"] for r in res)))
        for r in res:
            if r["status"] in ("error", "missing_file"):
                print(r)
        return 1 if any(r["status"] == "error" for r in res) else 0
    if args.cmd == "validate":
        from edgelab.preprocessing.validation import run_validation, write_report
        rep = run_validation(con)
        out = get_settings().research_dir / "data_quality_report.md"
        write_report(rep, out)
        print(f"{int((rep.passed == 0).sum())} failed checks; report: {out}")
        return 0
    if args.cmd == "features":
        from edgelab.data.access import load_matches
        from edgelab.features.build import build_features, store_features
        m = load_matches(con, args.scope)
        f = build_features(m)
        store_features(con, f, table=f"features_{args.scope}")
        print(f"stored {len(f)} rows in features_{args.scope}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
