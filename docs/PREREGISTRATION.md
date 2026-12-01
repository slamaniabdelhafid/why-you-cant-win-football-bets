# Pre-registration: holdout evaluation (2024/25 + 2025/26)

**Status:** written and committed **before any holdout data was loaded for evaluation**. Holdout evaluations
so far: **0**. `research/holdout_access.log` does not exist, because every unlocked access appends to it.
The holdout stays locked (`config/holdout.yaml: holdout_unlock.enabled: false`) until the user writes
"open the holdout".

**Frozen code version:** git commit **`1b8c122`** (originally `5c56de1`; the only change is `test3_active = True`, see the amendment below). The frozen files and their SHA-256 hashes are listed in §6.
`research/phase4/holdout_run.py` refuses to run if any of them differs.

**Run once:** `research/phase4/holdout_run.py` writes `results/holdout/RUN_COMPLETE` and refuses a second
run. All results are reported in full, whatever they are. Nothing below may be changed after unlocking,
because editing this file changes its hash and re-locks the holdout.

**Amendment 1 (user decision, 2026-11-30, committed before unlocking):** test 3 (soft-book consensus deviation) is
**included**, exactly as specified in §4. Its primary metric is fair CLV (one-sided); ROI is secondary and descriptive only
(reported with its CI, not part of pass/fail). Holm now runs across **3 tests**. All holdout bankroll results are reported for
**$5 fixed and 1% flat stakes side by side**, each with risk of ruin; $5 on $30 is flagged as **not a viable stake size**.
No other specification changed.

---

## 0. Common definitions (all tests)

| Item | Specification |
|---|---|
| Holdout seasons | 2024/25 (`2425`) and 2025/26 (`2526`): every completed match in the database with a full-time result |
| Leagues | Tests 1–2: top 5 (E0, SP1, I1, D1, F1). Test 3 (active by Amendment 1, see §4): all 8 (also E1, N1, P1) |
| Model history | Walk-forward. Each holdout season S is predicted from matches before S only (ratings, form and Dixon–Coles fits are as of each match). 2024/25 results are training history for 2025/26. |
| Closing benchmark (fair probabilities) | Per match, the first available of: **Pinnacle closing → Betfair Exchange closing → market-average closing**, power-method devig. Pinnacle quotes stop during 2025/26 (last dates: E0 2026-01-08, SP1 2026-01-12, I1/D1 2026-01-14, F1 2026-01-04), so later matches fall back automatically. Betfair Exchange odds are devigged as quoted. Commission (5%) applies to exchange *returns*, not probabilities. Books outside the quality thresholds (`config/leagues.yaml`) count as missing. |
| Matchweek cluster | ISO year-week of the match date. This is the unit for all standard errors and bootstraps. |
| Exclusions | Matches without a result, without the required prices, or without any closing benchmark are excluded before testing and counted in the report. |
| Family error rate | **One-sided α = 0.05, Holm** across the active primary tests (3 tests: the smallest p must be < 0.0167, the next < 0.025, the last < 0.05; step-down, stopping at the first non-rejection). Raw and Holm-adjusted p-values are both reported. |
| Seeds | 20261130 everywhere (bootstrap CIs, Monte Carlo). |

### Why the correction counts holdout tests, not all 162 development variants
On development data, 162 strategy variants were tried (`docs/ROADMAP.md`). Searching through them can only
bias *which* hypotheses are chosen, and the holdout tests below are fixed before the holdout is seen. So the
holdout family error rate is controlled by correcting across the holdout tests themselves.

The search itself was audited on development data with White's Reality Check and Hansen's SPA over all 160
rebuilt variants (`research/phase4/results/s3_global_spa.md`):
- **ROI:** SPA p = 0.28; no variant has Holm-significant positive ROI.
- **CLV:** SPA p < 0.001, coming only from the consensus-deviation family.

For context, a whole-tally Bonferroni level would be 0.05/162 = 3.1×10⁻⁴. It is reported alongside each
holdout p-value but is **not** the decision rule.

---

## 1. Test 1: model information (H-INFO), confirmatory null

