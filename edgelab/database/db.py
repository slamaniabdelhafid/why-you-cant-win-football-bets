"""SQLite connection helpers."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from edgelab.settings import get_settings

SCHEMA_FILE = Path(__file__).with_name("schema.sql")
SCHEMA_VERSION = 1


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path else get_settings().db_path
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path))
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL") if str(path) != ":memory:" else None
    init_schema(con)
    return con


def init_schema(con: sqlite3.Connection) -> None:
    con.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
    if con.execute("SELECT COUNT(*) FROM schema_version").fetchone()[0] == 0:
        con.execute("INSERT INTO schema_version VALUES (?)", (SCHEMA_VERSION,))
    s = get_settings()
    for code, v in s.leagues["leagues"].items():
        con.execute(
            "INSERT OR REPLACE INTO leagues VALUES (?,?,?,?,?,?)",
            (code, v["name"], v["country"], v["tier"], v["pool"], int(v["enabled"])),
        )
    con.commit()
