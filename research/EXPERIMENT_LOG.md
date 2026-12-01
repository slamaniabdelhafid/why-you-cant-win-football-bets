# Experiment log (Phase 3)

Every experiment: hypothesis, method, result, conclusion. Development data only (≤ 2023/24); the
holdout (2024/25–2025/26) is never loaded (enforced by `edgelab.data.access`). All numbers come from
the scripts named; outputs are in `research/phase3/results/`. Seed 20261130 unless stated.

Variant counting: **model variants** (configurations whose out-of-sample scores we looked at) and
**strategy variants** (betting rules whose returns or CLV we looked at) are tallied separately at the
bottom and in `docs/ROADMAP.md`.

---

## E1: Margin-removal method (C1)
- **Hypothesis:** FLB-aware methods (Shin, power, odds-ratio) give better-calibrated probabilities than
  proportional normalisation (literature: Štrumbelj 2014; Clarke et al. 2017).
- **Method:** `research/phase3/c1_margin_removal.py`. Five methods on identical matches for six odds sets:
  Pinnacle closing 1X2 (top 5, 2012/13–2023/24, n = 21,733), avg and B365 closing 1X2 (2019/20–2023/24),
  Pinnacle and avg closing O/U 2.5, Pinnacle pre-closing 1X2; repeated for E1/N1/P1. Log loss, Brier,
  RPS, ECE, calibration slope; paired matchweek-cluster tests vs proportional, and power vs Shin.
- **Result:** Proportional is under-confident (calibration slope 1.05–1.13) and worse than every
  FLB-aware method: ΔLL ≈ −0.00013 (top 5 Pinnacle 1X2, p ≈ 0.1–0.2), significant in the expansion
  leagues (p < 0.03) and for Pinnacle O/U (p ≈ 0.03–0.05). Power has the lowest log loss in 10/12
  sets, but power vs Shin is never significant (all p > 0.1). Book sharpness on identical top-5 matches
  (2019/20–2023/24): avg closing vs Pinnacle ΔLL = +0.00023 (p = 0.27); B365 +0.00054 (p = 0.13).
- **Conclusion:** Market baseline = **power-devigged closing odds** (Pinnacle first, then Betfair Exchange,
  then market average). Shin is kept as a sensitivity check. Avg closing is statistically as sharp
  as Pinnacle, so the post-January-2026 fallback is acceptable. Residual FLB after power devig is small
  (largest: 1.3–1.6 favourites, z ≈ +1.5).

## E2: Rating/goal/ML models vs the closing market (C2 + C3)
- **Hypothesis (null expected from the literature):** models built only on public results and stats data can't
  match the closing market's probabilities.
- **Method:** Hyperparameters tuned only on 2008/09–2011/12 (`c2_ratings.py`: 71 Elo/pi configs by coordinate
  descent; grids widened twice after boundary optima. `c2_dixon_coles.py`: 8 configs. `c2_ml.py`: 22 configs on
  a 2011/12 validation season, with the LR C grid widened after a boundary optimum). Out-of-sample season
  walk-forward 2012/13–2023/24. Dixon–Coles refit twice weekly: 4,252 fits, 100% converged, ρ mean −0.047 (range
  −0.195…0.125), home effect 0.25 log-goals. `c3_compare.py` scores everything on identical matches vs
  power-devigged Pinnacle closing, with matchweek-cluster bootstrap CIs and a cluster-robust DM test.
- **Result (1X2, top 5, n = 21,733):** market LL 0.96279. Every model is worse: Elo +0.0199, pi +0.0214,
  Elo+pi +0.0197, DC +0.0198, LR +0.0150, LightGBM +0.0161, ensemble +0.0158 nats/match (all p < 1e-30;
  every league and every season positive). O/U 2.5 (top 5, n = 8,955): DC +0.0106, LR +0.0125,
  LightGBM +0.0103, ensemble +0.0076 (p < 1e-9). Expansion leagues: same picture (ΔLL +0.005…+0.018).
