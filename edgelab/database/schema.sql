-- Football Edge Lab SQLite schema (Phase 2). Idempotent: safe to run repeatedly.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL);

CREATE TABLE IF NOT EXISTS leagues (
    code TEXT PRIMARY KEY, name TEXT, country TEXT, tier INTEGER, pool TEXT, enabled INTEGER
);

-- One row per downloaded source file version (sha256 identifies content).
CREATE TABLE IF NOT EXISTS source_files (
    file_id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,              -- 'football-data.co.uk'
    url TEXT NOT NULL,
    local_path TEXT NOT NULL,
    league TEXT, season TEXT,
    sha256 TEXT NOT NULL,
    downloaded_at_utc TEXT NOT NULL,   -- when the file was fetched (file mtime if fetched earlier)
    ingested_at_utc TEXT NOT NULL,
    n_rows INTEGER,
    warnings TEXT,
    UNIQUE (url, sha256)
);

-- Canonical team names (canonical = football-data.co.uk spelling) and per-source aliases.
CREATE TABLE IF NOT EXISTS team_aliases (
    source TEXT NOT NULL, alias TEXT NOT NULL, canonical TEXT NOT NULL,
    PRIMARY KEY (source, alias)
);

CREATE TABLE IF NOT EXISTS matches (
    match_id INTEGER PRIMARY KEY AUTOINCREMENT,
    league TEXT NOT NULL, season TEXT NOT NULL,
    match_date TEXT NOT NULL,          -- ISO date (local date as published)
    kickoff_time TEXT,                 -- 'HH:MM' as published (UK time per source); NULL before 2019/20, never imputed
    home_team TEXT NOT NULL, away_team TEXT NOT NULL,
    fthg INTEGER, ftag INTEGER, ftr TEXT, hthg INTEGER, htag INTEGER, htr TEXT,
    hs INTEGER, "as" INTEGER, hst INTEGER, ast INTEGER, hc INTEGER, ac INTEGER,
    hf INTEGER, af INTEGER, hy INTEGER, ay INTEGER, hr INTEGER, ar INTEGER,
    hxg REAL, axg REAL, referee TEXT,
    source_file_id INTEGER REFERENCES source_files(file_id),
    updated_at_utc TEXT NOT NULL,
    UNIQUE (league, season, home_team, away_team)
);
CREATE INDEX IF NOT EXISTS ix_matches_date ON matches(match_date);
CREATE INDEX IF NOT EXISTS ix_matches_ls ON matches(league, season);

-- Long-format odds. odds_type: 'pre_closing' | 'closing' | 'live_snapshot'.
-- observed_at_utc is NULL unless this system observed the price itself (never invented).
CREATE TABLE IF NOT EXISTS odds (
    match_id INTEGER NOT NULL REFERENCES matches(match_id),
    bookmaker TEXT NOT NULL,
    market TEXT NOT NULL,              -- '1X2' | 'OU25'
    selection TEXT NOT NULL,           -- 'H','D','A' | 'O','U'
    odds_type TEXT NOT NULL,
    price REAL NOT NULL CHECK (price > 1.0),
    observed_at_utc TEXT,
    source_file_id INTEGER REFERENCES source_files(file_id),
    PRIMARY KEY (match_id, bookmaker, market, selection, odds_type)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS data_quality (
    run_at_utc TEXT NOT NULL, league TEXT, season TEXT,
    check_name TEXT NOT NULL, value REAL, passed INTEGER, detail TEXT
);

-- Rejected rows from ingestion (kept for audit, never silently dropped).
CREATE TABLE IF NOT EXISTS ingestion_rejects (
    source_file_id INTEGER, row_index INTEGER, reason TEXT, raw TEXT
);
