# Phase 3 report: models, mathematics and evaluation

Date: 2026-11-30. Scope: **development data only** (results ≤ 2023/24). The holdout (2024/25–2025/26) was
never loaded; the data-access layer enforces this. Every number below comes from scripts in
`research/phase3/` (outputs in `research/phase3/results/`, step-by-step reasoning in `research/EXPERIMENT_LOG.md`).

---

## 1. The answer

> **Does any model add information beyond the closing market on unseen development data?**
> **No.** Out of sample, across 2012/13–2023/24 (top 5: 21,733 matches 1X2; 8,955 matches O/U 2.5), every
> model is significantly *worse* than the power-devigged Pinnacle closing line, and no model, blended with
> the market, improves on the market. The 95% upper bound on any model's added information is about
> **0.0003 nats per match** (1X2). In growth terms that is at most ~0.03% bankroll growth per match even at
> margin-free odds, against a real bookmaker margin of 2–6%. The same holds against the earlier
> **pre-closing** price a live bettor actually gets. All 90 strategy variants tested had negative CLV or
> returns that aren't significant after multiple-testing correction.

How confident: very, for the **absence of a usable edge** with these data and models. The model-vs-market
gaps are ~7–17 cluster-robust standard errors from zero (1X2 ≈ 15 SE). The information tests have tight CIs centred on zero. These
are *closed* questions on 12 seasons × 5 leagues. What the data *can't* do is rule out small, niche edges
(e.g. ≤ 2–4% ROI in a few hundred bets a season), because detecting those needs tens of thousands of bets (§6).

## 2. What was built (Phase 3)

| Component | File | Notes |
|---|---|---|
| Margin removal: proportional, additive, power, Shin, odds-ratio | `edgelab/odds/margin.py` | vectorised exact solvers, 14 tests |
| Scoring rules, calibration, paired tests | `edgelab/evaluation/` | log loss, Brier, RPS, ECE, calibration slope; matchweek-cluster bootstrap + cluster-robust DM |
| Elo (goal-diff), pi-ratings, ordered logit | `edgelab/features/elo.py`, `pi.py`, `edgelab/models/ordered_logit.py` | as-of-date, leakage-tested |
| Dixon–Coles with time decay | `edgelab/models/dixon_coles.py` | analytic gradient (numerically checked), warm starts, 4,252 walk-forward fits, 100% converged |
| ML: multinomial LR, LightGBM | `research/phase3/c2_ml.py` | as-of-kickoff features only, no odds inputs |
| Market + model blend (information test) | `edgelab/models/blend.py` | log pooling, cluster-robust z for the model weight |
| Maths | `docs/MODELS_MATH.md` | likelihoods, gradients, how probabilities are derived |
| Literature | `docs/LITERATURE_REVIEW.md` | 24 sources with verification levels |

Protocol: every hyperparameter was tuned on **2008/09–2011/12 only**, before the evaluation seasons.
Grids were widened where an optimum sat on a boundary. Predictions for 2012/13–2023/24 are strict season
(ratings/ML) or twice-weekly (DC) walk-forward. Nothing was re-tuned after looking at evaluation-season
scores.

## 3. Market baseline (C1)

Power-devigged closing odds (Pinnacle, falling back to Betfair Exchange then market average) are the baseline.
- Proportional normalisation is under-confident (calibration slope 1.05–1.13) and worse than every
  favourite-longshot-aware method.
- Power is best or tied in 10/12 sets, but never significantly different from Shin (all p > 0.1).
- On identical matches, market-average closing is statistically as sharp as Pinnacle (ΔLL +0.0002, p = 0.27).
  This makes the post-January-2026 fallback (Pinnacle gone) acceptable.
- Holdout benchmark plan (documented in `config/holdout.yaml`, not used): 2024/25 Pinnacle closing; 2025/26 Pinnacle
  closing until it stops (E0 2026-01-08, SP1 2026-01-12, I1/D1 2026-01-14, F1 2026-01-04), then Betfair Exchange
  closing (net of 5% commission for returns), then market-average closing.

## 4. Models vs market (C3), out-of-sample, top 5

**1X2 (2012/13–2023/24, n = 21,733)** · market log loss 0.96279 · Δ = model − market (positive = worse)

