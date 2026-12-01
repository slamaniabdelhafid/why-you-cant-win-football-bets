"""POST-HOC DESCRIPTIVE breakdowns of the committed holdout bet tables (results/holdout/*_bets.csv).

Reads only the files the single pre-registered run wrote. It does not load the database, does not test anything,
and its numbers carry no verdict. They describe where the pre-registered results came from.

    python holdout_descriptive.py    -> results/holdout_descriptive.md
"""
from __future__ import annotations

import pandas as pd

from p4common import OUT, SEED
from edgelab.backtest.engine import summarise

H = OUT / "holdout"


def block(b: pd.DataFrame, by: str) -> pd.DataFrame:
    rows = []
    for k, g in b.groupby(by):
        s = summarise(g, 1000, SEED) if g.week.nunique() > 1 else {}
        rows.append({by: k, "bets": len(g), "avg_odds": g.price.mean(), "ROI": g.pl.mean(),
                     "ROI_lo": s.get("roi_lo"), "ROI_hi": s.get("roi_hi"), "CLV": g.fair_clv.mean(),
                     "CLV_lo": s.get("clv_lo"), "CLV_hi": s.get("clv_hi")})
    return pd.DataFrame(rows)


def fmt(df: pd.DataFrame) -> str:
    d = df.copy()
    for c in d.columns:
        if c in ("ROI", "ROI_lo", "ROI_hi", "CLV", "CLV_lo", "CLV_hi"):
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else f"{100 * v:+.1f}%")
        elif c == "avg_odds":
            d[c] = d[c].map(lambda v: f"{v:.2f}")
    d = d.fillna("").astype(str)
    rows = ["| " + " | ".join(d.columns) + " |", "|" + "---|" * len(d.columns)]
    return "\n".join(rows + ["| " + " | ".join(r) + " |" for r in d.to_numpy()])


def main():
    lines = ["# Holdout: post-hoc descriptive breakdowns (no tests, no verdicts)", "",
             "Source: the bet tables written by the single pre-registered run (`results/holdout/`). "
             "CIs are matchweek-cluster bootstrap, 1,000 resamples; they describe, they do not test.", ""]
    for name, title in (("test2", "Test 2: H-DISAGREE"), ("test3", "Test 3: C-SOFT soft-book consensus")):
        b = pd.read_csv(H / f"{name}_bets.csv", parse_dates=["match_date"])
        b["quarter"] = b.match_date.dt.to_period("Q").astype(str)
        lines += [f"## {title} ({len(b)} bets)", ""]
        for by in ("season", "league", "quarter", "close_source", "price_book"):
            lines += [f"### by {by}", "", fmt(block(b, by)), ""]
    (OUT / "holdout_descriptive.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
