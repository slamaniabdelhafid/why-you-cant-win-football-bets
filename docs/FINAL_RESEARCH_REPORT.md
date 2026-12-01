# Football Edge Lab: final research report (Phases 1–4)

Date: 2026-11-30. Paper trading only. No real money was ever bet.

**The question:** using only free data, can we find a way of betting on football that beats the bookmakers on
matches we had never looked at, with statistical evidence?

**The short answer:**
1. **Our own prediction models: no.** None of them knows anything the betting market doesn't already know.
   This was confirmed on two fresh seasons.
2. **Following our model when it disagrees with the market: no.** It looked profitable in the past, but that
   was luck, and the fresh seasons confirmed it.
3. **Shopping for the best price among ordinary bookmakers when it beats the market consensus: passed its test,
   but almost certainly not a usable edge.**
   - The pre-registered test passed, and statistically the signal is clear.
   - Almost all of it came from **one bookmaker (1xBet), which appears in the data for only one season** (2024/25).
     The other bookmakers' prices showed no value.
   - So the signal seen on past data, which came from different bookmakers, **did not repeat**.
   - It may even be a quirk of how the data were recorded rather than a real opportunity.
   - It made no measurable profit.

The full write-up is the research paper in `paper/` (`paper/main.pdf`). Every number below comes from a committed script.
File references are given so anything can be checked.

---

## 1. How to read this report (two ideas)

**The closing line.** Just before kick-off, after all the money and news are in, the odds are at their most
accurate. Sharp bookmakers like Pinnacle and betting exchanges are the best guide to each team's true chance.
Academic studies and professional bettors treat this "closing line" as the best available estimate of the true
probability.

**CLV (closing-line value).** CLV compares the price you took with the closing line's fair price:
- **Positive CLV:** you got a better price than the market's final, best-informed view. Over many bets this is
  the most reliable sign of real skill.
- **Negative CLV:** you got a worse price.

CLV is much less noisy than profit. You need **thousands** of bets before profit proves anything, but a few
hundred bets often settle CLV.

**ROI** is profit divided by money staked. It is what you actually earn, but over a few hundred bets it is
dominated by luck.

**p-value.** A p-value is how surprising the result would be if there were really no edge. Small means
"unlikely to be luck". Because we tried many ideas, we tightened the bar to account for that. This correction is
called "Holm" below.

---

## 2. What we did

| Phase | What | Key outcome |
|---|---|---|
| 1 | Surveyed free data | football-data.co.uk: results and odds from many bookmakers for 8 leagues (England top 2, Spain, Italy, Germany, France, Netherlands, Portugal), 2005/06 onward. No timestamps on the odds. Pinnacle stopped appearing in January 2026. |
| 2 | Built the data foundation | A clean database, data checks, and a lock that kept the code away from the 2024/25 and 2025/26 seasons. Those two seasons were set aside as a final exam (the **holdout**). |
| 3 | Built models and compared them to the market (2012/13–2023/24) | Four rating and statistical models (Elo, pi-ratings, Dixon–Coles, LightGBM) and an average of them. **Every model was worse than the closing market** and added nothing when combined with it. |
| 4 | Strategy research, then the final exam | 162 betting-strategy variants on past data. 3 tests written down and committed **before** opening the holdout, then run **once**. |

**Why the holdout matters.** If you try 162 ideas on the same data, some will look good by chance. The only
honest check is to:
1. write down exactly what you'll test,
2. lock the plan with a cryptographic fingerprint,
3. run it once on data nobody has looked at.

That is what Phase 4 did:
- **Plan:** `docs/PREREGISTRATION.md`, first committed in `550ac31`, amended to add test 3 in `064f916` before unlocking.
- **Unlock:** commit `778f495`.
- **Outputs:** committed unchanged in `2b4d8b3`.
- **Re-lock:** commit `80b0cea`.
- **Access log:** `research/holdout_access.log` shows the single run.

---

## 3. The final exam: holdout results (2024/25 + 2025/26)

Three tests were held to a family error rate of 5% (one-sided, Holm across the 3). All three verdicts follow the
pre-registered rules exactly. Source: `research/phase4/results/holdout/results.json`.

