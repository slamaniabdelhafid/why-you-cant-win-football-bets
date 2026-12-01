# Response to the referee report (`REVIEW.md`)

This response addresses the review of draft `12806af`. Every revision was regenerated through
`paper/scripts/run_all.py`, and the number cross-check passes (`generated/check_report.md`). The second review pass
(numbers, claims, citations, overclaiming) found three further problems, listed at the end.

## Major issues

**M1. Test 3 does not test the development phenomenon; outlier quotes. Addressed, and strengthened.**
- **New exploratory analyses** (`analysis_data.py`, section `holdout_x`; the exploratory table (`tab:explore`); Section 5.7):
  - CLV by *claimed edge* (consensus × price − 1), and by bookmaker × claimed edge.
  - Only 9 selected bets had a claimed edge of 5% or more. Excluding them leaves CLV at +1.16% [+0.73, +1.56], so
    outlier quotes do not drive the result.
  - 1xBet's prices beat the close even at claimed edges below 1% (+1.1% versus −0.3% for the other books). That is a
    systematic pricing or capture-timing difference, not stray errors.
- **New fact found in the second pass.** 1xBet is quoted in the source for 97% of 2024/25 matches and 0% of 2025/26
  matches, and 2024/25 bets at other books had CLV −0.1%. The bookmaker concentration and the second-season fade are
  therefore one fact. The abstract, Section 5.5 (qualification 1), Sections 6.6, 7 and 8 and the conclusion now say so.
- **Distinguishing rule from finding.** Section 5.5 states that the pre-registered *rule* succeeded, while the
  development *finding* (value at the bookmakers then in the data) was not replicated.
- **A further reading of 1xBet's value.** Section 6.6 adds that the value could reflect a later capture time of that
  bookmaker's "pre-closing" quotes in the source. Without timestamps this cannot be excluded.

**M2. Forking path of the amendment. Addressed.**
- **Original two-test family.** Section 5.5 ("Robustness of the family") reports Holm with the originally pre-registered
  two-test family: test 1's adjusted p = 1.000, so the verdicts are unchanged.
- **Bonferroni over everything.** It also reports that test 3's p = 2.2×10⁻⁷ is below a Bonferroni threshold of
  3.0×10⁻⁴ that counts all 162 development variants plus the three holdout tests.
- **Disclosure.** The amendment's data-dependence remains disclosed in Sections 4.9 and 8.

**M3. CLV model dependence; devig sensitivity only in development. Addressed by disclosure and quantification.**
- **Next to the result.** Section 5.5 (qualification 3) now gives the development devig sensitivity of C-SOFT: power
  +1.51%, Shin +1.51%, proportional +2.13%. Proportional devigging *raises* CLV, so a shift of that size could not
  overturn the verdict.
- **Not re-opened.** We did not re-open the holdout database. The protocol's integrity (a single logged access) is a
  central contribution, and the user's brief allowed post-hoc holdout analyses but did not require new data access. This
  is stated in Section 5.7 and in limitation 5.

**M4. Test 2's FAILURE is about CLV, which may be biased for this set. Addressed.**
- **Results.** Section 5.5 (test 2) now states that the verdict means the prices do not beat the devigged closing line,
  and that it does not demonstrate the absence of a profitable edge.
- **Discussion.** Section 7.1 repeats this qualification.
- **Theory.** The development and holdout evidence is in Section 6.4 and `tab:theory`. We keep "luck plus selection" as the
  default reading and frame the alternative as a hypothesis for new data.

**M5. Realised versus planned sample sizes. Addressed.**
- **Reported.** Section 5.5 ("Sample sizes") reports the expected counts (≈418 and ≈768) against the realised counts
  (352 and 1,373).
- **Explained.** Test 3's excess comes from 2024/25, when 1xBet and Betfair Sportsbook are quoted.
- **Implication.** Power therefore differs from plan, and the result describes the holdout's bookmaker mix.

**M6. Uncorrected exploratory multiplicity. Addressed.**
- **Labelling.** Section 5.7 opens with an explicit statement that its comparisons are uncorrected, describe patterns
  and are not findings. The caption of the exploratory table (`tab:explore`) says the same.
- **Small groups.** Groups with fewer than 20 bets are removed from the exploratory table (`tab:explore`).
- **Language.** We changed "fade" to "season difference" where it was presented as a finding.

