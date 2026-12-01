"""Pi-ratings (Constantinou & Fenton 2013), computed strictly as-of match date.

Each team has a home rating R^H and an away rating R^A (goal-difference scale, start 0).
  expected GD contribution of rating R:   g(R) = sign(R) * (b^{|R|/c} - 1)
  predicted GD of a match:                gd_hat = g(R_home^H) - g(R_away^A)
  error:                                  e = gd_obs - gd_hat
  dampened error:                         psi(e) = sign(e) * c * log_b(1 + |e|)
  home team:  R^H += lam * psi(e);   R^A += gamma * lam * psi(e)
  away team:  R^A -= lam * psi(e);   R^H -= gamma * lam * psi(e)
Defaults b=10, c=3, lam=0.035, gamma=0.7 follow the paper as documented by the penaltyblog/piratings
implementations (not verified against the paper's full text; see docs/LITERATURE_REVIEW.md).
Season handling mirrors edgelab.features.elo (regression to last-season league mean; promoted teams
start at the mean of last season's bottom-3 ratings in that league).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from edgelab.features.elo import SeasonState, _prev


@dataclass(frozen=True)
class PiParams:
    lam: float = 0.035
    gamma: float = 0.7
    b: float = 10.0
    c: float = 3.0
    season_regression: float = 0.0
    promoted_bottom_n: int = 3


def _g(r, b, c):
    return np.sign(r) * (b ** (np.abs(r) / c) - 1.0)


def compute_pi(matches: pd.DataFrame, params: PiParams | None = None) -> pd.DataFrame:
    p = params or PiParams()
    m = matches.sort_values(["match_date", "match_id"])
    cols = {k: m[k].to_numpy() for k in ("match_id", "pool", "league", "season", "home_team", "away_team", "match_date")}
    hg, ag = m.fthg.to_numpy(float), m.ftag.to_numpy(float)
    n = len(m)
    out = np.empty((n, 4))  # home R^H, home R^A, away R^H, away R^A
    states: dict[str, SeasonState] = {}
    zero = np.zeros(2)

    def pre(st, league, season, team):
        if team not in st.rating:
            s = st.stats(league, _prev(season), p.promoted_bottom_n)
            return s[1].copy() if s is not None else zero.copy()
        r = st.rating[team]
        if st.team_season[team] != season and p.season_regression > 0:
            s = st.stats(st.team_league[team], st.team_season[team], p.promoted_bottom_n)
            mean = s[0] if s is not None else zero
            r = mean + (1 - p.season_regression) * (r - mean)
        return r.copy()

    dates = cols["match_date"]
    i = 0
    while i < n:
        j = i
        while j < n and dates[j] == dates[i]:
            j += 1
        pending = []
        for t in range(i, j):
            st = states.setdefault(cols["pool"][t], SeasonState())
            rh = pre(st, cols["league"][t], cols["season"][t], cols["home_team"][t])
            ra = pre(st, cols["league"][t], cols["season"][t], cols["away_team"][t])
            out[t] = (rh[0], rh[1], ra[0], ra[1])
            if not (np.isnan(hg[t]) or np.isnan(ag[t])):
                pending.append((t, st, rh, ra))
        for t, st, rh, ra in pending:
            gd_hat = _g(rh[0], p.b, p.c) - _g(ra[1], p.b, p.c)
            e = (hg[t] - ag[t]) - gd_hat
            psi = np.sign(e) * p.c * np.log(1 + abs(e)) / np.log(p.b)
            rh = rh + np.array([p.lam * psi, p.gamma * p.lam * psi])
            ra = ra + np.array([-p.gamma * p.lam * psi, -p.lam * psi])
            for team, new in ((cols["home_team"][t], rh), (cols["away_team"][t], ra)):
                st.rating[team] = new
                st.team_season[team] = cols["season"][t]
                st.team_league[team] = cols["league"][t]
                st.season_end.setdefault((cols["league"][t], cols["season"][t]), {})[team] = new
        i = j
    res = pd.DataFrame({"match_id": cols["match_id"], "pi_home_h": out[:, 0], "pi_home_a": out[:, 1],
                        "pi_away_h": out[:, 2], "pi_away_a": out[:, 3]})
    res["pi_gd"] = _g(res.pi_home_h, p.b, p.c) - _g(res.pi_away_a, p.b, p.c)
    return res