| Test | Question | Result | Raw p | Holm p | Verdict | Predicted beforehand |
|---|---|---|---|---|---|---|
| 1 | Does our model know something the market doesn't? | Weight on our model b = **−0.23** (95% CI −0.49 to +0.02) | 0.96 | 1.00 | **FAILURE** (no information; CI upper bound +0.02 < 0.25) | FAILURE |
| 2 | Does betting where the market strongly disagrees with our model beat the closing line? | CLV **−3.1%** (95% CI −4.1% to −2.2%), 352 bets | ≈1.00 | 1.00 | **FAILURE** (CI upper bound −2.2% < +1%) | FAILURE |
| 3 | Does taking the best soft-bookmaker price, when it beats the consensus, beat the closing line? | CLV **+1.19%** (95% CI +0.75% to +1.58%), 1,373 bets | 2.2×10⁻⁷ | 6.7×10⁻⁷ | **SUCCESS** | (not predicted) |

### Test 1: our models (FAILURE)
- On 3,504 top-5 matches, the model's predictions were **worse than the closing market**: +0.018 nats per match
  worse, with a 95% CI of +0.012 to +0.023. That is the same size as on past data (+0.016).
- Combined with the market, the model got a **negative** weight. In other words, the market already knows
  everything our model knows, and more.
- The blend fitted on past data didn't help on the new seasons either: −0.0003 nats, CI −0.0009 to +0.0003.
- The same holds for over/under 2.5 goals: the model was 0.008 nats worse, CI +0.005 to +0.011.

### Test 2: following our model's disagreement (FAILURE)
- **Profit:** ROI **+7.2%** (95% CI −3.1% to +17.4%, p = 0.18, not significant).
- **Price quality:** CLV **−3.1%**, negative in both seasons and every league. On average we took a *worse* price
  than the close.
- Most likely, the profit was luck, as on past data. Anyone who looked only at the profit would have been fooled.
- **One loose end.** These bets won more often than the closing odds implied: 54.0% against 50.1% on the fresh seasons,
  and the same pattern on past data.
  - That could be luck, or a blind spot in the closing line for this kind of bet.
  - If it is a blind spot, "negative CLV" would not prove the rule has no edge.
  - We have written down and committed a test of this for 2026/27 onwards (`docs/PREREGISTRATION_2627_CALIBRATION.md`).
  - It needs about 1,700 bets, roughly 9 seasons, before it can give a reliable answer.

### Test 3: soft-bookmaker consensus deviation (SUCCESS on CLV)
- **The rule:**
  1. Work out the average price across all bookmakers, with the margin removed.
  2. Find the best price at an ordinary ("soft") high-street or online bookmaker.
  3. If that price is better than the average implies, back it.
  4. All 8 leagues.
- **Price quality:** CLV **+1.19%**, 95% CI **+0.75% to +1.58%**. This passed the pre-set bar by a wide margin.
- **Profit (secondary, descriptive only):** ROI **+2.0%**, 95% CI **−3.3% to +7.4%** (p = 0.49). Profit was not
  shown; 1,373 bets are far too few to detect a ~1–2% edge in profit.

**What is behind the result.** The following was worked out after the run, so it is descriptive and not a test.
- **It is one bookmaker in one season.**
  - 826 of the 1,373 bets were priced by 1xBet (CLV +1.8%), and they carry about 90% of the total CLV.
  - 1xBet appears in the data for 97% of 2024/25 matches and for **none** of 2025/26.
  - Without 1xBet, the remaining 547 bets had CLV **+0.3%** (95% CI −0.4% to +1.0%), indistinguishable from zero.
  - In 2024/25 alone, the bets priced by other bookmakers had CLV of about −0.1%.
- **That explains the "weaker second season".**

  | Season | Bets | CLV | 95% CI |
  |---|---|---|---|
  | 2024/25 (1xBet in the data) | 1,032 | +1.4% | +0.9% to +1.9% |
  | 2025/26 (no 1xBet) | 341 | +0.5% | −0.1% to +1.2% |

- **The past-data signal did not repeat.** On past data the signal came from other bookmakers (Interwetten, Bet365,
  BetVictor). Those bookmakers, or their successors in the data, showed no value on the fresh seasons. The rule
  "passed", but what it found is a different thing from what it found before.
