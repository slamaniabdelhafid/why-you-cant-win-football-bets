"""C5: Power analysis: how many bets / matches are needed to detect an edge?

1. Flat-stake ROI. Per-bet return R = o*1{win} - 1. Under a true edge e (expected ROI), with p = (1+e)/o,
   Var(R) = o^2 p (1-p). For a set of bets with odds o_j the variance of the mean is (1/n^2) sum Var(R_j),
   so n_required = ((z_{1-a/2} + z_{1-b}) * sigma / e)^2 with sigma^2 = mean_j o_j^2 p_j (1-p_j).
   Evaluated on (i) fixed odds 1.2, 1.5, 2, 3, 5 and (ii) the empirical odds of each candidate bet set
   from C4 (threshold 0.02), times the matchweek design effect measured on those bets.
2. CLV. Detecting a mean fair-CLV of c needs n = ((z+z) sd_clv / c)^2 bets (sd from C4).
3. Model vs market log loss. Detecting a mean per-match log-loss improvement of delta needs
   n = ((z+z) sd_d / delta)^2 * design effect, with sd_d measured for the C3 models.
alpha = 0.05 two-sided, power 0.8.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

from common import OUT

Z = norm.ppf(0.975) + norm.ppf(0.8)
EDGES = [0.01, 0.02, 0.05]


def n_flat(odds: np.ndarray, e: float) -> float:
    p = np.clip((1 + e) / odds, 1e-6, 1 - 1e-6)
    sigma2 = np.mean(odds ** 2 * p * (1 - p))
    return (Z ** 2) * sigma2 / e ** 2


def main():
    lines = ["# C5: power analysis", "", f"α = 0.05 two-sided, power = 0.80 → (z₀.₉₇₅ + z₀.₈₀)² = {Z ** 2:.2f}.", "",
             "## 1. Bets needed to detect a flat-stake ROI edge at fixed odds (independent bets)", "",
             "| odds | break-even win rate | n for +1% | n for +2% | n for +5% |", "|---|---|---|---|---|"]
    for o in (1.10, 1.20, 1.30, 1.5, 2.0, 3.0, 5.0):
        ns = [n_flat(np.array([o]), e) for e in EDGES]
        lines.append(f"| {o:.2f} | {1 / o:.1%} | {ns[0]:,.0f} | {ns[1]:,.0f} | {ns[2]:,.0f} |")
    c4 = pd.read_csv(OUT / "c4_clv.csv")
    bo = pd.read_csv(OUT / "c4_clv_by_odds.csv") if (OUT / "c4_clv_by_odds.csv").exists() else None
    cand = c4[(c4.threshold == 0.02) & (c4.price == "pinnacle_pre")]
    lines += ["", "## 2. Candidate bet sets from C4 (threshold 0.02, Pinnacle pre-closing price)", "",
              "σ_R = observed SD of flat-stake returns; bets/season = development-period average (top 5).",
              "", "| market | model | bets | bets/season | avg odds | σ_R | n for +1% | +2% | +5% | "
              "years to +2% | sd(fair CLV) | n to detect CLV +1% |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in cand.itertuples():
        n_seasons = 12 if r.market == "1X2" else 5
        per_season = r.n_bets / n_seasons
        ns = [(Z * r.sd_pl / e) ** 2 for e in EDGES]
        n_clv = (Z * r.sd_clv / 0.01) ** 2
        lines.append(f"| {r.market} | {r.model} | {r.n_bets:,} | {per_season:,.0f} | {r.avg_odds:.2f} | {r.sd_pl:.2f} | "
                     f"{ns[0]:,.0f} | {ns[1]:,.0f} | {ns[2]:,.0f} | {ns[1] / per_season:,.1f} | {r.sd_clv:.3f} | "
                     f"{n_clv:,.0f} |")
    c3 = []
    for f in sorted(OUT.glob("c3_*_top5_models.csv")):
        c3.append(pd.read_csv(f).assign(file=f.name))
    lines += ["", "## 3. Matches needed to detect a log-loss improvement over the market", "",
              "Per-match SD of the log-loss difference (model − market) and the matchweek design effect come from "
              "`c5_ld_sd.csv` (research/phase3/c5_ld_sd.py).", ""]
    sd = pd.read_csv(OUT / "c5_ld_sd.csv") if (OUT / "c5_ld_sd.csv").exists() else None
    if sd is not None:
        lines += ["| market | model | sd(d) | design effect | n for Δ=0.001 | n for Δ=0.002 | n for Δ=0.005 |",
                  "|---|---|---|---|---|---|---|"]
        for r in sd.itertuples():
            ns = [(Z * r.sd / dl) ** 2 * r.deff for dl in (0.001, 0.002, 0.005)]
            lines.append(f"| {r.market} | {r.model} | {r.sd:.4f} | {r.deff:.2f} | {ns[0]:,.0f} | {ns[1]:,.0f} | {ns[2]:,.0f} |")
    (OUT / "c5_power.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
