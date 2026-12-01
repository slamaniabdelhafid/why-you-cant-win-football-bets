"""football-data.co.uk ingestion: download (polite, cached), parse (column-tolerant), upsert (idempotent).

Odds semantics (see docs/DATA_SOURCES.md):
  * columns with a 'C' after the bookmaker code are CLOSING odds;
  * columns without it are PRE-CLOSING odds (collected Fri/Tue afternoon by the source);
  * neither has a timestamp -> observed_at_utc stays NULL.
"""
from __future__ import annotations

import csv
import hashlib
import io
import logging
import re
import sqlite3
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from edgelab.database.db import utcnow
from edgelab.preprocessing.teams import canonical_team
from edgelab.settings import get_settings

log = logging.getLogger(__name__)
SOURCE = "football-data.co.uk"

# Bookmaker code -> canonical name. Longest codes first matters for regex alternation.
BOOKMAKERS = {
    "1XB": "1xbet", "B365": "bet365", "BFD": "betfred", "BFE": "betfair_exchange", "BMGM": "betmgm",
    "BF": "betfair", "BV": "betvictor", "BW": "betandwin", "CL": "coral", "GB": "gamebookers",
    "IW": "interwetten", "LB": "ladbrokes", "PS": "pinnacle", "PP": "paddypower", "SKB": "skybet",
    "SK": "skybet", "SO": "sportingodds", "SB": "sportingbet", "SJ": "stanjames", "SY": "stanleybet",
    "VC": "betvictor", "WH": "williamhill", "BS": "bluesquare",
    "Max": "market_max", "Avg": "market_avg", "BbMx": "betbrain_max", "BbAv": "betbrain_avg",
    "P": "pinnacle",  # O/U columns 'P>2.5', 'PC>2.5' and very old 'PH/PD/PA'
}
_codes = sorted(BOOKMAKERS, key=len, reverse=True)
ODDS_COL_RE = re.compile(r"^(" + "|".join(map(re.escape, _codes)) + r")(C?)(H|D|A|>2\.5|<2\.5)$")
SEL_MAP = {"H": ("1X2", "H"), "D": ("1X2", "D"), "A": ("1X2", "A"),
           ">2.5": ("OU25", "O"), "<2.5": ("OU25", "U")}

MATCH_COLS = {  # source column(s) -> db column
    "FTHG": ["FTHG", "HG"], "FTAG": ["FTAG", "AG"], "FTR": ["FTR", "Res"],
    "HTHG": ["HTHG"], "HTAG": ["HTAG"], "HTR": ["HTR"],
    "HS": ["HS"], "AS": ["AS"], "HST": ["HST"], "AST": ["AST"], "HC": ["HC"], "AC": ["AC"],
    "HF": ["HF"], "AF": ["AF"], "HY": ["HY"], "AY": ["AY"], "HR": ["HR"], "AR": ["AR"],
    "HxG": ["HxG"], "AxG": ["AxG"], "Referee": ["Referee"],
}
INT_COLS = ["FTHG", "FTAG", "HTHG", "HTAG", "HS", "AS", "HST", "AST", "HC", "AC",
            "HF", "AF", "HY", "AY", "HR", "AR"]


def parse_odds_column(col: str):
    """Return (bookmaker, market, selection, odds_type) or None for non-odds columns."""
    m = ODDS_COL_RE.match(col)
    if not m:
        return None
    code, closing, sel = m.groups()
    market, selection = SEL_MAP[sel]
    if code == "P" and market == "1X2" and closing:
        return None  # 'PCH' never used by source; avoid misreads
    return BOOKMAKERS[code], market, selection, ("closing" if closing else "pre_closing")


def parse_date(s: str):
    s = str(s).strip()
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def read_csv_bytes(raw: bytes) -> tuple[pd.DataFrame, list[str]]:
    bad: list[str] = []
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    rows = list(csv.reader(io.StringIO(text)))
    header = [h.strip() for h in rows[0]]
    n = len(header)
    good = []
    for line in rows[1:]:
        if not any(x.strip() for x in line):
            continue
        if len(line) > n:
            # Some old files have rows with trailing *empty* extra fields: recover those safely.
            if all(not x.strip() for x in line[n:]):
                line = line[:n]
            else:
                bad.append(",".join(line))
                continue
        elif len(line) < n:
            line = line + [""] * (n - len(line))
        good.append(line)
    df = pd.DataFrame(good, columns=header).replace({"": None})
    df = df.loc[:, [bool(c) and not c.startswith("Unnamed") for c in df.columns]]
    df = df.loc[:, ~df.columns.duplicated()]
    df = df.dropna(how="all")
    return df, bad