- **It is not caused by wild outlier prices.** Only 9 bets had a price more than 5% above the consensus, and removing
  them changes nothing (+1.16%). Instead, 1xBet's prices beat the closing odds even when they were only slightly better
  than the consensus.
- **It may be a recording quirk.** The data have no timestamps.
  - If 1xBet's "early" prices were recorded later than the other bookmakers' (closer to kick-off), they would already
    contain news the others' prices didn't. They would then "beat" the closing line without any bettor ever having had
    that advantage.
  - We cannot rule this out.
- **The benchmark adds noise.** After Pinnacle disappeared (January 2026), CLV against Betfair Exchange closing odds was
  about 0.0%. This applies only to 2025/26, when 1xBet was already absent.
- Full breakdowns are in the paper's exploratory section and in `research/phase4/results/holdout_descriptive.md`.

**Plain meaning:** the pre-registered rule passed its test. But the evidence points to one bookmaker's prices in one
season, possibly a data artifact, and not to a general way of beating the market.

---

## 4. What this means for a $30 bankroll

These are simulated bankroll results on the holdout bets. Source: `results/holdout/test*_monte_carlo.csv` and
`*_paths.csv`. **$5 per bet on $30 is ≈17% of the bankroll per bet, and that is not a viable stake size.**

| Strategy | Stake | Chance of going bust (Monte Carlo†) | What actually happened (bets in order) |
|---|---|---|---|
| Test 2 (disagreement) | **$5 fixed** | **45% / 88%** | **Bust after 22 bets** |
| Test 2 (disagreement) | **$0.30 (1%)** | 0% / 0% | Ended at $37.57 (+$7.57), worst drawdown 14% |
| Test 3 (soft consensus) | **$5 fixed** | **82% / 88%** | **Bust after 18 bets** |
| Test 3 (soft consensus) | **$0.30 (1%)** | 0.1% / 1.0% | Ended at $38.30 (+$8.30), worst drawdown 36% |

† Two simulation methods over the same number of bets:
- **Resampling the actual weeks.** This assumes future weeks look like these ones, luck included.
- **Assuming the closing line is right.** This draws each result from the closing line's fair probability.

**What the table shows:**
- **With $5 stakes, both strategies went bust in reality**, including the one that has a real pricing edge. A
  normal losing streak wipes out a $30 bankroll at $5 a bet before any edge can show.
- **With 1% stakes nothing went bust.** The +$7.57 on test 2 was most likely luck (its CLV is −3.1%).
- **Test 3 at 1% made +$8.30 over two seasons.** That is about **$4 a season**, and the simulations still gave it a
  23–37% chance of finishing behind.

---

## 5. The full answer to the research question

1. **Can free data and standard models out-predict the betting market? No.**
   - This is clear on 12 seasons of past data and confirmed on two unseen seasons.
   - The closing market is better than every model we built and is not improved by any of them.
   - Strategies built on our models' "value" (test 2, and the 90 model-based variants in Phase 3) lose to the closing
     line.
   - Any profit they show is noise.
2. **Is there any edge at all? Not one we can stand behind.**
   - The pre-registered price-shopping rule (the idea of Kaunitz, Zhong and Kreiner, 2017) passed its test, beating
     the closing line by about 1.2%.
   - But that came from one bookmaker in one season, possibly because of how its prices were recorded.
   - The bookmakers that produced the signal on past data showed nothing on the fresh seasons. So the past-data finding
     did not replicate.
3. **Is it profitable? Not shown.**
   - Profit over 1,373 bets was +2.0% with a range of −3% to +7%.
   - Even taken at face value, a CLV of +1.2% means roughly +1.2% long-run return only *if* the closing line is right
     and *if* the prices could really have been taken. The data can prove neither (§6).
4. **Are the earlier "profitable-looking" results real? No.**
   - 162 variants were tried. After correcting for that, none had significant profit (global test p = 0.28).
   - One of the best-looking past profits (+4.5%, test 2) had negative CLV and failed again on unseen data. Its
     unexplained excess of wins is now a pre-registered question for 2026/27 onwards.

---

## 6. What it would take to actually use the test-3 signal

The first step is not betting. It is finding out whether the signal is real. That needs **timestamped prices from
1xBet and the other soft bookmakers**, collected live, to check whether 1xBet's prices really were better than the
closing line at times a bettor could have acted on them. Only if that holds does any of the following become relevant,
and each item is a real obstacle.

