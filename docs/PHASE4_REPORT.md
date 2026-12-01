# Phase 4 report (Steps 1–3): pre-registration, consensus deviation, backtester

Development data only. **The holdout is still locked and has never been evaluated.** Every number comes from
a committed script in `research/phase4/`. Outputs are in `research/phase4/results/`.

| Commit | What |
|---|---|
| `da935b8` | Steps 2–3: consensus-deviation research, backtester, holdout gate, frozen pipeline, tests |
| `5c56de1` | **Frozen code version** (holdout runner verifies file hashes) |
| `550ac31` | **`docs/PREREGISTRATION.md`**, committed before any holdout access |

Order of work: Step 2 was run before Step 1, because the brief makes test 3 conditional on Step 2.
The pre-registration was committed last, once all of its contents were frozen.

## 1. Consensus deviation (Kaunitz et al. 2017 style), 2019/20–2023/24, all 8 leagues
Rule, checked against the authors' code (`beatTheBookie.m`): edge = (1/avg − marg)·price − 1. Back the single max-edge
outcome if the edge is positive. We tested 72 variants: Kaunitz and power-devig consensus × thresholds × 5 price
sources × 1X2/O-U, all at **pre-closing** prices, plus 12 reference variants at closing odds.

**Profit (ROI): nothing survives.**
- Hansen SPA p = **0.38** over the 60 implementable variants, and 0.78 over the 48 with gettable prices.
- No variant has significant ROI after Holm correction.
- The best realistic variant made +1.6% [−0.7, +4.0] over 10,613 bets.

**Closing-line value: real and robust.**
- SPA p < 0.001, and 27 variants are Holm-significant.
- Best implementable example: prices from named sportsbooks (no Pinnacle) at **CLV +1.5% [+1.0, +2.1]** (1,922 bets).
- It survives Shin and proportional devig, a market-average closing benchmark, and removing stale-looking Max books.
- It's positive in every season. A random-outcome placebo at the same prices gives −0.7% to −3.7%.

**Are the max odds real? Partly not.** 12–76% of Max-price bets were more than 5% above every named major
bookmaker, and those outliers carried most of the apparent profit. Without them, Max-price ROI is about 0 or negative.
Capping Max at 5% above the best named book removes about half the CLV.

**Decision:** I fixed the rule before running: include only if ROI is significant after correction. It wasn't, so
consensus deviation is **not** in the pre-registration. Your brief's own criterion ("no variant survives
the correction") is met on CLV but not on ROI, so **you decide** whether to add it as an optional test 3.
It's fully specified in PREREGISTRATION §4 and would have **93% power** on the holdout at the development CLV.

**Practical limits:**
- The original authors' accounts were restricted soon after they started winning.
- Soft-book value is exactly what bookmakers limit.
- football-data.co.uk snapshots have no timestamps, so we don't know how long any quote could have been taken.

## 2. Backtester (`edgelab/backtest/`)
- **Bet records:** each bet stores its price, bookmaker, pre-closing or closing label, and closing-benchmark source.
- **Stakes:** flat $5, $0.30 (1%) and $0.60 (2%). Stakes never escalate.
- **Risk:** Monte Carlo risk of ruin and drawdown, either resampling matchweeks or assuming "the closing line is right".
- **Uncertainty:** ROI and CLV confidence intervals use a matchweek block bootstrap.
- **Data snooping:** White's Reality Check, Hansen's SPA and Holm. In simulation they reject 2.5% and 6.5% of the time under the null, close to the nominal 5%.
- **Holdout guard:**
  - Unlocking needs a disabled-by-default flag **and** the exact SHA-256 of the committed pre-registration. Editing the pre-registration re-locks.
  - The backtester refuses holdout bets even with `allow_holdout=True` while locked.
  - Live seasons are always refused.
- **Tests:** 18 new, 60 in total, all passing.

**Global audit across all 160 rebuilt development variants (162 in the tally):**
- **ROI:** Reality Check p = 0.77 and SPA p = 0.28. **No variant has Holm-significant positive ROI**; 52 are significantly negative.
- **CLV:** significant only in the consensus-deviation family.

## 3. Strategies carried forward (development backtests)

| Strategy | Bets | ROI [95% CI] | Fair CLV [95% CI] | $5 on $30: ruin in a season* | 1% stakes: ruin |
|---|---|---|---|---|---|
| H-DISAGREE (test 2) | 2,508 | +4.5% [+0.3, +8.4] | **−1.6% [−2.0, −1.3]** | 54% / 78% | 0% |
| C-SOFT (optional test 3) | 1,922 | +0.2% [−6.9, +7.4] | **+1.5% [+1.0, +2.1]** | 86% / 85% | 0.1% |
| Reference: all favourites 1.10–1.30 | 1,740 | −0.8% [−3.1, +1.4] | −0.9% [−1.0, −0.7] | 42% / 43% | 0% |

\* Monte Carlo, one season of bets: block bootstrap / "market is right". Historical paths: $5 stakes went bust in
all three strategies (H-DISAGREE after 52 bets). 2% stakes on C-SOFT also went bust historically, because at
average odds of 3.9 losing streaks are long.

**Key new finding:** H-DISAGREE's development profit has negative CLV in all 12 seasons. Its bets were worse
than the closing price, so the +4.5% was luck. It is still pre-registered, as you asked, with the prediction
stated in advance: **FAILURE**.

## 4. Pre-registered holdout tests (summary; the full spec is in `docs/PREREGISTRATION.md`)

| Test | Primary | Decision | Power | Prediction |
|---|---|---|---|---|
| 1 H-INFO | Encompassing weight b of the frozen ensemble vs the closing market, one-sided | Holm α = 0.05; FAILURE if the CI for b is below 0.25 | 55% at b = 0.25, 91% at b = 0.40 | FAILURE |
| 2 H-DISAGREE | Fair CLV, one-sided cluster t | Holm α = 0.05; FAILURE if the CLV CI is below +1% | 61% at CLV +1%, 99% at +2% (ROI +4%: only 12%) | FAILURE |
| 3 C-SOFT (excluded; your choice) | Fair CLV | as test 2 | 93% at the development CLV | n/a |

**Closing benchmark in the holdout:**
- Pinnacle until its quotes stop (E0 2026-01-08, SP1 2026-01-12, I1/D1 2026-01-14, F1 2026-01-04).
- Then Betfair Exchange closing, then market-average closing (power devig; exchange commission applied to returns).

**Rehearsal:** the whole runner was rehearsed on development seasons 2022/23–2023/24. It completed end to end
and reproduced the development findings.

## 6. Step 4 outcome (added after the run)
User decisions: include test 3 (CLV primary, ROI descriptive), report $5 and 1% stakes side by side, open the holdout.
Run once on 2026-11-30: test 1 FAILURE, test 2 FAILURE, test 3 SUCCESS (CLV +1.19%, Holm p 6.7e-7).
Full results and plain-language interpretation: `docs/FINAL_RESEARCH_REPORT.md`.

## 5. What I needed from you (answered)
1. **Read `docs/PREREGISTRATION.md`.**
2. **Test 3: in or out?** Out by my pre-specified rule. In if you want the holdout to check the one signal that
   survived correction (CLV only, not ROI). If you choose "in", I'll commit the amendment before unlocking.
3. Reply **"open the holdout"**. I will then run exactly the pre-registered tests once and report everything.
