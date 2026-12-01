# Literature Review

Compiled 2026-11-30 using web search, mostly abstracts plus bibliographic records (RePEc/IDEAS,
publisher pages, arXiv, institutional repositories). **Verification levels:**

- **V (verified):** existence, venue and the stated key result confirmed from the abstract or publisher record in search results.
- **P (partly verified):** existence and venue confirmed; the key result is taken from secondary citations of the paper, not its abstract.
- **U (unverified):** from my background knowledge only; not confirmed this session.

I read no paywalled full text, so detailed formulas below come from standard textbook forms. They are
re-derived in `docs/MODELS_MATH.md` and checked numerically in code, not copied from the papers.

---

## 1. Goal models

### Maher (1982)
- **Ref:** M. J. Maher, "Modelling association football scores", *Statistica Neerlandica* 36(3):109–118. doi:10.1111/j.1467-9574.1982.tb00782.x. [IDEAS](https://ideas.repec.org/a/bla/stanee/v36y1982i3p109-118.html)
- **Method:** Independent Poisson goals with team attack and defence parameters, using a hierarchy of nested models.
- **Result:** Independent Poisson is "a reasonably accurate description" with small systematic deviations. A bivariate Poisson with score correlation ≈0.2 improves it.
- **For us:** The baseline structure of our Dixon–Coles model.
- **Verified:** V (abstract).

### Dixon & Coles (1997)
- **Ref:** M. J. Dixon, S. G. Coles, "Modelling association football scores and inefficiencies in the football betting market", *JRSS C (Applied Statistics)* 46(2):265–280. doi:10.1111/1467-9876.00065. [Lancaster eprint](https://eprints.lancs.ac.uk/id/eprint/19492)
- **Method:** Poisson with attack and defence strengths plus home advantage, a dependence correction τ(x,y;λ,μ,ρ) for the 0-0/1-0/0-1/1-1 scores, and exponentially time-down-weighted likelihood (weight φ(t)=exp(−ξt)).
- **Result:** Fit on English data 1992–95. A betting strategy against 1995–96 bookmaker odds gave positive returns. That's an old, high-margin, pre-internet market.
- **For us:** A core model. Its old betting result shouldn't be expected to transfer to modern closing lines.
- **Verified:** V (bibliographic) / P (betting result via secondary description).

### Karlis & Ntzoufras (2003)
- **Ref:** D. Karlis, I. Ntzoufras, "Analysis of sports data by using bivariate Poisson models", *JRSS D (The Statistician)* 52(3):381–393. [JSTOR 4128211](http://www.jstor.org/stable/4128211)
- **Method:** Bivariate Poisson (common shock λ₃ adds positive covariance), plus a diagonal-inflated variant for draws.
- **Result:** Per later citations, the plain bivariate Poisson tends to under-predict draws, which motivated the diagonal-inflated model.
- **For us:** Draw under-prediction is a known failure mode to check in Dixon–Coles. Diagonal inflation is a candidate fix if our draw calibration is off.
- **Verified:** P.

### Rue & Salvesen (2000)
- **Ref:** H. Rue, Ø. Salvesen, "Prediction and retrospective analysis of soccer matches in a league", *JRSS D* 49(3):399–418. [JSTOR 2681065](https://www.jstor.org/stable/2681065)
- **Method:** A Bayesian dynamic model where attack and defence ratings evolve over time (MCMC).
- **Result:** Secondary sources only.
- **For us:** Supports time-varying strength. Our cheap approximation is Dixon–Coles time decay. A full state-space model is Phase 7 at most.
- **Verified:** P.

### Koopman & Lit (2015)
- **Ref:** S. J. Koopman, R. Lit, "A dynamic bivariate Poisson model for analysing and forecasting match results in the English Premier League", *JRSS A* 178(1):167–186. [EconPapers](https://econpapers.repec.org/RePEc:bla:jorssa:v:178:y:2015:i:1:p:167-186); [working paper TI 12-099](https://tinbergen.nl/discussion-paper/3773/)
- **Method:** Bivariate Poisson with stochastically time-varying attack and defence (state space, importance sampling).
- **Result:** An out-of-sample betting strategy on EPL 2010/11–2011/12 was reported as significantly positive against bookmaker odds.
- **For us:** Only 2 seasons, 1 league, and not against Pinnacle closing. Weak evidence of a durable edge. Dynamic strengths are worth testing only if time decay underperforms.
- **Verified:** V (abstract).

### Boshnakov, Kharrat & McHale (2017)
- **Ref:** G. Boshnakov, T. Kharrat, I. G. McHale, "A bivariate Weibull count model for forecasting association football scores", *IJF* 33(2):458–466. doi:10.1016/j.ijforecast.2016.11.006. [EconPapers](https://econpapers.repec.org/RePEc:eee:intfor:v:33:y:2017:i:2:p:458-466)
- **Method:** Weibull-renewal count marginals (allowing over- and under-dispersion) joined by a copula.
- **Result:** Presented as improving on Poisson/Dixon–Coles forecasts (details from secondary sources).
- **For us:** An alternative if Poisson dispersion is clearly wrong in our data. We'll test dispersion (variance/mean of goals) first.
- **Verified:** P.

## 2. Rating systems

### Hvattum & Arntzen (2010)
- **Ref:** L. M. Hvattum, H. Arntzen, "Using ELO ratings for match result prediction in association football", *IJF* 26(3):460–470. doi:10.1016/j.ijforecast.2009.10.002. [IDEAS](https://ideas.repec.org/a/eee/intfor/v26yi3p460-470.html)
- **Method:** Elo (including a goal-difference-weighted variant), with the rating difference as a covariate in an **ordered logit**. Compared with six benchmarks using economic and statistical measures.
- **Result:** Elo is a useful summary of past results, but forecasts are **less accurate than market odds** (as summarised by Constantinou & Fenton). One secondary snippet mentioned EURO 2008. My recollection (U) is that the main data was English league football. I couldn't settle this.
- **For us:** This is our Elo design (goal-difference K multiplier, ordered-logit mapping). The expected outcome is that it loses to the market.
- **Verified:** V (method) / P (result).

### Constantinou & Fenton (2013): pi-ratings
- **Ref:** A. C. Constantinou, N. E. Fenton, "Determining the level of ability of football teams by dynamic ratings based on the relative discrepancies in scores between adversaries", *JQAS* 9(1). doi:10.1515/jqas-2012-0036. [De Gruyter](https://www.degruyterbrill.com/document/doi/10.1515/jqas-2012-0036/html); implementations: R `piratings`, Python `penaltyblog`.
- **Method:** Separate home and away ratings per team, updated from the gap between expected and observed goal difference, with diminishing-returns weighting of large margins and a cross-learning rate between home and away ratings.
- **Result:** Pi-ratings "outperform considerably" Elo in their tests (abstract), and were reported as profitable against some bookmakers (U).
- **For us:** Implement as a second rating model and compare with Elo on equal footing.
- **Verified:** V (abstract claim vs Elo).

## 3. Evaluation

### Constantinou & Fenton (2012): RPS
- **Ref:** "Solving the problem of inadequate scoring rules for assessing probabilistic football forecast models", *JQAS* 8(1). doi:10.1515/1559-0410.1418. [QMRO](https://qmro.qmul.ac.uk/xmlui/handle/123456789/10783)
- **Result:** Argues 1X2 is ordinal, so the ranked probability score (RPS) is the appropriate rule.
- **Verified:** V.

### Wheatcroft (2021): the counter-argument
- **Ref:** E. Wheatcroft, "Evaluating probabilistic forecasts of football matches: the case against the ranked probability score", *JQAS* 17(4):273–287. doi:10.1515/jqas-2019-0089. [LSE](https://eprints.lse.ac.uk/111494)
- **Result:** In simulations, the **ignorance (log) score** outperforms RPS and Brier at picking the better forecaster. Distance-sensitivity adds nothing.
- **For us:** We report all three, with **log loss as the primary decision metric** (it's strictly proper, local, and directly tied to betting growth rate). RPS is secondary for comparability with the literature.
- **Verified:** V.

### Walsh & Joshi (2024)
- **Ref:** C. Walsh, A. Joshi, "Machine learning for sports betting: should model selection be based on accuracy or calibration?", *Machine Learning with Applications* 16:100539. Preprint arXiv:2303.06021 (different title and numbers). A **corrigendum** was published 2025 (MLWA 19:100627; content not checked).
- **Result:** NBA. Selecting by calibration gave ROI +34.69% vs −35.17% for accuracy-based selection (journal abstract). The preprint reports very different magnitudes.
- **For us:** The qualitative message (select on calibration and proper scores, never on accuracy) matches our rules. The ROI magnitudes are implausibly large for an efficient market and differ between versions, so we **don't rely on the numbers**.
- **Verified:** V (abstract); numbers flagged as unstable.

### Diebold & Mariano (1995); Harvey, Leybourne & Newbold (1997)
- **Ref:** "Comparing predictive accuracy", *JBES* 13(3):253–263. [EconPapers](https://econpapers.repec.org/RePEc:bes:jnlbes:v:13:y:1995:i:3:p:253-63). HLN (1997), *IJF* 13: small-sample correction plus Student-t critical values (P).
- **For us:** A paired loss-difference test of model vs market, with HAC/clustered variance (matchday clusters), alongside a block bootstrap.
- **Verified:** V / P.

## 4. Market efficiency and biases

### Angelini & De Angelis (2019)
- **Ref:** "Efficiency of online football betting markets", *IJF* 35(2):712–721. doi:10.1016/j.ijforecast.2018.07.008. [EconPapers](https://econpapers.repec.org/RePEc:eee:intfor:v:35:y:2019:i:2:p:712-721)
- **Result:** 41 bookmakers, 11 European leagues, 11 years. Using **best odds** across bookmakers, 8 leagues' markets were efficient and 3 showed exploitable inefficiencies.
- **For us:** Any inefficiency mostly needs best-odds line shopping. Our default (average odds) is harsher, deliberately. Report max-odds as a labelled best case.
- **Verified:** V.

### Favourite–longshot bias (FLB) in football
- A CEPR discussion paper ([DP17949](https://repec.cepr.org/repec/cpr/ceprdp/DP17949.pdf)) reports a strong FLB in European football, with longshots losing far more than favourites, even with low-margin books like Pinnacle. (P)
- Hegarty & Whelan ([UCD WP24/03](https://www.ucd.ie/economics/t4media/WP24_03.pdf)) argue standard inverse-odds tests are biased against finding FLB. (P)
- Studies of English football since 2010 find odds roughly unbiased overall, but individual bookmakers inefficient. (P; source not pinned down)
- **For us:** Margin-removal methods that model FLB (Shin, power, odds-ratio) should beat proportional normalisation. Our Phase 1 table already showed favourites at 1.10–1.30 losing ≈−1% (close to fair), consistent with margin being loaded onto longshots.

### How sharp is Pinnacle's closing line?
- Practitioner sources (football-data.co.uk's [closing-odds blog](https://football-data.co.uk/blog/closing_odds.php), analyses of FiveThirtyEight SPI vs Pinnacle) treat Pinnacle closing as the gold standard and find public models can't beat it. Kaunitz et al. (2017) find the **mean closing odds across bookmakers** is itself a very strong predictor.
- I found **no peer-reviewed head-to-head sharp-vs-soft calibration study** in this session. **We'll measure it ourselves** on development data (Pinnacle vs average vs B365 closing, same matches).
- **Verified:** P (non-academic sources).

## 5. Margin removal

| Method | Source | Verification |
|---|---|---|
| Proportional ("basic normalisation") | standard | n/a |
| **Shin** | H. S. Shin, "Measuring the incidence of insider trading in a market for state-contingent claims", *Economic Journal* 103(420):1141–1153 (1993). [IDEAS](https://ideas.repec.org/a/ecj/econjl/v103y1993i420p1141-53.html) | V |
| Shin applied to football | E. Štrumbelj, "On determining probability forecasts from betting odds", *IJF* 30(4):934–943 (2014) | P: secondary sources say Shin beats basic normalisation and regression approaches |
| **Power** | Vovk & Zhdanov (2009); S. Clarke, S. Kovalchik, M. Ingram, "Adjusting bookmaker's odds to allow for overround", *Am. J. Sports Sci.* 5(6):45–49 (2017). doi:10.11648/j.ajss.20170506.12 | V (abstract: keeps probabilities in [0,1], accounts for FLB). One source reports power best for ATP tennis 2-way markets (P) |
| **Odds-ratio** | K. Cheung (2015), "Fixed-odds betting and traditional odds" (as cited by R package `implied`) | P: the original text wasn't found. Method form from `implied` docs |
| Newer football-specific method | "Domain-Driven Identification of Football Probabilities", *Mathematics* 13(24):3976 (MDPI, 2025) | P |

**For us:** The literature points toward Shin (or power) over proportional for 1X2. For a 2-way market
Shin and proportional nearly coincide. Since the sources are mixed or partly unverified, **we decide empirically** (Part C1).

## 6. Exploiting markets

### Kaunitz, Zhong & Kreiner (2017)
- **Ref:** "Beating the bookies with their own numbers – and how the online sports betting market is rigged", arXiv:1710.02824. Code: [github.com/Lisandro79/BeatTheBookie](https://github.com/Lisandro79/BeatTheBookie)
- **Method:** Treat the **mean** odds across ~32 bookmakers as fair probabilities (after a margin adjustment), and bet when a single bookmaker's price beats that by a margin.
- **Result:** Profitable in simulation (479,440 games). In live paper and real-money betting it was positive, but **their accounts were quickly restricted** (stakes cut to as little as $1.25).
- **For us:** The single most relevant paper. An edge, if it exists, is likelier to come from **price discrepancies between bookmakers relative to a consensus** than from a better model, and it's practically self-limiting. Our data has Avg/Max/B365/BFE, so we can test a simple consensus-vs-max variant (Phase 4). The limiting risk must be stated in reports.
- **Verified:** V.

### Hubáček, Šourek & Železný (2019); Hubáček & Šír (2023)
- **Refs:** "Exploiting sports-betting market using machine learning", *IJF* 35(2):783–796; "Beating the market with a bad predictive model", *IJF* 39(2):691–719, arXiv:2010.12508.
- **Method:** Train models to be accurate **and decorrelated from bookmaker probabilities**, plus portfolio-theory bet sizing. (Data: NBA 2007–2014 for 2019.)
- **Result:** Systematically positive cumulative profit for the combined method (NBA). The 2023 paper formalises why a model "bad" by standard scores can still profit, by exploiting market-maker biases.
- **For us:** Accuracy alone won't beat the market. Only information *orthogonal* to the market matters. That's exactly what our "information test" (market + model logistic blend) measures. A decorrelation penalty is a Phase 7 idea.
- **Verified:** V.

### 2017 Soccer Prediction Challenge: Berrar, Lopes & Dubitzky (2019)
- **Ref:** "Incorporating domain knowledge in machine learning for soccer outcome prediction", *Machine Learning* 108:97–126. doi:10.1007/s10994-018-5747-8.
- **Result:** Using only goals/results data (no odds), the top model was k-NN on learned rating features, and an XGBoost ensemble slightly improved it. The key factor was domain-knowledge features (recency features, ratings). The challenge was framed as finding the *limits of predictability* from such data.
- **For us:** With results-only data, sophisticated ML gives little over well-designed rating features. Expect Elo/DC-level performance, below the market.
- **Verified:** V.

## 7. Staking

- **Kelly (1956):** J. L. Kelly Jr., "A new interpretation of information rate", *Bell System Technical Journal*, July 1956 (V for existence/result: the maximum growth rate equals the information rate. Volume/pages 35(4):917–926 from memory, U). Optimal growth stake for a single binary bet: f* = (bp − q)/b with b = odds − 1.
- **Baker & McHale (2013):** "Optimal betting under parameter uncertainty: improving the Kelly criterion", *Decision Analysis* 10(3):189–199. Bets should be **shrunk** when p is estimated. Shrunken Kelly beats raw Kelly out of sample (simulation plus tennis). (V)
- **For us:** Kelly with an unproven edge means staking on noise. The project's flat $5 / 1% / 2% research stakes stay. Fractional Kelly is **reported only as a theoretical stake size** once (and if) an edge is demonstrated.

## 8. Overfitting in strategy research

| Source | Key idea | Verified |
|---|---|---|
| H. White, "A reality check for data snooping", *Econometrica* 68(5):1097–1126 (2000) | Bootstrap test of whether the *best* of many strategies beats the benchmark, given all that were tried | V |
| P. R. Hansen, "A test for superior predictive ability", *JBES* 23(4):365–380 (2005) | SPA: studentised, more powerful refinement of the Reality Check, less affected by poor or irrelevant alternatives | P |
| D. H. Bailey, M. López de Prado, "The deflated Sharpe ratio…", *J. Portfolio Mgmt* 40(5):94–107 (2014) | Adjust the performance threshold for the number of trials and non-normality | V |
| Bailey, Borwein, López de Prado, Zhu, "The probability of backtest overfitting", *J. Computational Finance* 20(4) (2017) | CSCV estimate of PBO; standard holdouts can be unreliable | V |

**For us:** The variants-tried tally isn't decoration. Phase 4 must run White RC / Hansen SPA over
**all** tried strategy variants (with returns vs a zero-edge benchmark), report the deflated
performance metric, and estimate PBO via CSCV across seasons×leagues blocks.

---

## Ranked ideas most likely to matter for this project

1. **The closing market is the bar, and it's very high.** Every academic and practitioner source agrees public-data models rarely beat sharp closing odds. *So* the primary test is model-vs-market log loss with paired tests, plus an information (blend) test.
2. **Price discrepancy vs consensus (Kaunitz et al.).** The only well-documented positive result at scale uses no football model at all, just the bookmakers' own numbers. Our data supports a test of it. Caveat: account limitation in practice.
3. **Margin removal that handles FLB (Shin, power).** It changes the benchmark itself and therefore every edge estimate. Cheap to get right, and costly to get wrong.
4. **Multiple-testing control (RC/SPA, DSR, PBO) plus a locked holdout.** With ~1,800 bets needed to detect +2% ROI, false discoveries are the dominant risk.
5. **Calibration-first model selection (Walsh & Joshi; Wheatcroft):** select on log loss and calibration, never on accuracy.
6. **Decorrelation from the market (Hubáček et al.):** only information orthogonal to the market can earn money. Tested via the blend coefficient on the model.
7. **Dixon–Coles with time decay and Elo/pi-ratings:** solid, simple, well understood. Expected to lose to the market on their own but useful as inputs.
8. **Bivariate/dynamic/Weibull goal models:** marginal gains in the literature, so only pursued if diagnostics show specific misfit (draws, dispersion).
9. **Kelly sizing:** irrelevant until an edge is shown, and even then shrunken/fractional only.
