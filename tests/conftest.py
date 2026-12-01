import sqlite3

import numpy as np
import pandas as pd
import pytest

from edgelab.settings import get_settings


@pytest.fixture(scope="session")
def real_con():
    p = get_settings().db_path
    if not p.exists():
        pytest.skip("real database not built (run: python -m edgelab ingest)")
    con = sqlite3.connect(str(p))
    yield con
    con.close()


def synthetic_matches(n_teams: int = 6, seasons=("1011", "1112"), seed: int = 0, league="E0", pool="ENG"):
    """Double round-robin per season with random Poisson scores, one round per week."""
    rng = np.random.default_rng(seed)
    teams = [f"T{i}" for i in range(n_teams)]
    rows, mid = [], 1
    for s in seasons:
        start = pd.Timestamp(f"20{s[:2]}-08-10")
        pairs = [(h, a) for h in teams for a in teams if h != a]
        rng.shuffle(pairs)
        per_round = n_teams // 2
        rnd, used = 0, []
        remaining = pairs[:]
        while remaining:
            busy, this = set(), []
            for p in list(remaining):
                if p[0] not in busy and p[1] not in busy and len(this) < per_round:
                    this.append(p); busy |= set(p); remaining.remove(p)
            for h, a in this:
                hg, ag = rng.poisson(1.5), rng.poisson(1.1)
                rows.append(dict(match_id=mid, league=league, pool=pool, tier=1, season=s,
                                 match_date=start + pd.Timedelta(days=7 * rnd), home_team=h, away_team=a,
                                 fthg=hg, ftag=ag, hs=hg * 4 + 5, **{"as": ag * 4 + 4}, hst=hg + 2, ast=ag + 1))
                mid += 1
            rnd += 1
    return pd.DataFrame(rows)
