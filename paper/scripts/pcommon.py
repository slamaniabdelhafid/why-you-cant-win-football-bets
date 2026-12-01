"""Shared paths and plotting style for the paper scripts. Every script in paper/scripts reads only committed
result files (research/phase3/results, research/phase4/results, research/phase4/results/holdout), the development
caches rebuilt by the Phase 3 scripts, or the database for coverage counts. Nothing here re-tests the holdout."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"
GEN = PAPER / "generated"
DATA = GEN / "data"            # committed intermediate CSV/JSON produced by paper scripts
FIG = PAPER / "figures"
TAB = PAPER / "tables"
P3 = ROOT / "research" / "phase3" / "results"
P4 = ROOT / "research" / "phase4" / "results"
HO = P4 / "holdout"
# Per-bet holdout tables contain Football-Data.co.uk prices and are not redistributed (no redistribution rights).
# They live in the gitignored private/ folder, or wherever research/phase4/rebuild_bet_tables.py regenerated them.
HO_BETS = next((d for d in (ROOT / "private" / "holdout_bets", HO) if (d / "test3_bets.csv").exists()), None)
SEED = 20261130
for p in (ROOT, ROOT / "research" / "phase3", ROOT / "research" / "phase4"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
for d in (GEN, DATA, FIG, TAB):
    d.mkdir(parents=True, exist_ok=True)

LEAGUE_NAMES = {"E0": "England 1", "E1": "England 2", "SP1": "Spain 1", "I1": "Italy 1", "D1": "Germany 1",
                "F1": "France 1", "N1": "Netherlands 1", "P1": "Portugal 1"}
BOOK_NAMES = {"1xbet": "1xBet", "bet365": "Bet365", "betandwin": "Bet\\&Win", "betfair": "Betfair Sportsbook",
              "betfred": "Betfred", "betmgm": "BetMGM", "betvictor": "BetVictor", "coral": "Coral",
              "interwetten": "Interwetten", "ladbrokes": "Ladbrokes", "paddypower": "Paddy Power", "skybet": "Sky Bet",
              "williamhill": "William Hill", "pinnacle": "Pinnacle", "market_avg": "Market average",
              "betfair_exchange": "Betfair Exchange"}
CLOSE_NAMES = {"pinnacle_closing": "Pinnacle closing", "betfair_exchange_closing": "Betfair Exchange closing",
               "market_avg_closing": "Market-average closing"}


def season_label(s: str) -> str:
    return f"20{s[:2]}/{s[2:]}"


def style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["DejaVu Serif"], "font.size": 9, "axes.titlesize": 9.5,
        "axes.labelsize": 9, "legend.fontsize": 7.5, "xtick.labelsize": 8, "ytick.labelsize": 8,
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25,
        "grid.linewidth": 0.5, "figure.dpi": 150, "savefig.bbox": "tight", "lines.linewidth": 1.3})
    return plt


# colour-blind-safe palette (Okabe-Ito)
C = {"blue": "#0072B2", "orange": "#E69F00", "green": "#009E73", "red": "#D55E00", "purple": "#CC79A7",
     "sky": "#56B4E9", "yellow": "#F0E442", "grey": "#666666", "black": "#000000"}


def save(fig, name: str):
    fig.savefig(FIG / f"{name}.pdf", metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(FIG / f"{name}.png", dpi=220, metadata={"Software": None})