| Item | Specification |
|---|---|
| Hypothesis | H1: the frozen ensemble carries information about 1X2 outcomes that the closing market lacks. H0: it doesn't (encompassing weight b ≤ 0). |
| Model | `ens` = mean of Elo+pi ordered logit, Dixon–Coles and LightGBM 1X2 probabilities, built by `frozen_pipeline.predict()`. Hyperparameters were frozen from development tuning (Elo K=10, HFA=20, λ=0.75, regression 0; pi λ=0.035, γ=0.9, regression 0.1; DC ξ=0.0019/day, κ=3, refit twice weekly; LightGBM 8 leaves, 152 trees; ordered logit trained 2008/09..S−1, LightGBM 2007/08..S−1). |
| Data | Top-5 1X2, 2024/25–2025/26, closing benchmark as in §0. Expected n ≈ 3,600 matches. |
| Primary statistic | Encompassing weight **b** in the log-pool blend p ∝ exp(c_k + a·log m_k + b·log q_k), fitted by maximum likelihood **on the holdout matches**, with a matchweek-cluster sandwich SE. z = b/SE, **one-sided p = 1 − Φ(z)**. |
| Decision | **SUCCESS** if Holm-adjusted p < 0.05 (the model adds information). **FAILURE** (null confirmed) if not significant **and** the upper end of the two-sided 95% CI for b is < 0.25. **INCONCLUSIVE** otherwise. |
| Power | Development fit: b = −0.119 (SE 0.049, n = 21,733). Expected holdout SE ≈ 0.12. Power (one-sided α = 0.025) is **55% for b = 0.25** and **91% for b = 0.40**. If b truly equals its development value, P(FAILURE) ≈ 86%. |
| Prediction | FAILURE. Development data showed the ensemble ~0.016 nats/match worse than the market and b < 0. |
| Secondaries (descriptive, no α) | Raw ΔLL (ensemble − market) with cluster-bootstrap CI, overall and by benchmark source (Pinnacle / Betfair / average segments). Frozen development blend vs frozen recalibrated market (coefficients in `results/frozen_blend.json`). O/U 2.5 ensemble vs market ΔLL. Sharpness of Pinnacle vs Betfair Exchange vs market-average closing on common matches. |

## 2. Test 2: market-disagreement rule (H-DISAGREE), evaluated by CLV

| Item | Specification |
|---|---|
| Hypothesis | H1: backing outcomes the pre-closing market rates well above the Elo+pi model gets better than closing value (mean fair CLV > 0). H0: mean fair CLV ≤ 0. |
| Strategy | `strategies.disagreement_bets(δ = 0.10)`. Back outcome k of a top-5 1X2 match when m_k − q_k > 0.10. m is the power-devigged **pre-closing** probability: Pinnacle pre-closing if all three Pinnacle prices exist, otherwise market-average pre-closing. q is the frozen `elo_pi` ordered-logit probability. Several outcomes of one match can qualify, as in development experiment E6. |
| Price taken | The pre-closing price of the same source used for m (`price_label` pinnacle_pre or avg_pre). |
| Stake | Flat, 1 unit per bet, for the test. Bankroll paths are reported for $5 fixed (≈17% of $30, **very high risk; a research parameter only, not a recommendation**), $0.30 (1%) and $0.60 (2%) of the starting bankroll. Stakes never escalate. |
| Primary metric | Mean **fair CLV** = price × p_close − 1 (p_close from §0). Matchweek-cluster t-test, one-sided, with G−1 degrees of freedom. |
| Decision | **SUCCESS** if Holm-adjusted p < 0.05. **FAILURE** if not significant **and** the upper end of the 95% cluster-bootstrap CI of CLV is < +1.0%. **INCONCLUSIVE** otherwise. |
| Power | Expected ≈ 418 bets (209/season on development). One-sided α = 0.025: **CLV +1%: 61%; +2%: 99%**. The minimum detectable CLV at 80% power is 1.25%. For the secondary ROI, power to detect +4% is only **12%** (minimum detectable ROI at 80% power ≈ 14%). The Phase 3 figure of "~19%" was for two-sided α = 0.05 without a design effect. |
| Prediction | FAILURE. On development data this rule had ROI +4.5% [+0.3, +8.4] but **CLV −1.6% [−2.0, −1.3], negative in all 12 seasons**. That means its ROI was most likely luck. |
| Secondaries (descriptive) | Flat ROI with CI, win rate vs break-even, beat-close rate, ROI and CLV by season and by price source, bankroll paths, Monte Carlo risk of ruin and drawdowns for the three stake rules. |

