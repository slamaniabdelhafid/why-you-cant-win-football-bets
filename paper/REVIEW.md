# Referee report

**Manuscript:** "Can Free Data Beat the Football Betting Market? A Pre-Registered Evaluation of Forecasting Models and
Price-Dispersion Strategies"
**Journal (simulated):** *International Journal of Forecasting*
**Recommendation:** Major revision

This report reviews draft commit `12806af`. The reviewer role was played by the same assistant that wrote the draft. It
was instructed to be adversarial and to assume nothing that the manuscript does not demonstrate.

## Summary of the submission

The paper evaluates public-data football models and betting strategies against the closing market.
- **Development:** twelve seasons, with a large search of strategy variants audited by Reality Check and SPA.
- **Holdout:** three pre-registered tests on a hash-frozen, single-use holdout.
- **Findings:** models add no information (test 1 fails) and a market–model disagreement rule has negative CLV (test 2
  fails). A soft-bookmaker consensus-deviation rule has positive CLV (test 3 succeeds) but no detectable profit.
- **Exploratory analysis:** test 3's CLV is concentrated in one bookmaker and is sensitive to the closing benchmark.

The pre-registration machinery is unusually careful and the negative results are useful. However, the central positive
claim (test 3) is weaker than the abstract and conclusions convey, and several inferential choices need defending.

## Major issues

**M1. Test 3 does not test the phenomenon found in development.**
- **The bookmaker mix changed.** The development estimate (CLV ≈ +1.5%) came from a bookmaker mix dominated by
  Interwetten, Bet365 and BetVictor. In the holdout, 60% of bets were priced by 1xBet, which did not exist in the
  development data, and CLV excluding 1xBet is +0.3% [−0.4, +1.0]. The pre-registered *rule* succeeded, but the
  development *finding* (value at the bookmakers studied) was not replicated.
- **Stale or erroneous quotes.** The paper shows that aggregated maximum odds contain stale or erroneous quotes, yet it
  does not check whether 1xBet's selected prices are of the same kind. How many 1xBet bets had a claimed edge far above
  the consensus, and how much of the CLV came from them?
- **Requested.** The abstract, introduction and conclusion must state the bookmaker dependence alongside the SUCCESS
  verdict. Also add an outlier analysis for the selected soft-book prices.

**M2. The amendment adding test 3 is a forking path.**
- **Data-dependent inclusion.** The rule fixed in advance excluded test 3. Including it after seeing development CLV is a
  data-dependent decision, and the specific variant (P0, best soft book) was selected among 72.
- **Mitigations to show.** The authors note that the amendment preceded the unlock and tightened Holm, which is good.
  They should also show:
  1. that the verdicts for tests 1–2 are unchanged under the original two-test family;
  2. that test 3 would survive even the most conservative correction (Bonferroni over all 162 development variants plus
     the holdout family).

**M3. CLV is a model-based quantity, and its sensitivity is only checked in development.**
- **Benchmark dependence.** The paper shows that test 3's CLV depends on the benchmark (Pinnacle +1.4%, Betfair Exchange
  about 0).
- **Devig sensitivity.** Devig sensitivity (Shin, proportional) is reported only on development data. The authors
  decline to re-open the holdout database. That is defensible for protocol integrity, but the limitation must be stated
  where the result is reported, not only in Section 8.
- **Quantify.** How large was the development devig sensitivity for C-SOFT? Is it plausible that it overturns the holdout
  verdict?

**M4. Test 2's FAILURE verdict is about CLV, yet the paper's own analysis suggests that CLV may be biased for this bet
set.**
- **The evidence.** Section 6.4 reports realised ROI above the closing-implied expectation (holdout z ≈ 1.9; development
  z ≈ 3.0) and wins above closing-implied wins.
- **The implication.** If condition (i) fails for this subset, then "test 2 FAILURE" does not establish that the rule
  has no profitable edge. It establishes only that the rule's prices do not beat the devigged closing line.
- **Requested.** The paper must say so explicitly in the results and the discussion, not only in the theory section. The
  title's question ("beat the market") should not be answered by a verdict that rests on a metric the paper itself
  questions.

**M5. Realised versus pre-registered sample sizes.**
- **Test 2.** The pre-registration expected about 418 bets; the holdout produced 352.
- **Test 3.** It expected about 768 bets; the holdout produced 1,373.
- **Requested.** Report and explain these differences: new bookmakers, the Pinnacle gap and the season length. A sample
  nearly twice the planned size changes the power, and readers deserve to know why.

**M6. Exploratory analyses are numerous and uncorrected.**
- **The problem.** Table 9 and Figure 7 contain dozens of subgroup intervals. Several narratives rest on them: the fade,
  the benchmark dependence and the concentration.
- **Requested.** Remind readers of the multiplicity explicitly. Avoid language implying that these breakdowns are
  findings. Remove groups too small to interpret (for example, 3 bets).

**M7. Missing literature on exchanges versus bookmakers.** The benchmark-dependence discussion relies on the
microstructure of exchanges versus bookmakers. The literature comparing their efficiency (for example, Smith, Paton and
Vaughan Williams on person-to-person betting) is relevant and absent.

## Minor issues

- m1. Abstract: "Backing outcomes the market favours over the model lost −3.1% against the closing line" is a double
  negative. Use "had closing-line value of −3.1%".
- m2. "Soft bookmaker", "devig", "nats" and "matchweek" need definitions on first use.
- m3. Section 5.4: "Pinnacle, Betfair Exchange and the market average are equally sharp". No test is reported. Say
  "have nearly identical log loss (no test)".
- m4. Section 5.2: "The deficit is therefore resolution, not calibration" is stronger than the reliability plot supports.
  Use "mainly".
- m5. Section 5.3: the units of the outlier-profit sentence ("units of total profit") are unclear. Say "stake units".
- m6. Proposition 1 assumes the log-pool family contains the truth. In finite samples, or with a misspecified devig, $b$
  can deviate from 0 even under (A1)–(A2). Note this.
- m7. The bankroll fan charts are a re-simulation with a different random stream from the committed Monte Carlo. The
  caption says so, which is good. Make sure no number in the text is read off the fan chart.
- m8. HTML equation numbers differ from the LaTeX numbering. Fine for a preview, but note that the LaTeX version is
  canonical.
- m9. The length of the HTML print preview (about 49 pages) exceeds the 25–40-page target. Tighten the print layout. The
  160-row variant table could be set in a smaller font.
- m10. The data section should state that the source's maximum and average fields come from different aggregators in
  different eras (BetBrain early; football-data's own aggregation later).
- m11. Discussion: the "under ten stakes per season" style of arithmetic must be traceable. The revised text uses macros;
  confirm.
- m12. The Covers.com citation is trade press. Label it as such in the reference list, not only in the text.
- m13. The reproducibility statement should give the exact command used to regenerate the paper and the expected
  cross-check output.

## Assessment of claims

| Claim | Supported? |
|---|---|
| Public-data models add no information to the closing market | Yes, strongly (development and holdout) |
| No strategy is profitable after correction | Yes, but with low power for small ROI edges; the paper says so |
| Soft-book consensus deviation beats the closing line | Yes for the pre-registered rule in this holdout; not shown to generalise beyond one bookmaker or benchmark |
| The edge is small and fragile | Supported, but exploratory |
| \$5 stakes on \$30 are not viable | Yes (realised, Monte Carlo and theory agree) |
