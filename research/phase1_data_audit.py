"""Phase 1 data audit for football-data.co.uk files.

Reads every downloaded CSV under data/raw/football_data/<season>/<league>.csv and
reports, per league and season: row counts, parse problems, and the fraction of
rows with non-null values for the columns we intend to build on. Also checks
odds sanity (odds > 1, overround in a plausible range).

Usage:  .venv/Scripts/python.exe research/phase1_data_audit.py
Output: research/phase1_coverage.csv and a printed summary.
"""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "football_data"
OUT = ROOT / "research" / "phase1_coverage.csv"

# Column groups we care about. A group "exists" if every column in it is non-null.
GROUPS = {
    "result": ["FTHG", "FTAG", "FTR"],
    "kickoff_time": ["Time"],
    "shots": ["HS", "AS", "HST", "AST"],
    "xg": ["HxG", "AxG"],
    "pin_open_1x2": ["PSH", "PSD", "PSA"],
    "pin_close_1x2": ["PSCH", "PSCD", "PSCA"],
    "b365_close_1x2": ["B365CH", "B365CD", "B365CA"],
    "avg_close_1x2": ["AvgCH", "AvgCD", "AvgCA"],
    "max_close_1x2": ["MaxCH", "MaxCD", "MaxCA"],
    "bfe_close_1x2": ["BFECH", "BFECD", "BFECA"],
    "avg_open_1x2": ["AvgH", "AvgD", "AvgA"],
    "pin_close_ou25": ["PC>2.5", "PC<2.5"],
    "b365_close_ou25": ["B365C>2.5", "B365C<2.5"],
    "avg_close_ou25": ["AvgC>2.5", "AvgC<2.5"],
    "bfe_close_ou25": ["BFEC>2.5", "BFEC<2.5"],
    "avg_open_ou25": ["Avg>2.5", "Avg<2.5"],
    "bb_open_ou25": ["BbAv>2.5", "BbAv<2.5"],
}

OVERROUND_SETS = {
    "pin_close_1x2": ["PSCH", "PSCD", "PSCA"],
    "avg_close_1x2": ["AvgCH", "AvgCD", "AvgCA"],
    "b365_close_1x2": ["B365CH", "B365CD", "B365CA"],
    "bfe_close_1x2": ["BFECH", "BFECD", "BFECA"],
    "avg_close_ou25": ["AvgC>2.5", "AvgC<2.5"],
}


def read_fd_csv(path: Path) -> pd.DataFrame:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    df = pd.read_csv(io.StringIO(text), on_bad_lines="warn")
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
    df = df.dropna(how="all")
    return df


def audit_file(season: str, league: str, path: Path) -> dict:
    rec: dict = {"season": season, "league": league}
    try:
        df = read_fd_csv(path)
    except Exception as exc:  # noqa: BLE001 - audit must not crash
        rec["error"] = repr(exc)
        return rec
    rec["rows"] = len(df)
    rec["n_cols"] = df.shape[1]
    dates = pd.to_datetime(df.get("Date"), dayfirst=True, errors="coerce", format="mixed")
    rec["bad_dates"] = int(dates.isna().sum())
    rec["first_date"] = dates.min()
    rec["last_date"] = dates.max()
    rec["dup_fixtures"] = int(df.duplicated(["HomeTeam", "AwayTeam"]).sum())
    rec["n_teams"] = int(pd.concat([df["HomeTeam"], df["AwayTeam"]]).nunique())
    for g, cols in GROUPS.items():
        if all(c in df.columns for c in cols):
            rec[g] = float(df[cols].notna().all(axis=1).mean())
        else:
            rec[g] = 0.0
    for g, cols in OVERROUND_SETS.items():
        if all(c in df.columns for c in cols):
            o = df[cols].apply(pd.to_numeric, errors="coerce")
            valid = o.notna().all(axis=1)
            rec[f"bad_odds_{g}"] = int(((o <= 1.0) & o.notna()).any(axis=1).sum())
            ovr = (1.0 / o[valid]).sum(axis=1)
            rec[f"overround_{g}"] = float(ovr.median()) if len(ovr) else np.nan
            rec[f"ovr_out_of_range_{g}"] = int(((ovr < 1.0) | (ovr > 1.25)).sum())
    return rec


def main() -> None:
    recs = []
    for season_dir in sorted(RAW.iterdir()):
        for f in sorted(season_dir.glob("*.csv")):
            recs.append(audit_file(season_dir.name, f.stem, f))
    cov = pd.DataFrame(recs)
    cov.to_csv(OUT, index=False)

    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 400)
    show = ["rows", "bad_dates", "dup_fixtures", "kickoff_time", "shots", "xg",
            "pin_close_1x2", "avg_close_1x2", "b365_close_1x2", "bfe_close_1x2",
            "pin_close_ou25", "avg_close_ou25", "avg_open_ou25", "bb_open_ou25"]
    for lg, g in cov.groupby("league"):
        print(f"\n===== {lg}")
        print(g.set_index("season")[show].round(2).to_string())
    print("\nErrors:", cov["error"].dropna().tolist() if "error" in cov else [])
    oc = [c for c in cov.columns if c.startswith("overround_")]
    print("\nMedian overround by league (all seasons):")
    print(cov.groupby("league")[oc].median().round(4).to_string())
    bc = [c for c in cov.columns if c.startswith("bad_odds_") or c.startswith("ovr_out")]
    print("\nTotal bad odds / out-of-range overround rows:")
    print(cov[bc].sum().to_string())


if __name__ == "__main__":
    main()
