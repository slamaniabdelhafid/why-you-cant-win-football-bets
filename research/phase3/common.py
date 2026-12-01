"""Shared helpers for Phase 3 research scripts (development data only)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from edgelab.data.access import assert_no_holdout_targets, load_matches  # noqa: E402
from edgelab.data.market import attach_odds  # noqa: E402
from edgelab.database.db import connect  # noqa: E402

OUT = ROOT / "research" / "phase3" / "results"
OUT.mkdir(parents=True, exist_ok=True)
CACHE = ROOT / "research" / "phase3" / "cache"
CACHE.mkdir(parents=True, exist_ok=True)
TOP5 = ["E0", "SP1", "I1", "D1", "F1"]
SEED = 20261130


def dev_dataset(refresh: bool = False) -> pd.DataFrame:
    """All development matches (<= 2023/24, all 8 leagues) with results and wide odds. Cached."""
    f = CACHE / "dev_matches_odds.pkl"
    if f.exists() and not refresh:
        return pd.read_pickle(f)
    con = connect()
    m = load_matches(con, "development")
    m = m[m.ftr.notna()].copy()
    df = attach_odds(con, m)
    assert_no_holdout_targets(df)
    df.to_pickle(f)
    return df


def save_json(obj, name: str) -> None:
    (OUT / name).write_text(json.dumps(obj, indent=2, default=float), encoding="utf-8")


def fmt(x, nd=4):
    return "nan" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{nd}f}"