## 3. Reporting rules (all tests)
- Every number comes from `holdout_run.py` output (`research/phase4/results/holdout/results.json` and CSVs), committed as produced.
- Report all tests, all verdicts and all secondaries, including any test that fails or errors.
- Bankroll results (tests 2 and 3) are shown for **$5 fixed and $0.30 (1%) flat side by side**, each with Monte Carlo risk of
  ruin and the historical path; 2% is reported too. **$5 on $30 (≈17% per bet) is not a viable stake size**; it is a research parameter only.
- A SUCCESS on test 2 is evidence of value against the closing line, **not** proof of bettable profit. See the practical limits in §5.
- After the run the holdout is used up: `holdout_unlock.enabled` goes back to `false` and the holdout is never re-tested with modified strategies.

## 4. Test 3: consensus deviation, **INCLUDED by Amendment 1** (originally excluded by the pre-specified rule)

Development research (`research/phase4/results/s2_consensus_summary.md`) tested 72 Kaunitz-style variants. The rule
fixed before running was: include only if the SPA p for **ROI** < 0.05 and a gettable-price variant has
Holm-significant positive ROI **and** CLV.

- **ROI failed:** SPA p = 0.38 (60 variants) and 0.78 (48 gettable-price variants). No variant has significant ROI.
- **CLV is strong and robust:** SPA p < 0.001, 27 variants Holm-significant. It survives alternative devigs, a different
  closing benchmark and removing stale-looking Max prices, it's positive in every season, and a random-outcome placebo is negative.

**Following the rule, test 3 was excluded; the user then chose to include it (Amendment 1).** Your Phase 4 brief said to drop it "if no variant survives the
multiple-testing correction". On CLV, variants *do* survive, so this is your call to make before unlocking. If you
want it, it would be added exactly as follows, as an amendment committed before unlocking. `holdout_run.py` already
implements it; set `PREREG["test3_active"] = True`, then recompute the §6 hashes. Holm would then run across 3 tests.

| Item | Specification (ACTIVE: Amendment 1) |
|---|---|
| Strategy | `strategies.soft_consensus_bets(τ = 0)` (development variant `1X2|P0|soft_best|pre`). Consensus p = power-devigged market-average pre-closing. Price = best pre-closing quote among the **named sportsbooks** in the row (1xBet, Bet365, Bet&Win, Betfair Sportsbook, Betfred, BetMGM, BetVictor, Coral, Interwetten, Ladbrokes, Paddy Power, Sky Bet, William Hill). Pinnacle, exchanges and aggregates are excluded. Back the single max-edge outcome if p·price − 1 > 0. All 8 leagues. |
| Primary / decision | As for test 2: fair CLV, one-sided cluster t, Holm across 3 tests. **SUCCESS** if Holm-adjusted p < 0.05; **FAILURE** if not significant and the 95% CI upper bound < +1%; **INCONCLUSIVE** otherwise. ROI: secondary, descriptive only (with CI), not part of the verdict. |
| Development result | 1,922 bets (2019/20–2023/24); CLV **+1.5% [+1.0, +2.1]**; ROI +0.2% [−6.9, +7.4]. |
| Power | Expected ≈ 768 bets. One-sided α = 0.025: **93% at the development CLV**, 62% for +1%. ROI is essentially undetectable (10% power for +4%). |
| Caveats | The development book set differs from the holdout's: Interwetten supplied 34% of development prices and is absent in 2025/26. This variant was *selected* among 60, so its development CLV is optimistic, which is exactly what the holdout would check. |

## 5. Practical limits stated in advance
- **Account restrictions.** Kaunitz et al. (2017) report that their bookmaker accounts were restricted soon after they started
  winning. Positive CLV against soft books is exactly the profile bookmakers limit, so a historical edge may not be bettable.
- **Timing.** football-data.co.uk pre-closing prices are Friday/Tuesday snapshots with no timestamp. We don't know
  how long any quote was available, or at what stake.
- **Max prices.** Aggregated maximum odds include stale or erroneous quotes. 12–76% of development Max-price bets were more
  than 5% above every named major bookmaker, and those carried most of the apparent profit. No pre-registered test uses Max prices.
- **Stakes.** $5 on $30 is ≈17% of the bankroll per bet. On development data it went bust in 54–86% of simulated seasons, even for
  strategies with zero or positive CLV (`results/s3_backtest_summary.md`).

## 6. Frozen files (SHA-256, LF-normalised; checked by `holdout_run.py` before it touches data)