@dataclass
class ParsedFile:
    matches: pd.DataFrame
    odds: pd.DataFrame
    rejects: list[tuple[int, str, str]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def parse_results_file(raw: bytes, league: str, season: str) -> ParsedFile:
    df, bad_lines = read_csv_bytes(raw)
    out = ParsedFile(pd.DataFrame(), pd.DataFrame())
    for b in bad_lines:
        out.rejects.append((-1, "unparseable_csv_line", b[:500]))
    if "HomeTeam" not in df.columns and "HT" in df.columns:  # very old naming
        df = df.rename(columns={"HT": "HomeTeam", "AT": "AwayTeam"})
    rows = []
    for idx, r in df.iterrows():
        home, away = r.get("HomeTeam"), r.get("AwayTeam")
        if pd.isna(home) or pd.isna(away) or not str(home).strip():
            out.rejects.append((int(idx), "missing_team", r.to_json()[:500]))
            continue
        d = parse_date(r.get("Date"))
        if d is None:
            out.rejects.append((int(idx), "bad_date", r.to_json()[:500]))
            continue
        rec = {"row_index": int(idx), "league": league, "season": season, "match_date": d.isoformat(),
               "kickoff_time": (str(r["Time"]).strip() if "Time" in df.columns and pd.notna(r.get("Time")) else None),
               "home_team": canonical_team(str(home).strip()), "away_team": canonical_team(str(away).strip())}
        for dst, srcs in MATCH_COLS.items():
            val = next((r[c] for c in srcs if c in df.columns and pd.notna(r.get(c))), None)
            rec[dst] = val
        rows.append(rec)
    m = pd.DataFrame(rows)
    if m.empty:
        out.warnings.append("no valid rows")
        return out
    for c in INT_COLS:
        m[c] = pd.to_numeric(m[c], errors="coerce").round().astype("Int64")
    for c in ("HxG", "AxG"):
        m[c] = pd.to_numeric(m[c], errors="coerce")
    dup = m.duplicated(["home_team", "away_team"], keep="first")
    for _, r in m[dup].iterrows():
        out.rejects.append((int(r.row_index), "duplicate_fixture", f"{r.home_team} v {r.away_team}"))
    m = m[~dup]

    # odds: wide -> long
    odds_cols = {c: parse_odds_column(c) for c in df.columns}
    odds_cols = {c: v for c, v in odds_cols.items() if v is not None}
    recs = []
    keep_idx = set(m.row_index)
    for c, (bk, market, sel, otype) in odds_cols.items():
        vals = pd.to_numeric(df[c], errors="coerce")
        for idx, v in vals.items():
            if idx not in keep_idx or pd.isna(v):
                continue
            if v <= 1.0:
                out.rejects.append((int(idx), "odds_le_1", f"{c}={v}"))
                continue
            recs.append((int(idx), bk, market, sel, otype, float(v)))
    o = pd.DataFrame(recs, columns=["row_index", "bookmaker", "market", "selection", "odds_type", "price"])
    # same bookmaker may appear under two codes (e.g. SK/SKB, VC/BV): keep first, warn
    d2 = o.duplicated(["row_index", "bookmaker", "market", "selection", "odds_type"])
    if d2.any():
        out.warnings.append(f"{int(d2.sum())} duplicate bookmaker-code odds dropped")
        o = o[~d2]
    out.matches, out.odds = m, o
    return out


# ----------------------------------------------------------------------------- download

def file_path(league: str, season: str) -> Path:
    return get_settings().raw_dir / season / f"{league}.csv"


def file_url(league: str, season: str) -> str:
    return f"{get_settings().raw['download']['base_url']}/{season}/{league}.csv"


def download(league: str, season: str, force: bool = False) -> Path:
    """Fetch a season file unless cached. Completed seasons are never re-fetched unless forced;
    the current season is always re-fetched."""
    s = get_settings()
    p = file_path(league, season)
    is_current = season == s.raw["seasons"]["current"]
    if p.exists() and not force and not is_current:
        return p
    d = s.raw["download"]
    resp = requests.get(file_url(league, season), headers={"User-Agent": d["user_agent"]},
                        timeout=d["timeout_seconds"])
    time.sleep(d["delay_seconds"])
    resp.raise_for_status()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(resp.content)
    return p


# ----------------------------------------------------------------------------- upsert

MATCH_DB_COLS = ["league", "season", "match_date", "kickoff_time", "home_team", "away_team",
                 "fthg", "ftag", "ftr", "hthg", "htag", "htr", "hs", "as", "hst", "ast", "hc", "ac",
                 "hf", "af", "hy", "ay", "hr", "ar", "hxg", "axg", "referee"]
_SRC_FOR_DB = {"fthg": "FTHG", "ftag": "FTAG", "ftr": "FTR", "hthg": "HTHG", "htag": "HTAG", "htr": "HTR",
               "hs": "HS", "as": "AS", "hst": "HST", "ast": "AST", "hc": "HC", "ac": "AC", "hf": "HF",
               "af": "AF", "hy": "HY", "ay": "AY", "hr": "HR", "ar": "AR", "hxg": "HxG", "axg": "AxG",
               "referee": "Referee"}


def _py(v):
    if v is None or (isinstance(v, float) and np.isnan(v)) or v is pd.NA:
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return float(v)
    return v


def _rel(path: Path) -> str:
    from edgelab.settings import PROJECT_ROOT
    try:
        return str(path.resolve().relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path.resolve())


def ingest_file(con: sqlite3.Connection, league: str, season: str, path: Path,
                force: bool = False) -> dict:
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    url = file_url(league, season)
    row = con.execute("SELECT file_id FROM source_files WHERE url=? AND sha256=?", (url, sha)).fetchone()
    if row and not force:
        return {"league": league, "season": season, "status": "unchanged", "file_id": row[0]}
    parsed = parse_results_file(raw, league, season)
    mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    now = utcnow()
    with con:
        if row:
            file_id = row[0]
            con.execute("UPDATE source_files SET ingested_at_utc=?, n_rows=?, warnings=? WHERE file_id=?",
                        (now, len(parsed.matches), "; ".join(parsed.warnings), file_id))
        else:
            cur = con.execute(
                "INSERT INTO source_files (source,url,local_path,league,season,sha256,downloaded_at_utc,"
                "ingested_at_utc,n_rows,warnings) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (SOURCE, url, _rel(path), league, season, sha,
                 mtime, now, len(parsed.matches), "; ".join(parsed.warnings)))
            file_id = cur.lastrowid
        con.execute("DELETE FROM ingestion_rejects WHERE source_file_id=?", (file_id,))
        con.executemany("INSERT INTO ingestion_rejects VALUES (?,?,?,?)",
                        [(file_id, i, reason, rawtxt) for i, reason, rawtxt in parsed.rejects])
        idx_to_mid: dict[int, int] = {}
        set_clause = ", ".join(f'"{c}"=excluded."{c}"' for c in MATCH_DB_COLS[2:]) + \
            ", source_file_id=excluded.source_file_id, updated_at_utc=excluded.updated_at_utc"
        cols_sql = ", ".join(f'"{c}"' for c in MATCH_DB_COLS)
        sql = (f"INSERT INTO matches ({cols_sql}, source_file_id, updated_at_utc) "
               f"VALUES ({','.join('?' * (len(MATCH_DB_COLS) + 2))}) "
               f"ON CONFLICT(league, season, home_team, away_team) DO UPDATE SET {set_clause} "
               f"RETURNING match_id")
        for r in parsed.matches.itertuples(index=False):
            rd = r._asdict()
            vals = [rd["league"], rd["season"], rd["match_date"], rd["kickoff_time"],
                    rd["home_team"], rd["away_team"]] + [_py(rd[_SRC_FOR_DB[c]]) for c in MATCH_DB_COLS[6:]]
            mid = con.execute(sql, vals + [file_id, now]).fetchone()[0]
            idx_to_mid[rd["row_index"]] = mid
        o = parsed.odds
        if not o.empty:
            o = o.assign(match_id=o.row_index.map(idx_to_mid))
            con.executemany(
                "INSERT INTO odds (match_id,bookmaker,market,selection,odds_type,price,observed_at_utc,source_file_id) "
                "VALUES (?,?,?,?,?,?,NULL,?) ON CONFLICT(match_id,bookmaker,market,selection,odds_type) "
                "DO UPDATE SET price=excluded.price, source_file_id=excluded.source_file_id",
                [(int(a), b, c, d, e, float(f), file_id) for a, b, c, d, e, f in
                 o[["match_id", "bookmaker", "market", "selection", "odds_type", "price"]].itertuples(index=False)])
    return {"league": league, "season": season, "status": "ingested", "file_id": file_id,
            "matches": len(parsed.matches), "odds": len(parsed.odds), "rejects": len(parsed.rejects),
            "warnings": parsed.warnings}


def ingest_all(con: sqlite3.Connection, leagues: list[str] | None = None, seasons: list[str] | None = None,
               fetch: bool = False, force: bool = False) -> list[dict]:
    from edgelab.settings import all_seasons
    s = get_settings()
    leagues = leagues or s.league_codes()
    seasons = seasons or all_seasons(s.raw["seasons"]["first"], s.raw["seasons"]["current"])
    results = []
    for season in seasons:
        for lg in leagues:
            p = file_path(lg, season)
            try:
                if fetch:
                    p = download(lg, season, force=force)
                if not p.exists():
                    results.append({"league": lg, "season": season, "status": "missing_file"})
                    continue
                res = ingest_file(con, lg, season, p, force=force)
            except Exception as exc:  # noqa: BLE001 - report and continue with other files
                log.exception("ingest failed %s %s", lg, season)
                res = {"league": lg, "season": season, "status": "error", "error": repr(exc)}
            results.append(res)
    return results
