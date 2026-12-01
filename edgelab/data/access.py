"""Data access with the holdout guard.

Rules enforced here:
  * scope='development' returns only seasons <= last_dev_season (2023/24). Holdout and live seasons
    are physically excluded, so no development code can see them.
  * scope='live' returns everything, for building pre-match *inputs* for live paper predictions.
    Evaluation code must call `assert_no_holdout_targets` before scoring anything.
  * scope='holdout' raises HoldoutLockedError unless the pre-registered unlock is active:
    config/holdout.yaml `holdout_unlock.enabled: true` AND the SHA-256 of the committed pre-registration
    document equals `holdout_unlock.prereg_sha256`. Editing the pre-registration after unlocking re-locks
    the holdout. Every unlocked access is appended to research/holdout_access.log.
  * `assert_evaluable` is the single gate used by evaluation and backtest code: holdout seasons only with
    allow_holdout=True *and* an active unlock; live seasons never.
"""
from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime, timezone

import pandas as pd
import yaml

from edgelab.settings import CONFIG_DIR, PROJECT_ROOT, get_settings


class HoldoutLockedError(RuntimeError):
    pass


def holdout_seasons() -> list[str]:
    return list(get_settings().holdout["holdout_seasons"])


def last_dev_season() -> str:
    return get_settings().holdout["development"]["last_dev_season"]


def _sha256(path) -> str:
    """SHA-256 with line endings normalised to LF (a CRLF checkout on Windows must not change the hash)."""
    return hashlib.sha256(open(path, "rb").read().replace(b"\r\n", b"\n")).hexdigest()


def holdout_unlocked(config_path=None, root=None) -> bool:
    """Read fresh from disk (never cached). True only if enabled and the pre-registration hash matches."""
    root = PROJECT_ROOT if root is None else root
    cfg = yaml.safe_load(open(config_path or (CONFIG_DIR / "holdout.yaml"), encoding="utf-8"))
    u = cfg.get("holdout_unlock") or {}
    if u.get("enabled") is not True:
        return False
    f = root / u.get("prereg_file", "docs/PREREGISTRATION.md")
    want = str(u.get("prereg_sha256", "")).strip().lower()
    return bool(want) and f.exists() and _sha256(f) == want


def _log_access(what: str) -> None:
    log = PROJECT_ROOT / "research" / "holdout_access.log"
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} {what}\n")


def assert_evaluable(df: pd.DataFrame, season_col: str = "season", allow_holdout: bool = False) -> None:
    """Gate for every evaluation/backtest. Live seasons: always refused. Holdout seasons: refused unless
    allow_holdout=True and the pre-registered unlock is active."""
    seasons = set(df[season_col].unique())
    live = get_settings().holdout["live_from_season"]
    if any(s >= live for s in seasons):
        raise HoldoutLockedError("live seasons are not part of historical evaluation")
    if seasons & set(holdout_seasons()):
        if not allow_holdout:
            raise HoldoutLockedError(f"holdout seasons {sorted(seasons & set(holdout_seasons()))} not allowed here")
        if not holdout_unlocked():
            raise HoldoutLockedError("holdout is locked (no active pre-registered unlock)")
        _log_access(f"assert_evaluable allow_holdout n={len(df)}")


def assert_no_holdout_targets(df: pd.DataFrame, season_col: str = "season") -> None:
    bad = set(df[season_col].unique()) & set(holdout_seasons())
    if bad:
        raise HoldoutLockedError(f"attempt to evaluate on locked holdout seasons {sorted(bad)}")
    live = get_settings().holdout["live_from_season"]
    if (df[season_col] >= live).any():
        raise HoldoutLockedError("live seasons are not part of development evaluation")


def load_matches(con: sqlite3.Connection, scope: str = "development",
                 leagues: list[str] | None = None) -> pd.DataFrame:
    if scope == "holdout":
        if not holdout_unlocked():
            raise HoldoutLockedError("holdout access is locked (pre-registered evaluation only)")
        _log_access("load_matches scope=holdout")
    if scope not in ("development", "live", "holdout"):
        raise ValueError(scope)
    q = ("SELECT m.*, l.pool, l.tier FROM matches m JOIN leagues l ON l.code = m.league "
         "WHERE m.fthg IS NOT NULL OR ? = 'live'")
    df = pd.read_sql(q, con, params=(scope,))
    if scope == "development":
        df = df[df.season <= last_dev_season()]
    elif scope == "holdout":   # history + holdout seasons (walk-forward needs the past), never live seasons
        df = df[df.season <= max(holdout_seasons())]
    if leagues:
        df = df[df.league.isin(leagues)]
    df["match_date"] = pd.to_datetime(df["match_date"])
    return df.sort_values(["match_date", "league", "home_team"]).reset_index(drop=True)


def load_odds_wide(con: sqlite3.Connection, match_ids, specs: list[tuple[str, str, str]]) -> pd.DataFrame:
    """specs: list of (bookmaker, market, odds_type). Returns one row per match_id with columns
    '<bookmaker>_<odds_type>_<selection>' e.g. 'pinnacle_closing_H', 'market_avg_closing_O'."""
    ids = pd.Series(sorted(set(int(x) for x in match_ids)), name="match_id")
    con.execute("DROP TABLE IF EXISTS temp._ids")
    con.execute("CREATE TEMP TABLE _ids (match_id INTEGER PRIMARY KEY)")
    con.executemany("INSERT INTO temp._ids VALUES (?)", [(int(i),) for i in ids])
    frames = []
    for bk, market, otype in specs:
        q = ("SELECT o.match_id, o.selection, o.price FROM odds o JOIN temp._ids i USING(match_id) "
             "WHERE o.bookmaker=? AND o.market=? AND o.odds_type=?")
        d = pd.read_sql(q, con, params=(bk, market, otype))
        if d.empty:
            continue
        w = d.pivot(index="match_id", columns="selection", values="price")
        w.columns = [f"{bk}_{otype}_{c}" for c in w.columns]
        frames.append(w)
    out = pd.DataFrame(index=ids.values)
    out.index.name = "match_id"
    for f in frames:
        out = out.join(f, how="left")
    return out.reset_index()