| File | SHA-256 |
|---|---|
| `edgelab/backtest/engine.py` | `b3d1d9b72c089662bfe572148d2157e1e7dfdda6dccdfdeaf9b2bb24eec794fe` |
| `edgelab/backtest/stats.py` | `3be1c1e99bd5d8cc762c34a3f2dc2798f3e76c0cbbea0eef25520288d065b4a8` |
| `edgelab/data/access.py` | `9c0a5a4cfce5b113e51ef0b13a673131f76c0a520a3996322df53eb44caf76a1` |
| `edgelab/data/market.py` | `f922dc4905f15ae481e14e13868405829b70ac6cf6c3feffa44126d4295cb81e` |
| `edgelab/odds/margin.py` | `dc44493eb83ebb9341f83b884140708c9a476a09e466886ccb43b81be447f9e7` |
| `edgelab/models/blend.py` | `f5ac9481bbd6144e2f4614d77b59f42b6a88868702489c8cd69924541ae6bc80` |
| `edgelab/models/dixon_coles.py` | `299ab675b742e5f8571c47e170bf59c1711e4d8fa8d2c88cd7e17d52a024908c` |
| `edgelab/models/ordered_logit.py` | `1c7a19f6ce7038d09b2f57d758335e0f2310af676c12312bc805e11bf681f5ee` |
| `edgelab/features/elo.py` | `2facfc19cbcd27aa894570af29e6407410e3b660b58b1c676ea8e36913943e41` |
| `edgelab/features/pi.py` | `ba60f6ccaff64d0c9879449ffac6adb904c5fd866964420a2cb4dc945854ecf9` |
| `edgelab/features/form.py` | `7aae04275614f89a2ba441ab4b5c976ff9548f8f04a4b8b7ca8525c1b5da798c` |
| `edgelab/evaluation/compare.py` | `1742258f9e263bcabefabb34e0a2cf52ac55dbfce7dcd37a91419452ad61d20c` |
| `edgelab/evaluation/metrics.py` | `343d1f5613d1566a825dc2a21914a14d6bc5b90b598bb0192bee8095841d609d` |
| `edgelab/settings.py` | `ca0f283dce575a432605055c98b9e14bdc6368a60fc1ba3999b28041f9b19177` |
| `edgelab/database/db.py` | `54e46751843573c67607f24da5585329c7211c6bd1a2808645fb498de6d6c6ee` |
| `research/phase3/common.py` | `83afa519ceef824f1cab65f2d72d58d2f4fa60886fc2e0f6e076bba0ba2a74c1` |
| `research/phase4/p4common.py` | `d057a16bcfd0aa2a6d174b3e7c96a802a277b0e6405c7c62ba5e0e21677a8bd4` |
| `research/phase4/strategies.py` | `87be1a4da28f1c3d0ddd27f901a1313ed41aa33ddd02830860c4bcde3ca7e44f` |
| `research/phase4/frozen_pipeline.py` | `bbd0ffeee8c78637899ad5387a9849e3e0a2ed7b40633cca547d6ac0d128f024` |
| `research/phase4/holdout_run.py` | `36d130b337837b55d46a17fda6d803880b6d00b42e9367a6e052c00ceb9829ad` |
| `research/phase4/results/frozen_blend.json` | `6c1190ab6ee8ad49142103d28286b83f3baa4970988f4628269f6db11c47f17c` |
| `config/settings.yaml` | `5e17aface74aa0333df903420d3abe80290ec47eee3d93a2b060bd14f1ad26c9` |
| `config/leagues.yaml` | `d1575d7e4d96f0cb2b83593efb8e8d92a7720c481aef75844d12e7a2ac769b68` |

`config/holdout.yaml` isn't listed because unlocking has to edit it. The **only** permitted change is
`holdout_unlock.enabled: true` and `holdout_unlock.prereg_sha256: <sha256 of this file as committed>`. The holdout seasons
and every other key must stay as they are.

## 7. Unlock procedure (after the user writes "open the holdout")
1. Confirm whether test 3 is wanted. If it is, commit the amendment (§4) and the updated §6 hashes **first**. (Done: test 3 wanted; Amendment 1.)
2. Set the two unlock keys in `config/holdout.yaml` and commit with the message "Unlock holdout for pre-registered run".
3. Run `research/phase4/holdout_run.py` once. It checks the §6 hashes, refuses to run twice, and logs access to `research/holdout_access.log`.
4. Commit all outputs unchanged, set `enabled: false` again, and report every result in full.

The dry run (`holdout_run.py --dry-run`) on development seasons 2022/23–2023/24 completed end to end
(`research/phase4/results/dryrun/`). It is a pipeline check, not evidence.
