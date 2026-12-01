"""Feature pipeline: Elo + form/context, all as-of match date. Version every change."""
from __future__ import annotations

import sqlite3

import pandas as pd

from edgelab.features.elo import EloParams, compute_elo
from edgelab.features.form import compute_form, season_team_counts

FEATURE_VERSION = "f1"


def build_features(matches: pd.DataFrame, elo_params: EloParams | None = None,
                   team_counts: pd.DataFrame | None = None) -> pd.DataFrame:
    """matches: output of data.access.load_matches (any scope). Returns one row per match_id."""
    elo = compute_elo(matches, elo_params)
    form = compute_form(matches, team_counts if team_counts is not None else season_team_counts(matches))
    f = matches[["match_id", "league", "season", "match_date", "home_team", "away_team"]].merge(
        elo, on="match_id", how="left").merge(form, on="match_id", how="left")
    f["feature_version"] = FEATURE_VERSION
    return f


def store_features(con: sqlite3.Connection, feats: pd.DataFrame, table: str = "features") -> None:
    out = feats.copy()
    out["match_date"] = out["match_date"].dt.strftime("%Y-%m-%d")
    out.to_sql(table, con, if_exists="replace", index=False)
    con.execute(f"CREATE INDEX IF NOT EXISTS ix_{table}_mid ON {table}(match_id)")
    con.commit()