- **Information test:** the out-of-sample blend (market + model) is never significantly better than the market
  or than a recalibrated market. In the expansion leagues the blends are significantly *worse* (overfitting).
  The full-period model weight b is **negative** for 1X2 top 5 (−0.08…−0.12, z ≈ −1.6…−2.4).
- **Conclusion:** no model adds information beyond the closing market. ML on engineered features is the best
  of the models but is still ~0.015 nats/match behind. Simple ≈ complex relative to the gap.

## E3: Where do models lose? (C6 D1–D4, `c6_diagnostics.py`)
- **Hypotheses:** (a) the gap is largest early in the season / with promoted teams (stale information);
  (b) DC under-predicts draws (Karlis & Ntzoufras); (c) model–market disagreements contain information.
- **Results:** (a) Supported. 1X2 top-5 ΔLL early season (<15%) 0.017–0.026 vs mid-season 0.012–0.017, and
  promoted-team matches 0.018–0.026 vs 0.014–0.021 otherwise. (b) Rejected. Draw calibration is fine
  (market 0.248, DC 0.251, observed 0.251), so no diagonal inflation is needed. DC is worst for heavy
  favourites (fav < 1.5: +0.0235 vs ~0.013 for others), consistent with ridge shrinkage of strong teams
  (cal. slope 1.08). (c) The disagreement runs the *market's* way. Outcomes the model rates >10pp below
  the market win slightly *more* often than the market says (+2.2pp, naive z ≈ 2.5). Line movement
  (pre-closing → closing) is weakly predicted by LR (slope 0.026, t = 6.3) and LightGBM (t = 4.4), not by
  Elo/pi/DC (slopes ≤ 0). Nothing predicts O/U line movement.
- **Conclusion:** the market already has the models' information plus team news. The only model-side signal
  is that rolling form/shot features slightly anticipate line moves.

## E4: Historical CLV of model selections (C4, `c4_clv.py`), 56 strategy variants
- **Hypothesis:** if a model has an edge, its selections at pre-closing odds should beat the closing line.
- **Method:** bet when q·o_pre − 1 > {0, 2, 5, 10}%, for 4 (1X2) or 3 (O/U) models, at Pinnacle pre-closing or
  market-avg pre-closing prices. Fair CLV = o_pre·p_close − 1 against power-devigged Pinnacle closing.
- **Result:** all 56 variants have negative fair CLV (−3.2% … −8.7%, all CIs below 0), mostly worse than
  the no-model baseline of backing every outcome (−3.2% Pinnacle pre / −5.6% avg pre). Higher thresholds make it
  worse (adverse selection). The closest to zero is low odds (1.0–1.3: −0.3% to −0.7%), because the margin is
  small there, not because of skill.
- **Conclusion:** no evidence of an edge via CLV.

## E5: Selection skill net of odds composition (`c6_iterations.py`)
- **Hypothesis:** E4's negative CLV is partly composition (models pick long odds, which carry more margin).
  Compare against all outcomes in the same odds bin.
- **Result:** excess fair CLV: LightGBM +0.56pp (t = 6.2), ensemble +0.25pp (t = 2.5), Elo/pi and DC ≈ 0, all O/U ≈ 0.
- **Conclusion:** a real but tiny signal (consistent with E3-D4) that is an order of magnitude smaller than
  the ~3% pre-closing margin. Not exploitable as a value-betting edge.

## E6: "Market disagreement" (data-mined from E3c), 16 strategy variants
- **Hypothesis:** backing outcomes where market prob exceeds model prob by > δ is profitable (the market
  under-adjusts away from rating-based views).