| model | log loss | ΔLL [95% CI] | ΔRPS | cal. slope |
|---|---|---|---|---|
| Elo (ordered logit) | 0.98272 | +0.0199 [+0.0174, +0.0224] | +0.0061 | 0.95 |
| pi-ratings | 0.98415 | +0.0214 [+0.0187, +0.0238] | +0.0066 | 0.91 |
| Elo + pi | 0.98245 | +0.0197 [+0.0171, +0.0221] | +0.0060 | 0.93 |
| Dixon–Coles | 0.98257 | +0.0198 [+0.0172, +0.0221] | +0.0060 | 1.08 |
| Logistic regression | 0.97776 | +0.0150 [+0.0127, +0.0172] | +0.0045 | 0.97 |
| LightGBM | 0.97892 | +0.0161 [+0.0139, +0.0183] | +0.0048 | 0.95 |
| Ensemble (Elo+pi, DC, LGBM) | 0.97855 | +0.0158 [+0.0136, +0.0178] | +0.0049 | 1.01 |

All p < 1e-30. Every model is worse in **every league and every season** (`c3_summary.md`).

**O/U 2.5 (2019/20–2023/24, n = 8,955)** · market log loss 0.66757: DC +0.0106, LR +0.0125, LightGBM
+0.0103, ensemble +0.0076 (all p < 1e-9).

**Information test** (season walk-forward blend of market + model, scored out of sample):

| | blend − market | blend − recalibrated market |
|---|---|---|
| 1X2, best case (ensemble) | +0.00011 [−0.00023, +0.00045] | −0.00009 [−0.00030, +0.00013] |
| O/U, best case (LR) | +0.00020 [−0.00024, +0.00061] | −0.00001 [−0.00021, +0.00018] |

No blend is significantly better. In the expansion leagues (E1/N1/P1), several blends are significantly *worse*.
The full-period model weight is *negative* for 1X2 (b ≈ −0.08 to −0.12, z down to −2.4). Where the models
disagree with the market, the market is right, and slightly under-states its own disagreement.

Simple vs complex: ML is better than ratings and DC (by ~0.004–0.005 nats/match), but all of them are
~3–4× further from the market than ML is from Elo. Complexity doesn't close the gap. The gap is
information (team news, lineups, transfers), not functional form.

## 5. Diagnosis and iteration (C6; E3–E8 in the experiment log)

| # | Hypothesis | Result |
|---|---|---|
| E3a | Gap largest early-season / promoted teams (stale info) | **Supported** (early ΔLL 0.017–0.026 vs mid 0.012–0.017) |
| E3b | DC under-predicts draws | **Rejected** (pred 0.251 vs obs 0.251); DC weakest on heavy favourites (ridge shrinkage) |
| E3c | Model–market disagreements carry information | **Reversed**: they carry the market's information |
| E3d | Models predict pre-closing → closing line movement | Weakly, for LR/LightGBM only (t = 6.3/4.4, slope 0.026); not for O/U |
| E5 | Selection skill net of odds composition | LightGBM +0.56pp excess CLV (t = 6.2), real but ≪ the ~3% margin |
| E6 | Back outcomes the market rates >10pp above the model | +2–4.6% ROI raw; **Holm-adjusted p ≥ 0.38 across 16 variants** |
| E7 | Odds 1.10–1.30 (your interest) | Pinnacle closing −1.8% [−4.0, +0.3]; market-avg closing **−6.3% [−10.1, −2.6]**; no edge |
| E8 | Models add information vs the *pre-closing* price | **No** (top 5 CIs include 0); the close beats pre-closing by 0.0027 nats |

## 6. Historical CLV (C4) and power (C5)

**CLV.** Betting model "value" (q·o_pre − 1 > 0/2/5/10%) at Pinnacle or average pre-closing odds: **all 56
variants have negative fair CLV**, from −3.2% to −8.7% (CIs entirely below 0). Most are *worse* than backing every
outcome blindly (−3.2%). Raising the threshold makes CLV *worse*: the bigger the disagreement, the more the
market knows. Within-odds-bin "excess CLV" exists only for LightGBM (+0.56pp), about 1/6 of the margin.

**Power** (α = 0.05 two-sided, 80% power; `results/c5_power.md`):

| what | requirement |
|---|---|
| Flat-stake +2% ROI at odds 1.20 | 3,603 bets (≈ 25 seasons of top-5 1.10–1.30 favourites) |
| Flat-stake +2% ROI on model value bets (avg odds 4.4–5.2) | 63,000–78,000 bets |
| Mean fair CLV of +1% on those bets | ≈ 700–850 bets (CLV is ~100× more efficient evidence) |
| Log-loss improvement of 0.002 nats vs market (1X2) | ≈ 54,000–75,000 matches |

