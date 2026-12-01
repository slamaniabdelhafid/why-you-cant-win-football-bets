"""Rolling form / context features, strictly from matches on earlier dates.

Every rolling statistic is computed on a per-team chronological sequence and shifted by one match,
so a match's own result is never included. Because a team never plays twice on the same date
(validated), "previous matches of the team" == "team matches on strictly earlier dates".
Rolling windows span season boundaries (within a pool) by design; `team_matches_season` and
`season_progress` let models discount early-season form.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

WINDOWS = (5, 10)


def team_long(matches: pd.DataFrame) -> pd.DataFrame:
    """One row per (match, team) with for/against stats from that team's perspective."""
    cols = {"gf": ("fthg", "ftag"), "ga": ("ftag", "fthg"), "sf": ("hs", "as"), "sa": ("as", "hs"),
            "stf": ("hst", "ast"), "sta": ("ast", "hst")}
    parts = []
    for side, opp_side in (("home", "away"), ("away", "home")):
        d = matches[["match_id", "match_date", "pool", "league", "season"]].copy()
        d["team"] = matches[f"{side}_team"].values
        d["is_home"] = side == "home"
        for k, (h, a) in cols.items():
            d[k] = (matches[h] if side == "home" else matches[a]).astype(float).values
        d["pts"] = np.select([d.gf > d.ga, d.gf == d.ga], [3.0, 1.0], 0.0)
        d.loc[d.gf.isna() | d.ga.isna(), "pts"] = np.nan
        parts.append(d)
    return pd.concat(parts, ignore_index=True).sort_values(["pool", "team", "match_date"]).reset_index(drop=True)


def _roll(g: pd.Series, w: int) -> pd.Series:
    return g.shift(1).rolling(w, min_periods=1).mean()


def season_team_counts(matches: pd.DataFrame) -> pd.DataFrame:
    """Number of teams per league-season. This is pre-season knowledge (the fixture list is
    published before the season), passed explicitly so it's never derived from future rows."""
    tl = team_long(matches)
    return tl.groupby(["league", "season"]).team.nunique().rename("nteams").reset_index()


def compute_form(matches: pd.DataFrame, team_counts: pd.DataFrame | None = None) -> pd.DataFrame:
    tl = team_long(matches)
    grp = tl.groupby(["pool", "team"], sort=False)
    feats = pd.DataFrame({"match_id": tl.match_id, "is_home": tl.is_home})
    for w in WINDOWS:
        for k in ("gf", "ga", "pts", "sf", "sa", "stf", "sta"):
            feats[f"{k}_l{w}"] = grp[k].transform(lambda s, w=w: _roll(s, w))
    feats["n_prev"] = grp.cumcount()  # matches in pool history before this one
    prev_date = grp["match_date"].shift(1)
    feats["rest_days"] = (tl.match_date - prev_date).dt.days.clip(upper=30)  # capped: off-season = 30
    feats["team_matches_season"] = tl.groupby(["pool", "team", "season"]).cumcount()
    # venue-specific form: previous home games for the home side, previous away games for the away side
    for venue in (True, False):
        sub = tl[tl.is_home == venue]
        g2 = sub.groupby(["pool", "team"], sort=False)
        for k in ("gf", "ga", "pts"):
            feats.loc[sub.index, f"venue_{k}_l5"] = g2[k].transform(lambda s: _roll(s, 5))

    home = feats[feats.is_home].drop(columns="is_home").set_index("match_id").add_prefix("h_")
    away = feats[~feats.is_home].drop(columns="is_home").set_index("match_id").add_prefix("a_")
    out = home.join(away, how="outer")

    # league context: goals per match in this league over the 365 days strictly before the match date
    m = matches.assign(tot=(matches.fthg + matches.ftag).astype(float))
    ctx = []
    for _, g in m.groupby("league"):
        daily = g.groupby("match_date").agg(s=("tot", "sum"), n=("tot", "count")).sort_index()
        roll = daily.rolling("365D", closed="left").sum()
        rate = (roll.s / roll.n).where(roll.n >= 50)
        ctx.append(pd.DataFrame({"match_id": g.match_id.values,
                                 "league_goals_pm": g.match_date.map(rate).values}))
    out = out.join(pd.concat(ctx).set_index("match_id"), how="left")

    # season progress: fraction of the home team's season played (number of teams is known pre-season)
    nteams = team_counts if team_counts is not None else season_team_counts(matches)
    ls = matches[["match_id", "league", "season"]].merge(nteams, on=["league", "season"]).set_index("match_id")
    out["season_progress"] = (out.h_team_matches_season / (2 * (ls.nteams - 1)).reindex(out.index)).clip(0, 1)
    return out.reset_index()
