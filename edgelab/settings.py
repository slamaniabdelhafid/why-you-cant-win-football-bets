"""Configuration loading. All YAML lives in <project>/config."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = PROJECT_ROOT / "config"


def _load(name: str) -> dict:
    with open(CONFIG_DIR / name, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


@dataclass(frozen=True)
class Settings:
    raw: dict
    leagues: dict
    holdout: dict

    @property
    def raw_dir(self) -> Path:
        return PROJECT_ROOT / self.raw["paths"]["raw_dir"]

    @property
    def db_path(self) -> Path:
        return PROJECT_ROOT / self.raw["paths"]["db_path"]

    @property
    def research_dir(self) -> Path:
        return PROJECT_ROOT / self.raw["paths"]["research_dir"]

    @property
    def seed(self) -> int:
        return int(self.raw["seed"])

    def league_codes(self, enabled_only: bool = True) -> list[str]:
        return [c for c, v in self.leagues["leagues"].items() if v["enabled"] or not enabled_only]

    def pool_of(self, league: str) -> str:
        return self.leagues["leagues"][league]["pool"]

    def config_hash(self) -> str:
        blob = json.dumps([self.raw, self.leagues, self.holdout], sort_keys=True, default=str)
        return hashlib.sha256(blob.encode()).hexdigest()[:12]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(_load("settings.yaml"), _load("leagues.yaml"), _load("holdout.yaml"))


def all_seasons(first: str = "0506", last: str = "2627") -> list[str]:
    """Season codes like '0506','0607',... inclusive."""
    a, b = int(first[:2]), int(last[:2])
    return [f"{y:02d}{(y + 1) % 100:02d}" for y in range(a, b + 1)]


def season_start_year(season: str) -> int:
    return 2000 + int(season[:2])