**Correction to Phase 1:** the roadmap said ~1,800 bets for +2% at 1.20. That figure corresponds to 50% power.
The 80%-power figure is ~3,600. `docs/ROADMAP.md` is fixed.

What's detectable with our data: large gaps (like the models' 0.015–0.021 nats deficit) and CLV
of ±1% within a season. What isn't: ROI edges of 1–5% from a few hundred bets, or log-loss
gains under ~0.002 nats in the holdout (2 seasons ≈ 3,500 top-5 matches).

## 7. Threats to validity

- **Information set.** Only results, shots and odds are used. No lineups, injuries, xG history or transfers. The
  market has all of these, so this is a test of *these* models, not of football prediction in general.
- **Odds timing.** "Pre-closing" odds are Friday/Tuesday afternoon snapshots with no exact timestamp, and models may use
  a Friday-evening result the odds didn't know (rare, and favours the models).
- **Closing-odds executability.** Backtests at closing odds assume execution at the close, and soft books may
  limit winning accounts (Kaunitz et al. 2017).
- **Multiple testing.** 90 strategy variants and ~160 model configurations (incl. tuning and blends) so far. Any isolated "significant" result
  must be read against this (E6 shows how a raw p = 0.02–0.04 evaporates under Holm).
- **Pinnacle disappearance.** Live benchmarking from 2026 must use Betfair Exchange or market average. C1 shows
  the average is as sharp on development data, but that's not yet checked on 2025/26.

## 8. Recommendation: what to pre-register for the holdout

Nothing earned a *profitability* claim. I recommend spending the holdout on **at most two** pre-registered,
fully specified tests, with decision rules fixed before any holdout data is loaded:

1. **H-INFO (confirmatory null):** ensemble (Elo+pi, DC, LightGBM; development-frozen) vs the holdout
   benchmark (Pinnacle → Betfair Exchange → average closing, power devig). Prediction: ΔLL > 0 (model worse) and blend
   vs recalibrated market CI includes 0. This validates the whole pipeline on unseen seasons. If it *does*
   show added information, that would be the surprise worth following.
2. **H-DISAGREE (exploratory, low power):** E6 rule "back outcome k when power-devigged Pinnacle *pre-closing*
   prob − Elo+pi prob > 0.10", flat stake, priced at pre-closing (Pinnacle where present, else market average),
   with **primary metric fair CLV** (pre-closing vs closing) and secondary ROI. State in advance that power is ~19%
   for a +4% edge, so a null result is uninformative and a positive one is weak evidence.

**Don't** pre-register model value-betting rules (C4). They were uniformly negative-CLV on development data.

## 9. What Phase 4 should do

1. **Strategy framework and backtester** (planned): flat $5 / 1% / 2% stakes, risk of ruin, rejected-selection
   logging, break-even tables by odds range. Run **White's Reality Check / Hansen's SPA** over *all* 90+ variants,
   using weekly P/L series, so the data-snooping penalty is explicit.
2. **The literature's one documented positive approach** (Kaunitz et al. 2017): bookmaker price discrepancy vs
   the consensus (our data has `Max` vs `Avg` odds from 2019/20, plus individual books). This needs no model.
   Test it on development data only, honestly noting that winners get their accounts limited.
3. **Prioritise CLV collection over P/L in paper trading** (Phase 5). It's ~100× more efficient evidence.
   Seriously consider a timestamped odds source (e.g. The Odds API free tier) so CLV is measured from the
   actual bet time rather than Friday/Tuesday snapshots.
4. **Don't build more complex models.** The gap to the market is information, not functional form. The only
   model-side signal (LightGBM's +0.56pp excess CLV from form/shot features) is ~1/6 of the margin.
5. Re-check the market-average vs Betfair Exchange vs Pinnacle sharpness on 2024/25 data when the holdout is
   opened (pre-registered as part of H-INFO).

**Bottom line for your $30:** on 12 seasons of development data there is no evidence that these models give
an edge over the betting market, and strong evidence that they don't. The paper-trading system is still worth
building as a measurement tool, but it should be expected to confirm "no edge" unless Phase 4's
model-free price-discrepancy idea survives testing.