1. **Live odds from many bookmakers, with timestamps.**
   - Our data are snapshots taken at unknown times. We don't know how long each good price was available, or for
     what stake.
   - In practice you'd need a live odds feed covering 10+ soft bookmakers, checked continuously. Good feeds
     usually cost money.
   - Free feeds have tight request limits.
   - The prices would need to be acted on within minutes.
2. **Accounts at the bookmakers that supply the prices, where it is legal for you.**
   - 60% of the holdout bets, and about 90% of the signal, came from **one** bookmaker, 1xBet, which is not licensed in
     many countries.
   - Check your own jurisdiction's law before going any further.
   - Without that bookmaker there is no evidence of an edge.
3. **Bookmakers restrict winning customers.**
   - Kaunitz et al. were restricted within months.
   - Consistently beating the closing price at soft bookmakers is exactly what their risk teams look for.
   - Expect stake limits or closed accounts. Any edge lasts only as long as the accounts do.
4. **Minimum stakes.**
   - 1% of $30 is $0.30. That is below or close to many bookmakers' minimum bet.
   - Check each bookmaker; minimums commonly sit somewhere between about $0.10 and $1.
5. **A much larger bankroll for meaningful money.**
   - Taking the +1.2% at face value, at about 690 bets a season, expected profit is about 8 stakes a season
     (0.012 × 690).
   - Profit scales with stake, but the stake has to stay around 1% of the bankroll to survive losing streaks.
   - So $1,000 at $10 a bet would expect about **$80 a season**, with a wide spread that includes losing seasons.
   - That is before restrictions, missed prices and time spent.
   - $30 cannot support this strategy in any useful way.
6. **Ongoing proof.**
   - The signal was absent in 2025/26, when the bookmaker that carried it was no longer in the data.
   - Any live use should start with **paper trading with timestamped prices** and track CLV, not profit.
   - It should stop if CLV is not clearly positive after a few hundred bets.

**Bottom line:**
- The project answered its question. Our models have no edge.
- The one statistically significant result is one bookmaker's prices in one season. It did not replicate the
  past-data signal, it may be a data artifact, and even taken at face value it would be very hard to exploit and not
  profitable at this bankroll.
- Betting can lose money. This report is research, not advice to bet.

---

## 7. Limits of this research
- **Odds timestamps.** The odds have no timestamps. "Pre-closing" means a snapshot taken a day or more before kick-off.
- **Missing Pinnacle.** Pinnacle is missing after January 2026. Later matches use Betfair Exchange or average closing
  odds as the benchmark.
- **Bookmaker coverage.** The set of bookmakers in the data changes from season to season. Interwetten was a major
  source on past data and is absent from both fresh seasons. 1xBet is present only in 2024/25, and BetMGM only in
  2025/26.
- **Uncertain fixes.** The holdout fix for test 3 is solid on CLV but says little about profit (power about 10% for a
  4% ROI). Breakdowns by bookmaker, season and benchmark were done after the run. They describe, they don't test.
- **Coverage.** Only 8 leagues and two markets (1X2, over/under 2.5) were studied. Other markets were not tested.

## 8. Where everything is
- **Research paper:** `paper/main.pdf`, built from LaTeX sources in `paper/`; the HTML version is `paper/main.html`.
- **Pre-registration:** `docs/PREREGISTRATION.md`; the follow-up test for 2026/27 onwards is
  `docs/PREREGISTRATION_2627_CALIBRATION.md`
- **Phase reports:** `docs/PHASE3_REPORT.md` and `docs/PHASE4_REPORT.md`
- **Holdout outputs:** `research/phase4/results/holdout/` (results.json, Monte Carlo, paths).
  - The per-bet tables contain Football-Data.co.uk prices, and the source grants no redistribution rights, so they are
    kept privately and not published.
  - To regenerate them, run `research/phase4/rebuild_bet_tables.py` and check them against `BET_TABLES_SHA256.txt`.
- **Descriptive breakdowns:** `research/phase4/results/holdout_descriptive.md`
- **Experiment log and variants tally:** `research/EXPERIMENT_LOG.md` and `docs/ROADMAP.md`
