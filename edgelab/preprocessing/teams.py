"""Team-name normalisation.

Canonical names are football-data.co.uk spellings (they are consistent across seasons; verified by
`tests/test_teams.py` and `edgelab validate`). Aliases for other sources (e.g. openfootball) map into
those canonical names. Source-internal variants found in the data are listed in FD_VARIANTS.
"""
from __future__ import annotations

import difflib

import pandas as pd

# football-data.co.uk internal variants -> canonical (filled from the duplicate-name audit)
# Audit 2026-11-30 (suspicious_name_pairs + manual review of all names per pool):
#   merged:   Roda (2010/11-2017/18) == Roda JC (2005/06-2009/10); Sparta (..2009/10) == Sparta Rotterdam (2016/17..)
#   distinct: Ajaccio vs Ajaccio GFCO (Gazelec), Aves vs AVS (different SAD), Est Amadora vs Estrela (refounded club)
FD_VARIANTS: dict[str, str] = {
    "Roda": "Roda JC",
    "Sparta": "Sparta Rotterdam",
}

# Other sources -> canonical football-data names (used from Phase 5 for fixture discovery)
OPENFOOTBALL_ALIASES: dict[str, str] = {
    "Arsenal FC": "Arsenal", "Liverpool FC": "Liverpool", "Chelsea FC": "Chelsea",
    "Manchester City FC": "Man City", "Manchester United FC": "Man United",
    "Tottenham Hotspur FC": "Tottenham", "Newcastle United FC": "Newcastle",
    "Aston Villa FC": "Aston Villa", "Brighton & Hove Albion FC": "Brighton",
    "West Ham United FC": "West Ham", "Nottingham Forest FC": "Nott'm Forest",
    "Wolverhampton Wanderers FC": "Wolves", "Crystal Palace FC": "Crystal Palace",
    "AFC Bournemouth": "Bournemouth", "Brentford FC": "Brentford", "Everton FC": "Everton",
    "Fulham FC": "Fulham", "Leeds United FC": "Leeds", "Sunderland AFC": "Sunderland",
    "Burnley FC": "Burnley", "Coventry City FC": "Coventry", "Ipswich Town FC": "Ipswich",
    "Hull City AFC": "Hull",
}


def canonical_team(name: str, source: str = "football-data") -> str:
    name = " ".join(str(name).split())  # collapse whitespace / strip
    if source == "football-data":
        return FD_VARIANTS.get(name, name)
    if source == "openfootball":
        return OPENFOOTBALL_ALIASES.get(name, name)
    raise ValueError(f"unknown source {source}")


def suspicious_name_pairs(matches: pd.DataFrame, cutoff: float = 0.85) -> list[tuple[str, str, str, float]]:
    """Name pairs within a pool that look alike but never appear in the same season.
    Such pairs are likely spelling variants of one club. Returns (pool, a, b, similarity)."""
    out = []
    for pool, g in matches.groupby("pool"):
        long = pd.concat([g[["season", "home_team"]].rename(columns={"home_team": "t"}),
                          g[["season", "away_team"]].rename(columns={"away_team": "t"})])
        seasons = long.groupby("t")["season"].apply(set).to_dict()
        names = sorted(seasons)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                r = difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio()
                if r >= cutoff and not (seasons[a] & seasons[b]):
                    out.append((pool, a, b, round(r, 3)))
    return out