**M7. Missing exchange-versus-bookmaker literature. Addressed.**
- **Added.** Smith, Paton & Vaughan Williams (2006, *Economica*; DOI verified against Crossref) in Section 2.3.
- **Claim checked.** The claim is taken from the abstract: significantly lower biases on exchanges in matched UK
  horse-racing data.
- **Linked to our results.** Section 2.3 now links exchange microstructure to the benchmark dependence of CLV.

## Minor issues

- **m1. Fixed.** The abstract now reads "had closing-line value of −3.1%".
- **m2. Fixed.**
  - "Soft" and "sharp" bookmakers are defined in Section 2.3.
  - "Nats" are defined in Section 4.5.
  - "Devig" is introduced in Section 4.1.
  - "Matchweek" (ISO week) is defined in Section 4.5.
- **m3. Fixed.** The sharpness comparison is now described as "nearly identical log loss (a descriptive comparison; no
  test was pre-registered)".
- **m4. Fixed.** The text now says "mainly one of resolution rather than calibration".
- **m5. Fixed.** The text now says "stake units".
- **m6. Fixed.** A paragraph after Proposition 1 notes finite-sample and devig-approximation caveats, and explains why
  b is tested against an interval.
- **m7. Confirmed.** No number in the text is read from the fan chart. All ruin figures cite the committed Monte Carlo
  output, and the caption says the fan chart is a re-simulation.
- **m8. Fixed.** The reproducibility statement says the LaTeX sources are canonical and that HTML numbering can differ.
- **m9. Fixed.**
  - The print layout is tighter: 9.5 pt body text and 7 pt tables in the print stylesheet.
  - The preview went from 49 to 43 pages; that count includes the 160-row variant table and the full pre-registration.
  - The typeset LaTeX at 11 pt will differ; we estimate it at 35–42 pages, but this is unverified because no LaTeX
    engine is installed.
- **m10. Fixed.** Section 3.1 notes the Betbrain-based versus later market-average/maximum fields.
- **m11. Fixed.** The per-season profit arithmetic (8.1 stakes expected, SD about 33) now comes from macros computed
  from `theory.json`.
- **m12. Fixed.** The Covers.com bibliography entry is now labelled "Trade-press news article (not peer reviewed)".
- **m13. Fixed.** The exact command is given (`python run_all.py --with-data --refs`), with the expected cross-check
  output.

## Second review pass (numbers, claims, citations, overclaiming)

1. **A bug in the numbers.** Two exploratory subsets were empty because of a string-versus-integer season mismatch, so six
   macros rendered as "nan".
   - **Fixed:** seasons are now read as strings.
   - **Guarded:** `make_numbers.fmt` now raises an error on NaN, so this class of bug fails loudly.
2. **The bookmaker-presence fact** (see M1) was discovered while checking the data section's claim that "1xBet, BetMGM and
   Betfair Sportsbook appear only from 2024/25". The claim was wrong: BetMGM is quoted only in 2025/26, and 1xBet and
   Betfair Sportsbook only in 2024/25. It is corrected, with macros from `books_share_by_season.csv`.
3. **Overclaim.** The draft said "H-DISAGREE had the most attractive development ROI among model-based rules". Another
   E6 variant (ensemble, Pinnacle pre-closing) had a higher ROI, so the text now says H-DISAGREE belonged to the family
   with the most attractive ROIs. The Discussion was changed accordingly.
4. **Citations.**
   - All 76 bibliography entries pass `verify_refs.py`: 68 by Crossref DOI or arXiv, and 8 by recorded manual checks of
     JSTOR, RePEc, NeurIPS or publisher records.
   - Every entry is cited and every citation has an entry.
   - Two claims rest on sources we could not read in full: the Massachusetts regulator's figures, read only through a
     trade-press report, and Smith et al. (2006), read from its abstract. The text labels both.
5. **Numbers.**
   - `check_numbers.py` re-evaluates all 393 macros from their sources (0 mismatches).
   - It regenerates all 14 tables, which are byte-identical to the committed ones.
   - It finds 0 hard-coded numerals outside the documented design-constant allowlist.
   - The abstract is 248 words.

## Not addressed

- **Holdout devig sensitivity and a holdout placebo.** Not done; this would require re-opening the holdout database
  (see M3).
- **A typeset PDF.** No LaTeX distribution is installed. `paper/README.md` explains how to install MiKTeX and build
  `main.pdf`.
