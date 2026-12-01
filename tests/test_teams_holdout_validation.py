import pandas as pd
import pytest

from edgelab.data.access import HoldoutLockedError, assert_no_holdout_targets, load_matches
from edgelab.database.db import connect
from edgelab.preprocessing.teams import canonical_team, suspicious_name_pairs
from edgelab.preprocessing.validation import run_validation

KNOWN_DISTINCT = {("FRA", "Ajaccio", "Ajaccio GFCO"), ("POR", "AVS", "Aves"), ("POR", "Farense", "Feirense"),
                  ("ENG", "Burton", "Luton"), ("GER", "Augsburg", "Duisburg")}


def test_canonical_team():
    assert canonical_team("  Roda ") == "Roda JC"
    assert canonical_team("Sparta") == "Sparta Rotterdam"
    assert canonical_team("Arsenal") == "Arsenal"
    assert canonical_team("Nottingham Forest FC", source="openfootball") == "Nott'm Forest"


def test_no_unreviewed_team_name_variants(real_con):
    m = pd.read_sql("SELECT m.season, m.home_team, m.away_team, l.pool FROM matches m "
                    "JOIN leagues l ON l.code=m.league", real_con)
    pairs = {p[:3] for p in suspicious_name_pairs(m, cutoff=0.7)}
    assert pairs <= KNOWN_DISTINCT, f"new suspicious name pairs: {pairs - KNOWN_DISTINCT}"


def test_development_scope_excludes_holdout_and_live(real_con):
    m = load_matches(real_con, "development")
    assert m.season.max() <= "2324"
    assert not m.season.isin(["2425", "2526", "2627"]).any()


def test_holdout_scope_locked(real_con):
    with pytest.raises(HoldoutLockedError):
        load_matches(real_con, "holdout")


def test_assert_no_holdout_targets():
    with pytest.raises(HoldoutLockedError):
        assert_no_holdout_targets(pd.DataFrame({"season": ["2324", "2425"]}))
    with pytest.raises(HoldoutLockedError):
        assert_no_holdout_targets(pd.DataFrame({"season": ["2627"]}))
    assert_no_holdout_targets(pd.DataFrame({"season": ["1213", "2324"]}))


def test_validation_catches_bad_rows(tmp_path):
    con = connect(tmp_path / "v.sqlite")
    rows = [("E0", "1920", "2019-08-10", "A", "B", 2, 1, "H", 1, 0),
            ("E0", "1920", "2019-08-17", "B", "A", 1, 1, "H", 0, 0),    # FTR inconsistent
            ("E0", "1920", "2019-08-24", "A", "C", 3, 0, "H", 4, 0),    # HT > FT
            ("E0", "1920", "2019-08-31", "C", "A", -1, 0, "A", 0, 0)]   # impossible score
    con.executemany("INSERT INTO matches (league,season,match_date,home_team,away_team,fthg,ftag,ftr,hthg,htag,"
                    "updated_at_utc) VALUES (?,?,?,?,?,?,?,?,?,?,'x')", rows)
    con.commit()
    rep = run_validation(con).set_index("check_name")
    assert rep.loc["ftr_inconsistent", "value"] >= 1
    assert rep.loc["ht_gt_ft_goals", "value"] == 2  # rows 3 and 4 (HT 0 > FT -1)
    assert rep.loc["impossible_scores", "value"] == 1
    assert rep.loc["n_matches", "passed"] == 0  # 4 of 6 expected fixtures
