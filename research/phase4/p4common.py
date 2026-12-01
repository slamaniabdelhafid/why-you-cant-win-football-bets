"""Shared helpers for Phase 4 research scripts (development data only unless a script says otherwise)."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research" / "phase3"))

from common import CACHE, SEED, TOP5, dev_dataset  # noqa: E402,F401

OUT = HERE / "results"
OUT.mkdir(parents=True, exist_ok=True)
EXPANSION = ["E1", "N1", "P1"]
