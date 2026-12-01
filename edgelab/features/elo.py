"""Goal-difference-weighted Elo (Hvattum & Arntzen 2010 style), computed strictly as-of match date.

Leakage safety: matches are processed in date order and all pre-match ratings for a date are read
*before* any match on that date updates the ratings, so same-day results never leak.

Season handling (pre-season information only):
  * At a team's first match of a new season its rating is regressed toward the mean end-of-season
    rating of the league it played in last season, with weight `season_regression`.
  * A team with no rating in the pool (promoted from a division we don't have) starts at the mean
    of the `promoted_bottom_n` lowest end-of-season ratings in that league last season (a proxy for
    the relegated teams), or `init_rating` when no previous season exists.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class EloParams:
    k: float = 20.0
    home_adv: float = 60.0           # rating points (used in the update's expected score)
    gd_lambda: float = 0.5           # K multiplier (1+|gd|)^lambda; 0 = classic Elo
    season_regression: float = 0.2   # fraction pulled toward last-season league mean
    init_rating: float = 1500.0
    promoted_bottom_n: int = 3


def _prev(season: str) -> str:
    a = int(season[:2]) - 1
    return f"{a:02d}{(a + 1) % 100:02d}"


class SeasonState:
    """Ratings + bookkeeping shared by rating systems with per-team scalar or tuple state."""

    def __init__(self):
        self.rating: dict = {}
        self.team_season: dict = {}
        self.team_league: dict = {}
        self.season_end: dict = {}       # (league, season) -> {team: latest rating in that league-season}
        self._stats: dict = {}           # cache (league, season) -> (mean, bottom_mean) of a finished season

    def stats(self, league: str, season: str, bottom_n: int):
        key = (league, season)
        if key not in self._stats:
            d = self.season_end.get(key)
            if not d:
                return None
            v = np.array(list(d.values()), dtype=float)
            self._stats[key] = (v.mean(axis=0), np.sort(v, axis=0)[:bottom_n].mean(axis=0))
        return self._stats[key]


def _run(matches: pd.DataFrame, params: EloParams) -> pd.DataFrame:
    p = params
    m = matches.sort_values(["match_date", "match_id"])
    mid = m.match_id.to_numpy()
    pools = m.pool.to_numpy()
    leagues = m.league.to_numpy()
    seasons = m.season.to_numpy()
    home = m.home_team.to_numpy()
    away = m.away_team.to_numpy()
    hg = m.fthg.to_numpy(dtype=float)
    ag = m.ftag.to_numpy(dtype=float)
    dates = m.match_date.to_numpy()
    states: dict[str, SeasonState] = {}
    out_h = np.empty(len(m))
    out_a = np.empty(len(m))

    def pre(st: SeasonState, league, season, team):
        key = team
        if key not in st.rating:
            s = st.stats(league, _prev(season), p.promoted_bottom_n)
            return s[1] if s is not None else p.init_rating
        r = st.rating[key]
        if st.team_season[key] != season:
            s = st.stats(st.team_league[key], st.team_season[key], p.promoted_bottom_n)
            mean = s[0] if s is not None else p.init_rating
            r = mean + (1 - p.season_regression) * (r - mean)
        return r

    n = len(m)
    i = 0
    while i < n:
        j = i
        while j < n and dates[j] == dates[i]:
            j += 1
        pending = []
        for t in range(i, j):
            st = states.setdefault(pools[t], SeasonState())
            rh = pre(st, leagues[t], seasons[t], home[t])
            ra = pre(st, leagues[t], seasons[t], away[t])
            out_h[t], out_a[t] = rh, ra
            if not (np.isnan(hg[t]) or np.isnan(ag[t])):
                pending.append((t, st, rh, ra))
        for t, st, rh, ra in pending:
            e = 1.0 / (1.0 + 10 ** (-(rh + p.home_adv - ra) / 400.0))
            s = 1.0 if hg[t] > ag[t] else (0.5 if hg[t] == ag[t] else 0.0)
            delta = p.k * (1.0 + abs(hg[t] - ag[t])) ** p.gd_lambda * (s - e)
            for team, new in ((home[t], rh + delta), (away[t], ra - delta)):
                st.rating[team] = new
                st.team_season[team] = seasons[t]
                st.team_league[team] = leagues[t]
                st.season_end.setdefault((leagues[t], seasons[t]), {})[team] = new
        i = j
    return pd.DataFrame({"match_id": mid, "elo_home": out_h, "elo_away": out_a})


def compute_elo(matches: pd.DataFrame, params: EloParams | None = None) -> pd.DataFrame:
    """Pre-match Elo for every match (as-of its date). Needs match_id, match_date, pool, league,
    season, home_team, away_team, fthg, ftag. Pools are independent (separate SeasonState)."""
    out = _run(matches, params or EloParams())
    out["elo_diff"] = out.elo_home - out.elo_away
    return out