- **Result:** δ = 0.10 variants: ROI +1.9% … +4.6% (e.g. Elo+pi at Pinnacle closing +3.9%, 3,257 bets, 11/12
  seasons positive; Elo+pi at Pinnacle pre-closing +4.3%, 2,507 bets, p = 0.035). **Holm-adjusted across the
  16-variant family, every p ≥ 0.38.** δ = 0.05 variants ≈ 0.
- **Power:** at its observed size (+4%), a 2-season holdout (~418 bets) has only ~19% power.
- **Conclusion:** not significant after multiple-testing correction. Recorded as a *hypothesis* only
  (a candidate for pre-registration, not a finding).

## E7: Low odds 1.10–1.30 (user interest), 13 strategy variants
- **Result (all favourites in range, 2012/13–2023/24):** Pinnacle closing ROI −1.8% [−4.0, +0.3] (n = 1,791);
  market-average closing −6.3% [−10.1, −2.6] (n = 714, 2019/20+, p = 0.002); Pinnacle pre-closing −0.8%.
  Win rate 81% vs 82.6% break-even. Model filter (ensemble q > pre-closing market): +2.6% [−2.2, +7.2], n = 376, ns.
- **Conclusion:** no edge. At typical soft-book (average) prices this range loses significantly. Detecting a
  +2% edge at 1.20 needs ~3,600 bets at 80% power (~25 seasons at the observed ~150/season).

## E8: Information beyond the PRE-CLOSING market (`c6_e8_preclose_info.py`)
- **Hypothesis:** even if models can't beat the close, they might add information relative to the
  Friday/Tuesday price a live bettor actually faces.
- **Result:** closing beats pre-closing by −0.0027 nats (top 5 1X2, p < 1e-5), which is information arriving
  late. No model blend beats the pre-closing market in the top 5 (all CIs include 0). In the expansion
  leagues, several blends are significantly worse. Model weight b is again negative for 1X2: z ≈ −2.5 to −2.8
  for Elo/pi/DC/ensemble, −1.2 and −1.5 for LR/LightGBM.
- **Conclusion:** no exploitable information even at pre-closing prices.

## Phase 4

