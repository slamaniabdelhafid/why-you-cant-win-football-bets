import datetime as dt

import pandas as pd

from edgelab.database.db import connect
from edgelab.ingestion.football_data import ingest_file, parse_date, parse_odds_column, parse_results_file

CSV = (
    "﻿Div,Date,Time,HomeTeam,AwayTeam,FTHG,FTAG,FTR,HTHG,HTAG,HTR,HS,AS,HST,AST,"
    "PSH,PSD,PSA,PSCH,PSCD,PSCA,AvgC>2.5,AvgC<2.5,BFDH,BFD,BbAv>2.5,AHh,B365AHH\n"
    # Fictitious rows (invented teams and prices), not source data.
    "E0,09/08/2019,20:00,Home FC,Away FC,4,1,H,4,0,H,15,12,7,5,1.50,4.00,6.00,1.55,3.90,5.80,1.80,2.00,1.60,4.50,1.90,-1.0,1.95\n"
    "E0,10/08/19,15:00, Third FC ,Fourth FC,3,0,H,0,0,D,10,11,4,3,2.50,3.20,2.80,2.40,3.30,2.90,0.0,2.10,,,,,\n"
)


def test_parse_odds_column():
    assert parse_odds_column("PSCH") == ("pinnacle", "1X2", "H", "closing")
    assert parse_odds_column("PSH") == ("pinnacle", "1X2", "H", "pre_closing")
    assert parse_odds_column("PC>2.5") == ("pinnacle", "OU25", "O", "closing")
    assert parse_odds_column("AvgC<2.5") == ("market_avg", "OU25", "U", "closing")
    assert parse_odds_column("BFDH") == ("betfred", "1X2", "H", "pre_closing")
    assert parse_odds_column("BFD") == ("betfair", "1X2", "D", "pre_closing")   # old Betfair draw
    assert parse_odds_column("BFECA") == ("betfair_exchange", "1X2", "A", "closing")
    assert parse_odds_column("BbAv>2.5") == ("betbrain_avg", "OU25", "O", "pre_closing")
    for c in ("AHh", "B365AHH", "Bb1X2", "BbOU", "FTHG", "HomeTeam", "MaxCAHH"):
        assert parse_odds_column(c) is None


def test_parse_date_two_and_four_digit_years():
    assert parse_date("18/08/12") == dt.date(2012, 8, 18)
    assert parse_date("18/08/2012") == dt.date(2012, 8, 18)
    assert parse_date("garbage") is None


def test_parse_results_file_labels_and_rejects():
    p = parse_results_file(CSV.encode("utf-8"), "E0", "1920")
    assert len(p.matches) == 2
    assert p.matches.home_team.tolist() == ["Home FC", "Third FC"]  # whitespace stripped
    o = p.odds
    assert set(o.odds_type) == {"closing", "pre_closing"}
    assert ((o.bookmaker == "pinnacle") & (o.odds_type == "closing")).sum() == 6
    assert any(r[1] == "odds_le_1" for r in p.rejects)  # AvgC>2.5 = 0.0 rejected, not stored
    assert (o.price > 1).all()


def test_trailing_empty_fields_recovered():
    csv = "Div,Date,HomeTeam,AwayTeam,FTHG,FTAG,FTR\nN1,26/12/07,A,B,2,2,D,,,\nN1,27/12/07,C,D,1,0,H\n"
    p = parse_results_file(csv.encode(), "N1", "0708")
    assert len(p.matches) == 2 and not p.rejects


def test_ingest_idempotent(tmp_path):
    f = tmp_path / "E0.csv"
    f.write_bytes(CSV.encode("utf-8"))
    con = connect(tmp_path / "t.sqlite")
    r1 = ingest_file(con, "E0", "1920", f)
    n_m = con.execute("SELECT COUNT(*) FROM matches").fetchone()[0]
    n_o = con.execute("SELECT COUNT(*) FROM odds").fetchone()[0]
    r2 = ingest_file(con, "E0", "1920", f)
    assert r1["status"] == "ingested" and r2["status"] == "unchanged"
    r3 = ingest_file(con, "E0", "1920", f, force=True)  # forced re-parse must not duplicate
    assert r3["status"] == "ingested"
    assert con.execute("SELECT COUNT(*) FROM matches").fetchone()[0] == n_m == 2
    assert con.execute("SELECT COUNT(*) FROM odds").fetchone()[0] == n_o
    sf = con.execute("SELECT sha256, downloaded_at_utc FROM source_files").fetchall()
    assert len(sf) == 1 and len(sf[0][0]) == 64 and sf[0][1]
    # kickoff time stored as published, never invented; odds have no timestamp
    assert con.execute("SELECT COUNT(*) FROM odds WHERE observed_at_utc IS NOT NULL").fetchone()[0] == 0


def test_real_db_no_duplicates_and_counts(real_con):
    dup = real_con.execute("SELECT COUNT(*) FROM (SELECT league,season,home_team,away_team,COUNT(*) c "
                           "FROM matches GROUP BY 1,2,3,4 HAVING c>1)").fetchone()[0]
    assert dup == 0
    # every source file's parsed row count equals the matches stored for it
    rows = pd.read_sql("SELECT f.league, f.season, f.n_rows, COUNT(m.match_id) n FROM source_files f "
                       "LEFT JOIN matches m ON m.league=f.league AND m.season=f.season GROUP BY f.file_id", real_con)
    assert (rows.n_rows == rows.n).all()
    assert real_con.execute("SELECT COUNT(*) FROM odds WHERE price <= 1").fetchone()[0] == 0