## E9: Consensus deviation (Kaunitz et al. 2017 style), 72 strategy variants (`research/phase4/s2_consensus.py`)
- **Rule (verified against the authors' code `beatTheBookie.m`):** edge_k = (1/avg_k − marg)·price_k − 1, back the single
  max-edge outcome if edge > 0. We added a power-devig consensus variant (p·price − 1 > τ). Grid: marg ∈ {0.02, 0.03, 0.05},
  τ ∈ {0, 0.02, 0.05}; price sources: Max, Max capped at 1.05 × best named book, best named book, best named sportsbook
  (no Pinnacle), Bet365; 1X2 and O/U 2.5; pre-closing prices (decision time); all 8 leagues; 2019/20–2023/24.
  60 implementable + 12 closing-odds reference variants (one variant placed no bets).
- **Pre-specified decision rule** (written into the script docstring before running): include as holdout test 3 only if
  SPA p (ROI) < 0.05 AND some gettable-price variant has Holm-significant positive ROI AND CLV.
- **Result, ROI:** nothing survives. SPA consistent p = 0.38 (all 60), 0.78 (48 gettable-price). Best gettable ROI
  +1.6% [−0.7, +4.0] (1X2|P0|max_cap5, 10,613 bets). Closing-odds reference: +6.1% (1X2|K0.03, p = 0.01), not
  significant after correction and not implementable.
- **Result, CLV:** strongly positive and robust. SPA p < 0.001; 27 variants Holm-significant. Examples: 1X2|P0|soft_best
  +1.5% [+1.0, +2.1] (1,922 bets), 1X2|K0.02|soft_best +2.3%, 1X2|P0|max_cap5 +0.8% (10,613 bets).
- **Are the Max prices real?** 12–76% of Max-price bets have Max > 1.05 × best named book. Those outliers carry a large
  share of the profit (e.g. 1X2|P0.02: +94.7 of −7.2 units) and ~half the CLV. Excluding them, Max-price ROI is ≈ 0 or
  negative. Prices from named sportsbooks keep positive CLV.
- **Robustness (`s2b_clv_robustness.py`):** CLV stays positive with Shin/proportional devig, with a market-average closing
  benchmark, without arbitrage-like Max books, and in every season (2019/20–2023/24). A placebo (same price source,
  random outcome) gives −0.7% to −3.7%.
- **Conclusion:** consensus deviation finds prices that beat the closing line (mostly slow soft books, which matches
  Kaunitz et al.), but the sample can't show realised profit. By the pre-specified rule it is **not** pre-registered.
  Practical limit: bookmakers restrict winning accounts (the authors' were restricted), and the snapshot timing of
  football-data prices is unknown.

## E10: Backtests and the data-snooping audit (`s3_backtest.py`, `s3_global_spa.py`)
- **H-DISAGREE** (E6 rule, Elo+pi, δ = 0.10, pre-closing): ROI +4.5% [+0.3, +8.4] but **fair CLV −1.6% [−2.0, −1.3]
  and negative in all 12 seasons.** The bets were systematically worse than the closing line, so the ROI is
  almost certainly luck. Holdout prediction: CLV test fails.
- **Global audit:** all 160 rebuilt development variants (C4, E6, E7, E9) on 482 matchweeks. ROI: RC p = 0.77,
  SPA p = 0.28; **0 variants with Holm-significant positive ROI** (52 significantly negative). CLV: SPA p < 0.001,
  driven only by E9 consensus-deviation variants.
- **Frozen pipeline check (`s3_verify_pipeline.py`):** re-predicting 2022/23–2023/24 from scratch reproduces Phase 3
  exactly (Elo+pi, LightGBM) or within 7e-4 (Dixon–Coles warm starts).

## E11: The pre-registered holdout run (2024/25 + 2025/26), run once
Pre-registration `docs/PREREGISTRATION.md` (550ac31, Amendment 1 adding test 3 in 064f916); unlock 778f495; outputs
committed unchanged in 2b4d8b3; re-locked 80b0cea. Holm across 3 tests, one-sided α = 0.05.
- **Test 1 H-INFO: FAILURE.** b = −0.232 (SE 0.130, 95% CI −0.487 to +0.022), p = 0.963, Holm 1.0. n = 3,504.
  Ensemble ΔLL vs market +0.0178 [+0.0121, +0.0229].
- **Test 2 H-DISAGREE: FAILURE.** 352 bets, CLV −3.13% [−4.11, −2.17], p ≈ 1, Holm 1.0. ROI +7.2% [−3.1, +17.4] (luck).
- **Test 3 C-SOFT: SUCCESS.** 1,373 bets, CLV +1.19% [+0.75, +1.58], p = 2.2e-7, Holm 6.7e-7. ROI (descriptive)
  +2.0% [−3.3, +7.4]. Post-hoc description (`holdout_descriptive.py`): 826 bets priced by 1xBet (CLV +1.8%);
  2025/26 CLV +0.5% [−0.1, +1.2]; vs Betfair Exchange closing ≈ 0.0%.
- $5 stakes went bust in the real sequence for both betting tests (after 22 and 18 bets); 1% stakes never did.

---

## Variant tallies (cumulative)
- **Strategy variants** (betting rules whose returns or CLV were examined): Phase 1: 1; C4: 56 (+4 no-model
  baselines); E6: 16; E7: 13; Phase 4 E9: 72 (60 implementable + 12 closing-odds reference). **Total 162** (incl.
  baselines). Holdout: **1 use** (E11, the pre-registered run; now used up).
- **Model configurations** scored: tuning period only: Elo/pi 71, DC 8, ML 22. On development evaluation seasons
  (never used for tuning): 7 models (1X2) + 4 (O/U), 5 margin methods, plus blends (C3 22, E8 22).
