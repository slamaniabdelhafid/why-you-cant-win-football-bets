---
abstract: |
  Can a bettor using only free public data beat the football betting market on unseen matches? Using results and bookmaker odds for 8 European leagues, we built rating, goal and machine-learning models and searched 162 betting strategies on development seasons 2012/13--2023/24. We then pre-registered three tests on a locked two-season holdout (2024/25--2025/26), froze the code by cryptographic hash, and ran the tests once. On 21,733 development matches every model was less accurate than the power-devigged closing odds (ensemble log-loss gap +0.0158 nats per match). No strategy's profit survived a data-snooping correction (Hansen SPA $p=0.277$). On the holdout, the model added no information to the closing market (blend weight $b=\ensuremath{-}0.23$, 95% CI \[$-$`<!-- -->`{=html}0.49, +0.02\]; FAILURE). Backing outcomes the market favours over the model had closing-line value of $-$`<!-- -->`{=html}3.1% (FAILURE). Taking the best soft-bookmaker price whenever it beat the margin-free consensus gained closing-line value of +1.19% \[+0.75%, +1.58%\] over 1,373 bets (Holm $p=\ensuremath{6.7\times 10^{-7}}$; SUCCESS), with non-significant profit (+2.0%). Exploratory analysis traces this signal to one bookmaker quoted only in the first holdout season (60% of bets). Other bookmakers showed no value, so the development signal did not replicate, and the signal may be a data-recording artifact (that bookmaker's quotes possibly captured later). Stakes of \$5 on a \$30 bankroll (16.7% per bet) went bust under every strategy; the growth-optimal stake is about 0.75% of the bankroll. Free public data do not beat the closing line.
author:
- Abdelhafid Slamani[^1]
bibliography: references.bib
title: |
  Can Free Data Beat the Football Betting Market?\
  A Pre-Registered Evaluation of Forecasting Models and Price-Dispersion Strategies
---

**Keywords:** sports forecasting; betting markets; closing-line value; pre-registration; data snooping; reality check; Kelly criterion; association football.

# Introduction {#sec:intro}

Association football is the largest betting market in the world, and its prices are among the most studied probability forecasts in economics and statistics. A large literature builds statistical models of match outcomes from public information (goals, results, shots, ratings) and asks whether those models can beat the bookmakers (Maher 1982; Dixon and Coles 1997; Hvattum and Arntzen 2010; Constantinou and Fenton 2013; Koopman and Lit 2015). Reported answers range from enthusiastic to sceptical. Many positive results come from a single league, a few seasons, a soft benchmark (an average or a single high-margin bookmaker) or an evaluation that was chosen after the data were seen.

This paper asks a narrow and practical question:

> *With free data only, can we demonstrate, with statistical evidence on matches never used in development, a betting edge over the closing market?*

"No" was an acceptable answer from the start, and it is mostly the answer we obtain. The contribution is less the answer itself than *how* it was obtained. Every confirmatory claim was pre-registered, the code was frozen by hash before the test data were touched, the test data were opened once, and every hypothesis tried along the way is counted and corrected for. The negative results are the main result.

**Why it matters.** Three audiences care. Forecasting researchers use betting odds as a benchmark, and they need to know how hard that benchmark is to beat and how the result depends on the margin-removal method and on the bookmaker used. Researchers in empirical finance and the replication literature will recognise the problem of searching many strategies on one historical sample (White 2000; Sullivan et al. 1999; Bailey et al. 2017; Harvey et al. 2016). Betting markets are a clean, low-stakes laboratory for it. Finally, retail bettors are offered a steady stream of "models" and "systems". A transparent, fully reproducible negative result, with the arithmetic of bankroll ruin, is a useful public good.

**Contributions.**

- **A pre-registered, single-use holdout evaluation** of football betting hypotheses. Three tests were written down, with success, failure and inconclusive criteria and a power analysis. The code was frozen by SHA-256 hash and the holdout was run once, with every access logged (Section [4.9](#sec:prereg){reference-type="ref" reference="sec:prereg"}, Figure [2](#fig:timeline){reference-type="ref" reference="fig:timeline"}).

- **A full accounting of the strategy search.** All 162 variants tried during development are counted. A global White Reality Check and Hansen SPA test over the rebuilt variants shows that none has significant profit after correction (Section [5.3](#sec:search){reference-type="ref" reference="sec:search"}).

- **Model versus market on 21,733 development matches.** Elo, pi-ratings, Dixon--Coles, regularised logistic regression, gradient boosting and their ensemble are all compared with power-devigged Pinnacle closing odds. An encompassing (log-pool) test shows that the models add no information to the market, in development and in the holdout (Sections [5.2](#sec:res-models){reference-type="ref" reference="sec:res-models"} and [5.5](#sec:res-holdout){reference-type="ref" reference="sec:res-holdout"}).

- **A pre-registered replication of the price-dispersion idea** of Kaunitz et al. (2017). We find a statistically robust closing-line value (CLV) at soft bookmakers' prices, but no significant profit. Exploratory analysis traces the signal mostly to one bookmaker (Section [5.7](#sec:res-explore){reference-type="ref" reference="sec:res-explore"}).

- **Theory that explains the pattern** (Section [6](#sec:theory){reference-type="ref" reference="sec:theory"}). We give an information-ordering argument for why public-data models cannot beat a calibrated closing line, a simple pricing model for soft-book deviations, the exact link between CLV and expected return and the conditions under which it fails, the variance arithmetic that makes ROI uninformative at these sample sizes, and gambler's-ruin and Kelly calculations for small bankrolls.

- **A reproducible pipeline.** Every number in this paper is a macro generated from committed result files, and a cross-check script verifies them (see the Reproducibility statement).

**Summary of findings.**

- **Models.** In development, the closing market beat every model by +0.0150 to +0.0214 nats per match. On the holdout, the frozen ensemble received a negative weight when pooled with the closing market ($b=\ensuremath{-}0.232$, one-sided $p=0.963$), so the pre-registered FAILURE criterion was met.

- **Market-disagreement rule (test 2).** Backing outcomes the market rates well above our model had a development ROI of +4.5% but a CLV of $-$`<!-- -->`{=html}1.6%. The holdout reproduced the pattern (ROI +7.2%, CLV $-$`<!-- -->`{=html}3.1%) and the test failed.

- **Soft-bookmaker consensus deviation (test 3).** The holdout CLV was +1.19% \[+0.75%, +1.58%\], Holm-adjusted $p=\ensuremath{6.7\times 10^{-7}}$, so the test succeeded. The ROI was +2.0% \[$-$`<!-- -->`{=html}3.3%, +7.4%\]. Excluding the dominant bookmaker, CLV was +0.3% \[$-$`<!-- -->`{=html}0.4%, +1.0%\] (exploratory).

- **Bankroll.** With \$5 stakes on a \$30 bankroll, both holdout strategies went bust in their realised sequence of bets, after 18 and 22 bets. With 1% stakes neither did. The surviving signal's growth-optimal stake is about 0.75% of the bankroll.

**Outline.**

- Section [2](#sec:related){reference-type="ref" reference="sec:related"} reviews related work.

- Section [3](#sec:data){reference-type="ref" reference="sec:data"} describes the data.

- Section [4](#sec:methods){reference-type="ref" reference="sec:methods"} describes the methods and the pre-registration protocol.

- Section [5](#sec:results){reference-type="ref" reference="sec:results"} presents development, holdout and exploratory results.

- Section [6](#sec:theory){reference-type="ref" reference="sec:theory"} explains them.

- Sections [7](#sec:discussion){reference-type="ref" reference="sec:discussion"}--[9](#sec:conclusion){reference-type="ref" reference="sec:conclusion"} discuss implications and limitations, and conclude.

# Related work {#sec:related}

## Goal and rating models

Maher (1982) modelled home and away goals as independent Poisson variables with team attack and defence parameters. Dixon and Coles (1997) added a correction for low scores, which the independent model handles poorly, and exponential time-weighting of the likelihood. They reported positive returns against 1990s bookmaker odds. Karlis and Ntzoufras (2003) proposed bivariate and diagonal-inflated Poisson models to capture goal correlation and excess draws. Rue and Salvesen (2000) and Koopman and Lit (2015) let team strengths evolve as latent stochastic processes, and Boshnakov et al. (2017) replaced the Poisson with Weibull count marginals. Goddard (2005) compared goal-based and result-based regressions and found little difference in forecasting performance.

Rating systems summarise past results in one number per team. Hvattum and Arntzen (2010) adapted the chess rating of Elo (1978) to football, weighting updates by goal difference and mapping rating differences to probabilities with an ordered logit (McCullagh 1980). They found Elo informative but less accurate than bookmaker odds. Constantinou and Fenton (2013) proposed pi-ratings, with separate home and away ratings updated from goal-difference errors, and reported improvements over Elo. Wunderlich and Memmert (2018) showed that ratings derived *from* betting odds forecast better than result-based Elo. Machine-learning studies such as the 2017 Soccer Prediction Challenge (Berrar et al. 2019) found that good rating features matter more than the learning algorithm.

*Relation to our results.* Our Dixon--Coles, Elo, pi-rating and LightGBM (Ke et al. 2017) models reproduce the literature's relative ordering. The goal and rating models are within a few thousandths of a nat of each other, consistent with Goddard (2005) and Berrar et al. (2019). All of them are clearly worse than the closing market. This *agrees* with Hvattum and Arntzen (2010) and Wunderlich and Memmert (2018). It is consistent with the betting profits reported by Dixon and Coles (1997) and Koopman and Lit (2015) applying to older, higher-margin markets or to benchmarks other than sharp closing odds. On a modern sharp closing line, with a pre-registered test, we find no information beyond the market.

## Betting-market efficiency and the favourite--longshot bias

Fixed-odds football markets have been tested for efficiency since Pope and Peel (1989). Kuypers (2000) documented inefficiencies and offered a bookmaker-behaviour explanation. Dixon and Pope (2004) and Goddard and Asimakopoulos (2004) found that statistical forecasts contain some information not in the odds of that period. Forrest et al. (2005) showed that odds-setters' forecasts improved over time and came to dominate statistical models. Vlastakis et al. (2009) found occasional arbitrage across bookmakers and some profitable model-based strategies. Angelini and De Angelis (2019) studied 41 bookmakers over eleven years and concluded that most leagues were efficient when the best available odds were used, with a few exceptions. Direr (2013) reported a favourite--longshot pattern in European football odds. Deutscher et al. (2018) found inefficiencies that disappear quickly. Winkelmann et al. (2021) documented a temporary mispricing when home advantage vanished in empty stadiums.

The favourite--longshot bias, the tendency of longshots to be over-priced relative to favourites, is documented across betting markets (Thaler and Ziemba 1988). Explanations include risk-loving bettors and probability misperception (Snowberg and Wolfers 2010), insider trading (Shin 1991, 1993) and bookmaker risk aversion under competition (Whelan 2024). Levitt (2004) argued that bookmakers do not simply balance their books; they set prices to exploit predictable bettor biases. Moskowitz (2021) used sports betting as a laboratory for asset-pricing anomalies and found momentum-like price drift that is too small to overcome transaction costs.

*Relation to our results.* We *agree* that sharp closing prices are close to efficient for the information we have. Our consensus-deviation result *extends* Angelini and De Angelis (2019): the value lies not in the average market but in the dispersion of individual bookmakers' prices around it. Like Moskowitz (2021) and Deutscher et al. (2018), we find that the residual inefficiency is small relative to the bookmaker margin and fragile over time.

## The closing line as a forecast and closing-line value as a skill measure

Betting odds are strong probability forecasts (Spann and Skiera 2009; Štrumbelj and Šikonja 2010). The prices of exchanges and of low-margin bookmakers that accept informed money ("sharp" books) are typically more accurate than those of high-margin, retail-oriented bookmakers ("soft" books) (Franck et al. 2010; Štrumbelj and Šikonja 2010). In matched UK horse-racing data, person-to-person exchanges showed significantly lower pricing biases than traditional bookmakers (Smith et al. 2006). This microstructure difference matters below, because the same soft-book price can look good against one sharp benchmark and neutral against another. Prices incorporate information quickly, including in-play (Croxson and Reade 2014). These properties are the economic basis for treating the *closing* price, the last price before kick-off, as the best available estimate of the outcome probability. Prediction markets are known to aggregate dispersed information in the same way (Wolfers and Zitzewitz 2004; Hayek 1945).

*Closing-line value* (CLV) measures whether a bettor obtains prices better than the margin-free closing price. CLV is widely used by practitioners as the most reliable short-run indicator of skill. We found no peer-reviewed treatment that derives its relation to expected return or tests its conditional calibration, and we supply both (Section [6.3](#sec:theory-clv){reference-type="ref" reference="sec:theory-clv"}). Our holdout result *qualifies* the practitioner view. CLV is an expectation under a model of the truth (the devigged closing line), and on one selected bet set (test 2) the realised outcomes deviate from that model by more than chance would comfortably allow (Section [6.4](#sec:theory-roi){reference-type="ref" reference="sec:theory-roi"}).

## Margin removal

Bookmaker odds imply probabilities that sum to more than one. Shin (1993) derived margin-removal from a model with insider traders. Štrumbelj (2014) found that Shin probabilities forecast football better than basic normalisation. Clarke et al. (2017) proposed the power method, which raises implied probabilities to a common power and so takes more margin from longshots. We compare proportional, additive, power, Shin and odds-ratio methods on Pinnacle closing odds. Power and Shin are statistically indistinguishable and both are better calibrated than proportional normalisation (Table [3](#tab:margin){reference-type="ref" reference="tab:margin"}), which *agrees* with Štrumbelj (2014) and Clarke et al. (2017).

## Exploiting price dispersion and decorrelation

Kaunitz et al. (2017) proposed betting whenever a bookmaker's price exceeds what the average across bookmakers implies, after a margin adjustment. They reported simulated profits over hundreds of thousands of matches and positive real-money returns, until bookmakers restricted their accounts. Hubáček et al. (2019) trained models to be accurate and *decorrelated* from bookmaker probabilities. Hubáček and Šı́r (2023) formalised why a model that scores worse than the market can still make money if its errors are orthogonal to the market's biases.

*Relation to our results.* Our test 3 is a pre-registered, out-of-sample replication of the core Kaunitz et al. (2017) idea at prices of named, non-sharp bookmakers. We *replicate* its sign on the pre-registered metric (CLV), but not its profitability. We also show that a large part of the apparent profit at aggregated "maximum" odds comes from outlier quotes that are more than 5% above every named major bookmaker. No bettor could rely on taking such quotes. Our encompassing test is the population analogue of Hubáček et al. (2019)'s decorrelation idea. It asks whether the part of the model orthogonal to the market predicts outcomes, and finds that it does not.

## Forecast evaluation

Proper scoring rules reward honest probability forecasts (Gneiting and Raftery 2007). Football forecasts are commonly scored by the Brier score (Brier 1950) and the ranked probability score (Epstein 1969), which Constantinou and Fenton (2012) advocated for ordinal outcomes. Wheatcroft (2021) argued that the logarithmic (ignorance) score identifies the better forecaster more reliably. We use log loss as the primary metric and report the others. Paired forecast comparisons follow Diebold and Mariano (1995), with the small-sample adjustment of Harvey et al. (1997). Our observations are dependent within matchweeks, so we use cluster-robust variances and cluster (block) bootstraps (Cameron et al. 2008; Politis and Romano 1994).

## Pre-registration, data snooping and backtest overfitting

The replication crisis showed how flexible analysis inflates false positives (Ioannidis 2005; Simmons et al. 2011; Open Science Collaboration 2015). Pre-registration, stating the hypotheses and analysis before seeing the data, is the standard remedy (Nosek et al. 2018). In finance, testing many trading rules on one history is known as data snooping. The responses include White's Reality Check (White 2000; Sullivan et al. 1999), Hansen's test for superior predictive ability (Hansen 2005), stepwise procedures (Romano and Wolf 2005), multiple-testing thresholds for factor discovery (Harvey et al. 2016; Harvey and Liu 2015), the deflated Sharpe ratio (Bailey and López de Prado 2014) and the probability of backtest overfitting (Bailey et al. 2017). We combine a single-use, pre-registered holdout with RC/SPA over the development search and Holm's step-down procedure (Holm 1979) across the confirmatory tests.

## Staking, ruin and account restrictions

Kelly (1956) derived the growth-optimal bet size. Thorp (2006) and MacLean et al. (2010) discuss its properties and the case for fractional Kelly. Baker and McHale (2013) showed that Kelly stakes should be shrunk when the edge is estimated. Classical gambler's-ruin results (Feller 1968) give the probability of losing a finite bankroll.

That bookmakers restrict winning customers is widely reported but seldom documented. Kaunitz et al. (2017) report their own accounts being limited. A trade-press report of a Massachusetts Gaming Commission staff analysis (Covers.com 2025) states that about 0.64% of accounts in that state were limited, and that bettors who consistently beat the closing line were more likely to have their limits reduced. We use these sources only qualitatively, and we could not verify the underlying regulatory document. Newall (2015) and Levitt (2004) describe how bookmaker pricing and product design favour the house.

# Data {#sec:data}

## Source and coverage

All data come from Football-Data.co.uk (Football-Data.co.uk 2026), a free source of match results, match statistics and bookmaker odds. We use 8 leagues: the top divisions of England (E0), Spain (SP1), Italy (I1), Germany (D1), France (F1), the Netherlands (N1) and Portugal (P1), and the English second tier (E1). The database holds 62,905 completed matches in 176 league-seasons from 2005/06 onwards (Table [1](#tab:coverage){reference-type="ref" reference="tab:coverage"}). Each source file is stored with its SHA-256 hash, and ingestion is idempotent. Team names are mapped to stable identifiers through an alias table.

::: {#tab:coverage}
  League                          Seasons   Matches   Dev. 1X2 eval.    Holdout   Pinnacle close   BF Exch. close   O/U close
  -------------------- ------------------ --------- ----------------- --------- ---------------- ---------------- -----------
  England 1 (E0)         2005/06--2026/27     8,100             4,560       760              64%              11%         34%
  Spain 1 (SP1)          2005/06--2026/27     8,118             4,560       760              63%              11%         34%
  Italy 1 (I1)           2005/06--2026/27     8,108             4,560       760              63%              11%         34%
  Germany 1 (D1)         2005/06--2026/27     6,525             3,672       612              63%              11%         34%
  France 1 (F1)          2005/06--2026/27     7,765             4,385       612              62%               9%         31%
  England 2 (E1)         2005/06--2026/27    11,808             6,624     1,104              63%              11%         35%
  Netherlands 1 (N1)     2005/06--2026/27     6,478             3,598       612              62%              11%         34%
  Portugal 1 (P1)        2005/06--2026/27     6,003             3,540       612              67%              12%         37%
  All                                        62,905                                                               

  : Data coverage: completed matches in the database by league, and the share of matches with Pinnacle, Betfair Exchange and over/under 2.5 closing prices (all seasons). The holdout comprises 2024/25 and 2025/26; the season in progress (2026/27) is excluded from all evaluations.
:::

**Odds fields.** For each match the source provides, depending on season:

- 1X2 (home/draw/away) prices of several individual bookmakers;

- an aggregate average and maximum across a wider set of bookmakers. These are Betbrain-based fields in early seasons and the source's own market average and maximum later, which we store as separate fields;

- Pinnacle prices (a low-margin bookmaker that accepts large stakes from winning customers);

- Betfair Exchange prices (a peer-to-peer exchange that charges commission on net winnings);

- over/under 2.5 goals prices.

Prices come in two snapshots. The *pre-closing* snapshot is collected a day or more before kick-off (for weekend matches, typically on the Friday). The *closing* snapshot is collected at or near kick-off. Closing prices exist for Pinnacle and the averages from 2012/13 and for over/under 2.5 from 2019/20. Neither snapshot carries a timestamp, so we never know how long a quoted price was available or for what stake. We store prices with a null observation time and a pre-closing/closing label.

**Splits.**

- **Warm-up (2005/06--2011/12).** Ratings are initialised and every hyperparameter is tuned on 2008/09--2011/12 only.

- **Development evaluation (2012/13--2023/24).** Walk-forward out-of-sample predictions; 2019/20--2023/24 only for over/under, because closing over/under prices start then. The development top-five 1X2 set has 21,733 matches with a closing benchmark.

- **Locked holdout (2024/25 and 2025/26).** 5,832 completed matches in all eight leagues. The code refused to return these seasons to any evaluation until the pre-registered unlock (Section [4.9](#sec:prereg){reference-type="ref" reference="sec:prereg"}).

- **Live (2026/27 onwards).** Excluded from all historical evaluation and reserved for forward paper trading.

## Data-quality checks

Validation checked every league-season for:

- match counts against the expected fixture count;

- duplicate fixtures;

- results consistent with goals;

- shots on target not exceeding shots;

- implausible overrounds;

- closing-odds coverage.

Of 176 league-seasons checked, 84 failed at least one check, and 28 failed excluding the expected low closing-odds coverage of early seasons. Most remaining flags are isolated implausible booksums in one odds field (23 rows). Those prices are treated as missing through the quality thresholds in the configuration (1X2 booksum in $[1.00,1.25]$, over/under in $[1.00,1.20]$). Two league-seasons are short because 2019/20 was curtailed by COVID-19 (France and the Netherlands).

## Known limitations of the data

1.  **No timestamps.** "Pre-closing" is a snapshot of unknown age. A price recorded in the snapshot may have lasted minutes or days, and may have been available only for small stakes.

2.  **The Pinnacle gap.** Pinnacle quotes disappear from the source in January 2026: England 2026-01-08, Spain 2026-01-12, Italy and Germany 2026-01-14, France 2026-01-04. In the top five, Pinnacle closing prices cover 100% of 2024/25 matches but only 51% of 2025/26 matches. After the gap the benchmark falls back to Betfair Exchange and then to the market average (Section [4.2](#sec:bench){reference-type="ref" reference="sec:bench"}).

3.  **A changing bookmaker set.** The individual bookmakers in the files change over time (Figure [1](#fig:coverage){reference-type="ref" reference="fig:coverage"}, right). Interwetten supplied 34% of the development soft-book prices for test 3 and is absent from both holdout seasons. The two holdout seasons also differ from each other: 1xBet quotes 97% of 2024/25 matches but 0% of 2025/26 matches, Betfair Sportsbook appears only in 2024/25, and BetMGM, Betfred, Coral and Ladbrokes only in 2025/26. This matters for any strategy that selects among bookmakers.

4.  **Aggregated maxima.** The "maximum" price field aggregates many bookmakers. It includes stale or erroneous quotes that no bettor could have taken (Section [5.4](#sec:res-consensus){reference-type="ref" reference="sec:res-consensus"}).

<figure id="fig:coverage" data-latex-placement="t">
<img src="figures/fig_coverage.png" />
<figcaption>Left: share of matches with a Pinnacle closing 1X2 price by league and season. Pinnacle closing prices start in 2012/13 in the source and stop in January 2026 (the lighter final column). Right: number of named bookmakers quoting pre-closing 1X2 prices for more than half of the matches in a season.</figcaption>
</figure>

# Methods {#sec:methods}

Notation: match $i$ with home team $h$ and away team $a$; home and away goals $x,y$; outcome $r\in\{H,D,A\}$; decimal odds $o_k$ for outcome $k$; implied probabilities $\pi_k=1/o_k$; booksum $B=\sum_k \pi_k>1$ (the overround is $B-1$).

## Margin removal {#sec:margin}

A margin-removal ("devig") method maps $\pi$ to probabilities $p$ with $\sum_k p_k=1$. We compare five methods: $$\begin{align}
\text{proportional:}\quad & p_k = \pi_k/B, \\
\text{additive:}\quad & p_k = \pi_k - (B-1)/K, \\
\text{power:}\quad & p_k = \pi_k^{\,c},\ \ c>1 \text{ solving } \textstyle\sum_k \pi_k^c = 1, \qquad\text{(1)}\\
\text{Shin:}\quad & p_k = \frac{\sqrt{z^2 + 4(1-z)\pi_k^2/B}-z}{2(1-z)},\ \ z\in[0,1) \text{ solving } \textstyle\sum_k p_k=1,\\
\text{odds ratio:}\quad & p_k = \frac{\pi_k}{c+\pi_k-c\,\pi_k},\ \ c\ge1 \text{ solving } \textstyle\sum_k p_k=1 .
\end{align}$$ Shin's $z$ is the share of insider money in the model of Shin (1993). The power, Shin and odds-ratio methods take proportionally more margin from longshots and so reproduce a favourite--longshot bias. Their free parameters are found by bisection, since $\sum_k p_k$ is monotone in each. We chose the method on development data (Table [3](#tab:margin){reference-type="ref" reference="tab:margin"}). Power and Shin tie, both beat proportional normalisation on calibration, and we use power throughout, with Shin as a sensitivity check.

## Benchmark {#sec:bench}

The *closing benchmark* for match $i$ is the power-devigged closing probability vector $p^{\mathrm{close}}_i$ from the first available of: Pinnacle closing; Betfair Exchange closing (devigged as quoted); market-average closing. Prices outside the quality thresholds count as missing. In development the benchmark is almost always Pinnacle. In the holdout it switches source when Pinnacle disappears.

## Forecasting models {#sec:models}

All models use only information available before kick-off. Every hyperparameter was tuned on 2008/09--2011/12 and then frozen; nothing was re-tuned after evaluation seasons were scored.

**Elo.** Each team has a rating $R$. The expected home score is $E=1/\bigl(1+10^{-(R_h+\mathrm{HFA}-R_a)/400}\bigr)$. After a match with actual score $S\in\{1,\tfrac12,0\}$, $$\begin{equation}
\Delta = K\,(1+|x-y|)^{\lambda}\,(S-E),\qquad R_h\leftarrow R_h+\Delta,\quad R_a\leftarrow R_a-\Delta,
\end{equation}$$ which weights updates by goal difference as in Hvattum and Arntzen (2010). Tuning over 71 configurations gave $K=10$, $\mathrm{HFA}=20$ and $\lambda=0.75$, with no between-season regression. Promoted teams start at the mean of the previous season's three lowest ratings in their league.

**Pi-ratings.** Following Constantinou and Fenton (2013), each team has a home rating $R^H$ and an away rating $R^A$ on a goal-difference scale. With $g(R)=\operatorname{sign}(R)(b^{|R|/c}-1)$, the predicted goal difference is $\hat g=g(R^H_h)-g(R^A_a)$ and the error is $e=(x-y)-\hat g$. A dampened error $\psi(e)=\operatorname{sign}(e)\,c\log_b(1+|e|)$ updates the ratings: $R_h^H \mathrel{+}= \lambda\psi$, $R_h^A \mathrel{+}= \gamma\lambda\psi$, $R_a^A \mathrel{-}= \lambda\psi$ and $R_a^H \mathrel{-}= \gamma\lambda\psi$, with $b=10$ and $c=3$. We tuned $\lambda=0.035$, $\gamma=0.9$ and a between-season regression of 0.1.

**Ordered logit.** Rating differences are mapped to 1X2 probabilities by an ordered logit (McCullagh 1980) with league-specific cut-points $\theta_{1g}<\theta_{2g}$: $P(A)=\sigma(\theta_{1g}-\eta)$, $P(H)=1-\sigma(\theta_{2g}-\eta)$, $\eta=\beta^\top x_i$, where $\sigma$ is the logistic function. The model labelled "Elo + pi" uses both rating differences as covariates. It is refitted each season on all earlier seasons.

**Dixon--Coles.** Goals follow $$\begin{equation}
P(x,y)=\tau_{\lambda,\nu,\rho}(x,y)\,\mathrm{Pois}(x;\lambda)\,\mathrm{Pois}(y;\nu),\quad
\log\lambda=\mu_g+\eta_g+\alpha_h+\delta_a,\quad \log\nu=\mu_g+\alpha_a+\delta_h, \qquad\text{(2)}
\end{equation}$$ with $\tau(0,0)=1-\lambda\nu\rho$, $\tau(0,1)=1+\lambda\rho$, $\tau(1,0)=1+\nu\rho$, $\tau(1,1)=1-\rho$ and $\tau=1$ otherwise (Dixon and Coles 1997). Parameters maximise the time-weighted, ridge-penalised log-likelihood $$\begin{equation}
\ell(\theta)=\sum_i w_i\bigl[\log\tau_i + x_i\log\lambda_i-\lambda_i+y_i\log\nu_i-\nu_i\bigr]
-\kappa\sum_{\text{teams}}(\alpha^2+\delta^2),\qquad w_i=e^{-\xi(t-t_i)},
\end{equation}$$ over a four-year window, with an analytic gradient and $\rho\in[-0.25,0.25]$. We tuned $\xi=0.0019$ per day (half-life 1.0 years) and $\kappa=3$. The model is refitted twice weekly, which gave 4,252 walk-forward fits, all converged. The mean fitted $\rho$ was $-$`<!-- -->`{=html}0.047 and the mean home effect 0.25 log-goals. Outcome probabilities sum the renormalised score matrix for $x,y\le10$.

**Machine learning.** A multinomial logistic regression (L2 penalty $C=0.001$) and LightGBM (Ke et al. 2017) (8 leaves; 152 trees for 1X2 and 113 for over/under, chosen by early stopping on 2011/12) use as-of-kickoff features:

- tuned Elo and pi ratings;

- rolling goals, points, shots and shots on target;

- venue form and rest days;

- league scoring rates and league indicators.

No odds are used as inputs. Each season is predicted from a model trained on all earlier seasons.

**Ensemble.** The ensemble averages the 1X2 probabilities of Elo + pi, Dixon--Coles and LightGBM. This combination was fixed before evaluation, and it is the model frozen for holdout test 1.

## The information (encompassing) test {#sec:blend}

Whether a model $q$ adds information to the market $m$ is tested with logarithmic pooling, a conditional logit with outcome-specific intercepts: $$\begin{equation}
p_k \;=\; \frac{\exp\bigl(c_k + a\log m_k + b\log q_k\bigr)}{\sum_j \exp\bigl(c_j + a\log m_j + b\log q_j\bigr)},\qquad c_H=0. \qquad\text{(3)}
\end{equation}$$ With $b=0$ this is a recalibration of the market. The model adds information if and only if $b>0$. We fit (3) by Newton--Raphson and obtain a cluster-robust sandwich covariance with matchweek clusters. We also compare, out of sample, a blend fitted on earlier seasons with a market-only recalibration fitted the same way.

## Forecast evaluation {#sec:eval}

For forecast $p_i$ and outcome $r_i$ we compute:

- log loss $-\log p_{i,r_i}$ (primary; natural logarithm, so differences are in *nats* per match);

- the Brier score $\sum_k(p_{ik}-o_{ik})^2$, where $o_{ik}$ indicates the outcome;

- the ranked probability score (RPS) on cumulative probabilities in the order $H,D,A$;

- calibration: one-vs-rest reliability tables and the slope of the logistic recalibration $\operatorname{logit}(o)=\alpha+\beta\operatorname{logit}(p)$ ($\beta>1$ means under-confident).

Model and market are compared on identical matches through paired loss differences $d_i=L(q_i)-L(m_i)$:

- a Diebold--Mariano-type statistic $t=\bar d/\widehat{\mathrm{SE}}_{\mathrm{cl}}$ with a cluster-robust standard error over ISO-week clusters, referred to $t_{G-1}$ (the small-sample spirit of (Harvey et al. 1997));

- a 95% matchweek-cluster bootstrap confidence interval (Cameron et al. 2008) with 2,000 resamples.

## Strategies and closing-line value {#sec:clv}

A strategy maps information available at the pre-closing snapshot to a set of bets with prices $o$. We define the *fair closing-line value* of a bet on outcome $k$ as $$\begin{equation}
\mathrm{CLV} = o_k\,p^{\mathrm{close}}_k - 1, \qquad\text{(4)}
\end{equation}$$ the bet's expected one-unit return if the devigged closing probability is the true probability. For Betfair Exchange prices, $o$ is replaced by the net price $1+(o-1)(1-c)$ with commission $c=5\%$. The flat-stake return is $R=o\,\mathbb 1\{\text{win}\}-1$, and ROI is its mean. The three families carried to the holdout are as follows.

- **H-DISAGREE** (test 2) backs outcome $k$ of a top-five 1X2 match when the power-devigged pre-closing probability $m_k$ exceeds the Elo + pi ordered-logit probability $q_k$ by more than $\delta=0.10$. It uses Pinnacle pre-closing when all three Pinnacle prices exist and market-average pre-closing otherwise, at the same source's price. Several outcomes of one match can qualify. The rule backs outcomes the market rates much more highly than our model.

- **C-SOFT** (test 3) is a consensus-deviation rule in the spirit of Kaunitz et al. (2017).

  - The consensus probability $\bar p_k$ is the power-devigged market-average pre-closing price.

  - The price is the best pre-closing quote among *named soft sportsbooks* present in the row: 1xBet, Bet365, Bet&Win, Betfair Sportsbook, Betfred, BetMGM, BetVictor, Coral, Interwetten, Ladbrokes, Paddy Power, Sky Bet and William Hill. Pinnacle, exchanges and aggregate maxima are excluded.

  - It backs the single outcome with the largest edge $\bar p_k o_k-1$ if that edge is positive.

  - It runs in all eight leagues.

- **Kaunitz-style variants** (development only) use the rule in the authors' published code: bet if $(1/\bar o_k-\alpha)\,o_k-1>0$, where $\bar o$ is the average price and $\alpha$ a margin parameter, or the power consensus with thresholds. Prices are taken from the raw maximum, a maximum capped at 5% above the best named bookmaker, the best named bookmaker, the best soft bookmaker or Bet365.

## Backtesting and bankroll simulation {#sec:mc}

Every bet records its price, bookmaker, price type (pre-closing or closing), closing-benchmark source and result. The backtester refuses holdout or live seasons unless the pre-registered unlock is active. Bankroll paths start at \$30 with flat stakes of \$5 (16.7% of the bankroll, flagged as very high risk), \$0.30 (1%) and \$0.60 (2%) of the starting bankroll. There is no compounding and stakes never escalate after losses. Ruin means the bankroll falls below the next stake. Two Monte Carlo schemes simulate the same number of bets as realised:

- *bootstrap* resamples whole realised matchweeks, keeping the realised edge and within-week dependence;

- *market* draws each bet's result from its closing-line probability, the "closing line is right" world in which expected ROI equals mean CLV.

## Multiple testing {#sec:multtest}

**Development search.** We rebuilt every strategy variant tried in development, aggregated each variant's flat-stake profit (and, where defined, CLV) to a common calendar of weekly totals, and applied White's Reality Check (White 2000) and Hansen's SPA test (Hansen 2005) for the null that no variant beats zero. Both use a stationary bootstrap (Politis and Romano 1994) with mean block length of 4 weeks and 2,000 resamples. We report the consistent SPA$_c$ p-value with the lower and upper bounds SPA$_l$ and SPA$_u$, and Holm-adjusted per-variant $p$-values across all rebuilt variants. In 200 simulated datasets under the least-favourable null (all means zero), the implementation rejected at nominal 5% in 5.5% (RC) and 7.5% (SPA$_c$) of cases, which is close to nominal.

**Holdout.** The confirmatory family is the three pre-registered tests, with one-sided family-wise $\alpha=0.05$ under Holm's step-down procedure (Holm 1979): the smallest $p$ must be below $0.05/3$, the next below $0.05/2$ and the last below $0.05$. We report raw and adjusted $p$-values. We do not correct the holdout for the 162 development variants. That search could only influence *which* hypotheses were chosen, and the hypotheses were fixed before the holdout was seen. The search itself is audited separately with RC/SPA.

## Pre-registration protocol {#sec:prereg}

The protocol had five parts (Table [2](#tab:timeline){reference-type="ref" reference="tab:timeline"}, Figure [2](#fig:timeline){reference-type="ref" reference="fig:timeline"}).

1.  **Lock.** From the start of the data-building stage, before any model was fitted, the data-access layer refused to return 2024/25--2025/26 to any evaluation or backtest code. Unlocking requires two things: a disabled-by-default boolean flag in the configuration, and the exact SHA-256 hash of the committed pre-registration document. Editing the document after unlocking changes its hash and re-locks the holdout. Every unlocked access is appended to an access log. Unit tests check that the gate cannot be bypassed: a string `"true"` does not unlock, the unlock state is not cached, and holdout bets are refused even when explicitly requested while locked.

2.  **Freeze.** The holdout runner and every module it imports were frozen. The pre-registration lists the line-ending-normalised SHA-256 of 23 files, and the runner refuses to run if any differs.

3.  **Pre-register.** The document (Appendix C) fixes, for each test:

    - the hypothesis, data, leagues and closing benchmark, including the Pinnacle gap;

    - the selection rule, price and stake;

    - the primary statistic, the one-sided test, $\alpha$ and the Holm family;

    - the power analysis;

    - SUCCESS, FAILURE and INCONCLUSIVE criteria;

    - a prediction.

    It was committed before any holdout access.

4.  **Amendment.** Test 3 was originally *excluded*. A rule fixed before the development consensus-deviation analysis required significant ROI as well as CLV, and ROI was not significant. The investigator then chose to include it, with CLV primary and ROI descriptive. The amendment was committed together with the updated hash table *before* the unlock. We report this openly. The amendment was made after seeing development (not holdout) results, so it changes the confirmatory family but not the integrity of the holdout. It also cuts the other way: it increased the Holm burden on tests 1 and 2.

5.  **Run once.** After the unlock commit the runner verified all hashes, loaded the holdout, and wrote its outputs and a completion marker that blocks a second run. The outputs were committed unchanged, and the flag was reset. The access log shows 4 entries within two minutes, all from that single run.

<figure id="fig:timeline" data-latex-placement="t">
<img src="figures/fig_timeline.png" />
<figcaption>Commit timeline of the confirmatory evaluation (git history, UTC). The code freeze, the pre-registration and its amendment all precede the unlock; the holdout access log contains only the single run.</figcaption>
</figure>

::: {#tab:timeline}
+-----------------------------+-----------------------------+-----------------------------------------------+
| Commit                      | Time (UTC)                  | Event                                         |
+:============================+:============================+:==============================================+
| `31352b6`                   | 2026-11-30 13:39            | Phase 3 models and development evaluation     |
+-----------------------------+-----------------------------+-----------------------------------------------+
| `da935b8`                   | 2026-11-30 15:24            | Strategy research, backtester, holdout gate   |
+-----------------------------+-----------------------------+-----------------------------------------------+
| `5c56de1`                   | 2026-11-30 15:24            | Frozen code version (hash check)              |
+-----------------------------+-----------------------------+-----------------------------------------------+
| `550ac31`                   | 2026-11-30 15:26            | Pre-registration committed                    |
+-----------------------------+-----------------------------+-----------------------------------------------+
| `1b8c122`                   | 2026-11-30 16:46            | Runner: test 3 activated (user decision)      |
+-----------------------------+-----------------------------+-----------------------------------------------+
| `064f916`                   | 2026-11-30 16:47            | Pre-registration Amendment 1                  |
+-----------------------------+-----------------------------+-----------------------------------------------+
| `778f495`                   | 2026-11-30 16:47            | Holdout unlock (flag + pre-registration hash) |
+-----------------------------+-----------------------------+-----------------------------------------------+
| `2b4d8b3`                   | 2026-11-30 16:50            | Holdout outputs committed unchanged           |
+-----------------------------+-----------------------------+-----------------------------------------------+
| `80b0cea`                   | 2026-11-30 16:50            | Holdout re-locked                             |
+-----------------------------+-----------------------------+-----------------------------------------------+
| Holdout access log: 4 entries, 2026-11-30 16:47 to 2026-11-30 16:49 UTC (one run)                         |
+-----------------------------------------------------------------------------------------------------------+

: Commit timeline of the confirmatory evaluation (git history).
:::

# Results {#sec:results}

Sections [5.1](#sec:res-margin){reference-type="ref" reference="sec:res-margin"}--[5.4](#sec:res-consensus){reference-type="ref" reference="sec:res-consensus"} report development results (seasons up to 2023/24). Sections [5.5](#sec:res-holdout){reference-type="ref" reference="sec:res-holdout"}--[5.6](#sec:res-bankroll){reference-type="ref" reference="sec:res-bankroll"} report the pre-registered holdout results. Section [5.7](#sec:res-explore){reference-type="ref" reference="sec:res-explore"} reports exploratory analyses, which are *post hoc* and carry no confirmatory weight.

## Margin removal {#sec:res-margin}

On 21,733 top-five development matches the power-devigged Pinnacle closing line has log loss 0.9628 (Table [3](#tab:margin){reference-type="ref" reference="tab:margin"}). Proportional normalisation is under-confident, with calibration slope 1.050 against 1.014 for power and 1.025 for Shin. The log-loss differences between methods are tiny (power versus proportional $-$`<!-- -->`{=html}0.00014, $p=0.202$), so benchmark conclusions do not hinge on the method. The development CLV results were also recomputed with Shin and proportional probabilities (Section [5.4](#sec:res-consensus){reference-type="ref" reference="sec:res-consensus"}).

::: {#tab:margin}
  Method           Log loss      RPS   Calib. slope      ECE $\Delta$LL vs proportional \[95% CI\]                                       $p$
  -------------- ---------- -------- -------------- -------- ----------------------------------------------------------------------- -------
  Proportional       0.9629   0.1938          1.050   0.0082 --                                                                           --
  Additive           0.9628   0.1937          1.016   0.0072 $-$`<!-- -->`{=html}0.00013 \[$-$`<!-- -->`{=html}0.00034, +0.00007\]     0.220
  Power              0.9628   0.1937          1.014   0.0071 $-$`<!-- -->`{=html}0.00014 \[$-$`<!-- -->`{=html}0.00035, +0.00007\]     0.202
  Shin               0.9628   0.1938          1.025   0.0072 $-$`<!-- -->`{=html}0.00012 \[$-$`<!-- -->`{=html}0.00028, +0.00002\]     0.112
  Odds-ratio         0.9628   0.1938          1.028   0.0075 $-$`<!-- -->`{=html}0.00012 \[$-$`<!-- -->`{=html}0.00025, +0.00001\]     0.075

  : Margin-removal methods applied to Pinnacle closing 1X2 odds, top-5 leagues, development seasons 2012/13--2023/24 ($n=21{,}733$). Negative $\Delta$LL means better than proportional normalisation. CIs: matchweek-cluster bootstrap.
:::

## Models versus the closing market {#sec:res-models}

Every model is significantly less accurate than the closing market (Table [4](#tab:models){reference-type="ref" reference="tab:models"}). Log-loss gaps range from +0.0150 to +0.0214 nats per match. For the ensemble the gap is +0.0158 \[+0.0136, +0.0178\], about 15 cluster-robust standard errors. In every development season and every league, the 95% interval of every model's gap lies above zero (Figure [4](#fig:dll){reference-type="ref" reference="fig:dll"}). The models are reasonably calibrated: their reliability curves (Figure [3](#fig:reliability){reference-type="ref" reference="fig:reliability"}) lie close to the diagonal, but less sharply than the market's. The deficit is therefore mainly one of resolution rather than calibration. The market separates strong from weak favourites better than any public-data model. For over/under 2.5 the gap is smaller but still positive (+0.0076 to +0.0125; Table [5](#tab:models_ou){reference-type="ref" reference="tab:models_ou"}).

::: {#tab:models}
  Model                               Log loss      RPS    Brier   Slope $\Delta$LL \[95% CI\]                                     $b$ (SE)
  --------------------------------- ---------- -------- -------- ------- ------------------------------ -----------------------------------
  Market (Pinnacle close, power)        0.9628   0.1937   0.5716    1.01 --                                                              --
  Elo + ordered logit                   0.9827   0.1999   0.5853    0.95 +0.0199 \[+0.0174, +0.0224\]     $-$`<!-- -->`{=html}0.095 (0.041)
  Pi-ratings + ordered logit            0.9842   0.2003   0.5863    0.91 +0.0214 \[+0.0187, +0.0238\]     $-$`<!-- -->`{=html}0.093 (0.041)
  Elo + pi + ordered logit              0.9824   0.1998   0.5851    0.93 +0.0197 \[+0.0171, +0.0221\]     $-$`<!-- -->`{=html}0.098 (0.042)
  Dixon--Coles (time-decayed)           0.9826   0.1998   0.5852    1.08 +0.0198 \[+0.0172, +0.0221\]     $-$`<!-- -->`{=html}0.111 (0.046)
  Multinomial logistic regression       0.9778   0.1982   0.5817    0.97 +0.0150 \[+0.0127, +0.0172\]     $-$`<!-- -->`{=html}0.075 (0.046)
  LightGBM                              0.9789   0.1985   0.5823    0.95 +0.0161 \[+0.0139, +0.0183\]     $-$`<!-- -->`{=html}0.081 (0.044)
  Ensemble (Elo+pi, DC, LightGBM)       0.9786   0.1986   0.5824    1.01 +0.0158 \[+0.0136, +0.0178\]     $-$`<!-- -->`{=html}0.119 (0.049)

  : Development out-of-sample comparison with the closing market, 1X2, top-5 leagues, 2012/13--2023/24 (identical matches). $\Delta$LL = model minus market log loss per match (positive = worse); CI from a matchweek-cluster bootstrap. $b$: weight on the model in the log-pool blend with the market (equation 3), cluster-robust SE.
:::

::: {#tab:models_ou}
  Model                               Log loss    Brier   Slope $\Delta$LL \[95% CI\]
  --------------------------------- ---------- -------- ------- ------------------------------
  Market (Pinnacle close, power)        0.6676   0.4750    1.04 --
  Dixon--Coles (time-decayed)           0.6782   0.4851    0.80 +0.0106 \[+0.0078, +0.0135\]
  Multinomial logistic regression       0.6800   0.4870    1.03 +0.0125 \[+0.0095, +0.0152\]
  LightGBM                              0.6778   0.4849    1.22 +0.0103 \[+0.0077, +0.0130\]
  Ensemble (Elo+pi, DC, LightGBM)       0.6751   0.4822    1.16 +0.0076 \[+0.0054, +0.0098\]

  : Development comparison for over/under 2.5 goals, top-5 leagues, 2019/20--2023/24.
:::

The encompassing test answers the more relevant question of whether the models carry *any* information the market lacks. Pooled with the market (equation 3), every model receives a *negative* weight. The weights range from $-$`<!-- -->`{=html}0.119 to $-$`<!-- -->`{=html}0.075 (Table [4](#tab:models){reference-type="ref" reference="tab:models"}); the ensemble's is $b=\ensuremath{-}0.119$ (SE 0.049). The out-of-sample blend is no better than the market: for the ensemble the difference is +0.00011 nats, $p=0.542$. A negative $b$ means the market is, if anything, slightly over-weighted towards the information in public ratings.

<figure id="fig:reliability" data-latex-placement="t">
<img src="figures/fig_reliability.png" />
<figcaption>Development reliability diagrams (1X2, top five, 2012/13–2023/24; bins with at least 50 matches; 95% binomial intervals). All forecasts are close to calibrated; the market is sharper.</figcaption>
</figure>

<figure id="fig:dll" data-latex-placement="t">
<img src="figures/fig_dll.png" />
<figcaption>Log-loss difference, model minus closing market (positive means the market is better), by development season and by league, with 95% matchweek-cluster bootstrap intervals.</figcaption>
</figure>

## The development strategy search {#sec:search}

Table [6](#tab:search){reference-type="ref" reference="tab:search"} lists the four families of development strategies. Together with a descriptive favourites rule from the initial feasibility study and one variant that placed no bets, they make up the tally of 162 variants.

- **Model-value rules.** These back outcomes whose model probability exceeds the market's (60 variants).

- **Market--model disagreement rules** (16).

- **Low-odds rules** (13).

- **Consensus-deviation rules** (71).

Over 160 rebuilt variants and 482 development matchweeks:

- **ROI.** The best variant's weekly profit is consistent with luck: Reality Check $p=0.771$; SPA$_c$ $p=0.277$, bounds \[0.222, 0.333\]. After Holm correction 0 variants have significantly positive ROI and 52 have significantly negative ROI.

- **CLV.** By contrast, CLV is significant (SPA$_c$ $p=\ensuremath{<0.001}$ over 132 variants with a pre-closing price). All 27 variants with Holm-significant positive CLV are consensus-deviation rules.

Figure [5](#fig:roi_clv){reference-type="ref" reference="fig:roi_clv"} shows why CLV and ROI tell different stories. Variants line up along the line ROI = CLV, with enormous vertical scatter for small bet sets. CLV places each variant precisely; ROI does not.

<figure id="fig:roi_clv" data-latex-placement="t">
<img src="figures/fig_roi_clv.png" style="width:75.0%" />
<figcaption>ROI against mean fair CLV for development variants with a pre-closing price (marker area proportional to the square root of the number of bets), with the two holdout betting tests (95% intervals). ROI scatters widely around the line ROI = CLV; CLV is far more precise.</figcaption>
</figure>

::: {#tab:search}
  Family   Description                                                                                          Variants   Median bets   ROI $>0$, Holm sig.   ROI $<0$, Holm sig.   CLV $>0$, Holm sig.
  -------- -------------------------------------------------------------------------------------------------- ---------- ------------- --------------------- --------------------- ---------------------
  C4       Model-value rules (4 models $\times$ thresholds $\times$ price sources, plus no-model baselines)           60         6,964                     0                    52                     0
  E6       Market--model disagreement rules                                                                           16         5,616                     0                     0                     0
  E7       Low-odds (1.10--1.50) rules                                                                                13         1,134                     0                     0                     0
  S2       Consensus deviation (Kaunitz-style), incl. closing-odds references                                         71           310                     0                     0                    27
  All      Rebuilt variants (tally: 162)                                                                             160         2,891                     0                    52                    27

  : The development strategy search (2012/13--2023/24) and its data-snooping audit.
:::

**The market-disagreement rule (test 2) in development.** H-DISAGREE belonged to the family with the most attractive development ROIs among model-based rules (market--model disagreement). It returned +4.5% \[+0.3%, +8.4%\] over 2,508 bets. Its CLV was $-$`<!-- -->`{=html}1.6% \[$-$`<!-- -->`{=html}2.0%, $-$`<!-- -->`{=html}1.3%\], negative in all twelve seasons. Its bets were systematically worse than the closing price. We therefore pre-registered it with CLV as the primary metric and predicted FAILURE. A random outcome at the same price source and matches has CLV $-$`<!-- -->`{=html}3.1% (Table [8](#tab:placebo){reference-type="ref" reference="tab:placebo"}). So the selection recovers about half of the bookmaker margin, but not all of it.

## Consensus deviation in development {#sec:res-consensus}

Table [7](#tab:consensus){reference-type="ref" reference="tab:consensus"} reports the 1X2 consensus-deviation variants (2019/20--2023/24, all eight leagues, pre-closing prices).

- **Profit.** Nothing survives the data-snooping correction for ROI: SPA$_c$ $p=0.379$ over the implementable variants and $p=0.779$ over the 48 variants whose prices could plausibly have been obtained. The best of those made +1.6% \[$-$`<!-- -->`{=html}0.7%, +4.0%\] over 10,613 bets.

- **CLV.** CLV is strongly positive at every price source.

- **Are maximum odds real?** Partly not. Between 9% and 100% of the maximum-price bets were more than 5% above every named major bookmaker. For the largest maximum-price variant, outlier bets contributed +42.9 of the +131.9 stake units of total profit.

- **The soft-book variant (C-SOFT).** At prices of named soft bookmakers only, the rule had CLV +1.51% \[+0.97%, +2.05%\] and ROI +0.2% \[$-$`<!-- -->`{=html}6.9%, +7.5%\] over 1,922 bets.

The CLV of C-SOFT is robust in development:

- **Devig method.** It is +1.51% with Shin and +2.13% with proportional devigging.

- **Benchmark.** Against the market-average closing benchmark it is +1.67%.

- **Placebos.** The same matches with a random outcome at the best soft price give $-$`<!-- -->`{=html}3.5%; every outcome of every eligible match gives $-$`<!-- -->`{=html}4.1% (Table [8](#tab:placebo){reference-type="ref" reference="tab:placebo"}). The positive CLV is created by the selection rule, not by price shopping alone.

A rule fixed before this analysis excluded consensus deviation from the holdout unless ROI was also significant. It was added by amendment (Section [4.9](#sec:prereg){reference-type="ref" reference="sec:prereg"}).

::: {#tab:consensus}
  Rule    Price source          Bets   Avg. odds ROI \[95% CI\]                                                                       Fair CLV \[95% CI\]                                      CLV Holm $p$
  ------- ----------------- -------- ----------- ------------------------------------------------------------------------------------ ----------------------------------------------- ---------------------
  K0.02   Max (raw)            5,546        2.71 $-$`<!-- -->`{=html}0.2% \[$-$`<!-- -->`{=html}3.6%, +3.2%\]                         +1.61% \[+1.34%, +1.87%\]                         $1.0\times10^{-24}$
  K0.02   Max (capped)         5,310        2.54 +0.3% \[$-$`<!-- -->`{=html}3.2%, +3.9%\]                                            +1.25% \[+0.99%, +1.50%\]                         $9.1\times10^{-18}$
  P0      Max (raw)           10,687        3.06 +1.2% \[$-$`<!-- -->`{=html}1.1%, +3.9%\]                                            +1.10% \[+0.93%, +1.27%\]                         $9.3\times10^{-25}$
  P0      Max (capped)        10,613        2.85 +1.6% \[$-$`<!-- -->`{=html}0.7%, +4.0%\]                                            +0.84% \[+0.66%, +1.00%\]                         $2.2\times10^{-16}$
  K0.02   Best named book      1,112        3.61 $-$`<!-- -->`{=html}1.3% \[$-$`<!-- -->`{=html}10.8%, +7.7%\]                        +1.17% \[+0.45%, +1.88%\]                                       0.054
  K0.02   Best soft book         844        3.61 +0.7% \[$-$`<!-- -->`{=html}10.1%, +11.6%\]                                          +2.27% \[+1.39%, +3.12%\]                          $8.6\times10^{-6}$
  K0.02   Bet365                 301        4.80 +8.0% \[$-$`<!-- -->`{=html}15.9%, +33.8%\]                                          +0.71% \[$-$`<!-- -->`{=html}0.70%, +2.08%\]                    1.000
  P0      Best named book      2,829        3.76 $-$`<!-- -->`{=html}2.3% \[$-$`<!-- -->`{=html}7.8%, +3.5%\]                         +0.34% \[$-$`<!-- -->`{=html}0.06%, +0.69%\]                    1.000
  P0      Best soft book       1,922        3.95 +0.2% \[$-$`<!-- -->`{=html}7.1%, +7.4%\]                                            +1.51% \[+0.95%, +2.03%\]                          $7.2\times10^{-6}$
  P0      Bet365                 525        4.50 +2.8% \[$-$`<!-- -->`{=html}13.0%, +19.0%\]                                          +0.81% \[$-$`<!-- -->`{=html}0.28%, +1.90%\]                    1.000
  P0.02   Max (raw)            2,211        4.52 $-$`<!-- -->`{=html}0.3% \[$-$`<!-- -->`{=html}8.0%, +7.1%\]                         +3.50% \[+3.01%, +4.04%\]                         $5.2\times10^{-25}$
  P0.02   Max (capped)         1,765        4.06 $-$`<!-- -->`{=html}3.8% \[$-$`<!-- -->`{=html}11.9%, +3.6%\]                        +2.58% \[+2.02%, +3.19%\]                         $1.8\times10^{-13}$
  P0.02   Best named book        584        5.79 $-$`<!-- -->`{=html}11.9% \[$-$`<!-- -->`{=html}27.7%, +6.3%\]                       +3.68% \[+2.41%, +5.02%\]                          $1.4\times10^{-5}$
  P0.02   Best soft book         514        5.83 $-$`<!-- -->`{=html}11.1% \[$-$`<!-- -->`{=html}27.7%, +8.6%\]                       +3.90% \[+2.43%, +5.35%\]                          $2.0\times10^{-5}$
  P0.02   Bet365                 148        5.96 $-$`<!-- -->`{=html}4.8% \[$-$`<!-- -->`{=html}38.2%, +31.5%\]                       +1.39% \[$-$`<!-- -->`{=html}0.82%, +3.72%\]                    1.000
  K0.03   Max (raw)              641        2.26 +6.3% \[$-$`<!-- -->`{=html}2.6%, +15.1%\]                                           +4.66% \[+3.92%, +5.41%\]                         $4.1\times10^{-22}$
  K0.03   Max (capped)           499        1.94 +2.8% \[$-$`<!-- -->`{=html}6.1%, +12.0%\]                                           +3.58% \[+2.80%, +4.37%\]                         $4.7\times10^{-14}$
  K0.03   Best named book        152        2.68 $-$`<!-- -->`{=html}1.3% \[$-$`<!-- -->`{=html}19.6%, +17.5%\]                       +6.99% \[+4.71%, +9.53%\]                          $1.4\times10^{-6}$
  K0.03   Best soft book         149        2.67 $-$`<!-- -->`{=html}4.0% \[$-$`<!-- -->`{=html}21.9%, +14.8%\]                       +6.98% \[+4.61%, +9.39%\]                          $1.9\times10^{-6}$
  K0.03   Bet365                  23        4.66 $-$`<!-- -->`{=html}63.4% \[$-$`<!-- -->`{=html}94.2%, $-$`<!-- -->`{=html}28.2%\]   +5.09% \[$-$`<!-- -->`{=html}2.84%, +12.90%\]                   1.000
  P0.05   Max (raw)              329        7.29 +0.6% \[$-$`<!-- -->`{=html}25.7%, +30.5%\]                                          +6.33% \[+4.55%, +8.05%\]                          $8.2\times10^{-9}$
  P0.05   Max (capped)           140        7.97 $-$`<!-- -->`{=html}20.7% \[$-$`<!-- -->`{=html}51.5%, +17.6%\]                      +3.56% \[+0.67%, +6.72%\]                                       0.562
  P0.05   Best named book        135        8.00 $-$`<!-- -->`{=html}17.9% \[$-$`<!-- -->`{=html}47.2%, +18.4%\]                      +6.39% \[+3.02%, +9.60%\]                                       0.027
  P0.05   Best soft book         134        8.03 $-$`<!-- -->`{=html}20.3% \[$-$`<!-- -->`{=html}48.2%, +16.8%\]                      +6.26% \[+2.76%, +9.99%\]                                       0.034
  P0.05   Bet365                  35        7.81 $-$`<!-- -->`{=html}6.9% \[$-$`<!-- -->`{=html}81.1%, +87.7%\]                       +1.43% \[$-$`<!-- -->`{=html}3.53%, +6.67%\]                    1.000
  K0.05   Max (raw)               34        1.88 $-$`<!-- -->`{=html}0.0% \[$-$`<!-- -->`{=html}31.6%, +32.3%\]                       +8.65% \[+5.97%, +11.11%\]                         $2.3\times10^{-5}$
  K0.05   Max (capped)            10        1.58 +14.6% \[$-$`<!-- -->`{=html}45.6%, +59.5%\]                                         +5.97% \[+1.44%, +10.04%\]                                      0.694
  K0.05   Best named book         21        3.54 +27.6% \[$-$`<!-- -->`{=html}20.9%, +92.2%\]                                         +13.18% \[+1.07%, +25.87%\]                                     0.798
  K0.05   Best soft book          21        3.54 +27.6% \[$-$`<!-- -->`{=html}20.9%, +92.2%\]                                         +13.18% \[+1.07%, +25.87%\]                                     0.798
  K0.05   Bet365                   2        2.75 $-$`<!-- -->`{=html}5.0% \[$-$`<!-- -->`{=html}100.0%, +90.0%\]                      +20.10% \[+16.98%, +23.23%\]                                    1.000

  : Consensus-deviation variants, 1X2, pre-closing prices, all eight leagues, 2019/20--2023/24. Rules: K = Kaunitz et al. consensus with margin $\alpha$; P = power-devigged consensus with edge threshold. The variant later pre-registered as test 3 is P0 / best soft book. O/U variants and closing-price references are listed in Appendix B.
:::

::: {#tab:placebo}
  Strategy     Bet set                                                      Bets Mean fair CLV \[95% CI\]
  ------------ -------------------------------------------------------- -------- ------------------------------------------------------------------------------------
  H-DISAGREE   Placebo: random outcome, same matches and price source      2,495 $-$`<!-- -->`{=html}3.12% \[$-$`<!-- -->`{=html}3.50%, $-$`<!-- -->`{=html}2.75%\]
  H-DISAGREE   Placebo: every outcome of every eligible match             65,148 $-$`<!-- -->`{=html}3.24% \[$-$`<!-- -->`{=html}3.33%, $-$`<!-- -->`{=html}3.16%\]
  H-DISAGREE   Strategy selection                                          2,507 $-$`<!-- -->`{=html}1.64%
  C-SOFT       Placebo: random outcome, same matches and price source      1,922 $-$`<!-- -->`{=html}3.48% \[$-$`<!-- -->`{=html}3.97%, $-$`<!-- -->`{=html}2.99%\]
  C-SOFT       Placebo: every outcome of every eligible match             44,097 $-$`<!-- -->`{=html}4.14% \[$-$`<!-- -->`{=html}4.25%, $-$`<!-- -->`{=html}4.04%\]
  C-SOFT       Strategy selection                                          1,922 +1.51%

  : Development placebos: how much of each strategy's CLV comes from its selection rule rather than from the price source. H-DISAGREE: Pinnacle (else average) pre-closing price, top 5, 2012/13--2023/24; C-SOFT: best soft-book price, 8 leagues, 2019/20--2023/24.
:::

## Pre-registered holdout results {#sec:res-holdout}

Table [9](#tab:holdout){reference-type="ref" reference="tab:holdout"} gives the three confirmatory results exactly as produced by the single run. The verdicts follow mechanically from the pre-registered rules.

::: {#tab:holdout}
  Test                                   Primary statistic         Estimate \[95% CI\]                                                                              $n$        One-sided $p$             Holm $p$ Verdict   Predicted
  -------------------------------------- ------------------------- ------------------------------------------------------------------------------------ --------------- -------------------- -------------------- --------- -----------
  1\. Model information (H-INFO)         Encompassing weight $b$   $-$`<!-- -->`{=html}0.232 \[$-$`<!-- -->`{=html}0.49, +0.02\]                          3,504 matches                0.963                1.000 FAILURE   FAILURE
  2\. Market disagreement (H-DISAGREE)   Mean fair CLV             $-$`<!-- -->`{=html}3.13% \[$-$`<!-- -->`{=html}4.11%, $-$`<!-- -->`{=html}2.17%\]          352 bets                1.000                1.000 FAILURE   FAILURE
  3\. Soft-book consensus (C-SOFT)       Mean fair CLV             +1.19% \[+0.75%, +1.58%\]                                                                 1,373 bets   $2.2\times10^{-7}$   $6.7\times10^{-7}$ SUCCESS   none

  : Pre-registered holdout results (2024/25 + 2025/26), run once on 30 November 2026.
:::

**Test 1: model information. FAILURE.** On 3,504 top-five holdout matches, the closing benchmark was Pinnacle for 2,650, Betfair Exchange for 743 and the market average for 111 matches.

- **Encompassing weight.** The frozen ensemble's weight is $b=\ensuremath{-}0.232$ (SE 0.130, $z=\ensuremath{-}1.79$, one-sided $p=0.963$, Holm $p=1.000$). The upper confidence bound +0.02 is below the pre-registered 0.25, so the null of no information is *confirmed*, not merely not rejected. We predicted this outcome.

- **Raw accuracy.** The ensemble's log loss exceeds the market's by +0.0178 \[+0.0121, +0.0229\], the same magnitude as in development.

- **Frozen blend.** The development blend applied to the holdout does no better than the frozen market recalibration: $-$`<!-- -->`{=html}0.0003 \[$-$`<!-- -->`{=html}0.0009, +0.0003\].

- **Over/under 2.5.** The model is worse by +0.0080 \[+0.0045, +0.0113\].

- **Benchmark sharpness.** On the 2,649 matches with all three closing sources, Pinnacle (0.9613), Betfair Exchange (0.9609) and the market average (0.9606) have nearly identical log loss (a descriptive comparison; no test was pre-registered). So the benchmark switch after the Pinnacle gap is unlikely to matter for test 1.

**Robustness of the family.** Two checks confirm that the amendment adding test 3 does not drive the verdicts.

- **Original two-test family.** Under Holm with tests 1 and 2 only, as originally pre-registered, test 1's adjusted $p$ is 1.000, so both verdicts are unchanged.

- **Most conservative correction.** Test 3's one-sided $p=\ensuremath{2.2\times 10^{-7}}$ is below a Bonferroni threshold of $3.0\times 10^{-4}$, which counts all 162 development variants plus the three holdout tests.

**Sample sizes.** The pre-registration expected about 418 bets for test 2 and 768 for test 3, extrapolated from development rates. The holdout produced 352 and 1,373.

- **Test 2** placed fewer bets than expected, although still enough for its CLV interval to exclude zero.

- **Test 3** placed more because the bookmaker set changed. 1xBet and Betfair Sportsbook are quoted only in 2024/25. With them, the best soft price beat the consensus far more often in 2024/25 (1,032 bets) than in 2025/26 (341).

Because the sample size was not fixed in advance, power differs from plan. This does not invalidate the test, but it is one reason the test-3 result describes the rule under the holdout's bookmaker mix, not under the development mix.

**Test 2: market disagreement. FAILURE.** The rule placed 352 bets over 73 matchweeks.

- **CLV.** Mean fair CLV was $-$`<!-- -->`{=html}3.1% \[$-$`<!-- -->`{=html}4.1%, $-$`<!-- -->`{=html}2.2%\] ($t=\ensuremath{-}6.37$; one-sided $p=1.000$). The upper bound is below +1%, so the verdict is FAILURE, as predicted.

- **ROI.** The ROI was again positive, +7.2% \[$-$`<!-- -->`{=html}3.1%, +17.4%\], $p=0.181$, with a win rate of 54.0% against a break-even rate of 51.6%. Section [6.4](#sec:theory-roi){reference-type="ref" reference="sec:theory-roi"} examines whether this is luck.

The verdict is precisely that the rule's prices do not beat the devigged closing line. It is *not* a demonstration that the rule has no profitable edge. Section [6.4](#sec:theory-roi){reference-type="ref" reference="sec:theory-roi"} shows that the closing line may under-state these selections' win probabilities, which would make CLV a biased measure for this particular bet set.

**Test 3: soft-book consensus deviation. SUCCESS.** The rule placed 1,373 bets in 76 matchweeks at average odds 2.57.

- **CLV.** Mean fair CLV was +1.19% \[+0.75%, +1.58%\] ($t=+5.53$; one-sided $p=\ensuremath{2.2\times 10^{-7}}$; Holm $p=\ensuremath{6.7\times 10^{-7}}$), which passes the pre-registered bar by a wide margin. The estimate is below the development value (+1.51%), as expected for a variant selected from many.

- **ROI (secondary, descriptive).** The ROI was +2.0% \[$-$`<!-- -->`{=html}3.3%, +7.4%\] ($p=0.486$). Profitability is *not* demonstrated.

Three qualifications belong with this verdict.

1.  **One bookmaker.** The success rests mostly on one bookmaker, 1xBet, which is absent from the development data and quoted in the source only in 2024/25 (Section [5.7](#sec:res-explore){reference-type="ref" reference="sec:res-explore"}). The pre-registered *rule* succeeded; the development *finding*, value at the bookmakers then in the data, was not itself replicated.

2.  **Benchmark composition.** The CLV is measured against a benchmark whose composition changes during the holdout.

3.  **Devig sensitivity.** This was checked only in development, where Shin and proportional devigging changed the C-SOFT CLV from +1.51% to +1.51% and +2.13%. A shift of that size would not overturn the holdout verdict. We did not re-open the holdout database to check it there (Section [8](#sec:limitations){reference-type="ref" reference="sec:limitations"}).

## Bankroll outcomes {#sec:res-bankroll}

Table [10](#tab:bankroll){reference-type="ref" reference="tab:bankroll"} and Figure [6](#fig:bankroll){reference-type="ref" reference="fig:bankroll"} report the stake rules side by side. \$5 on \$30 is 16.7% of the bankroll per bet and is not a viable stake size.

- **\$5 stakes.** Both strategies went bust in the realised order of holdout bets. Test 3 went bust after 18 bets, even though it has positive CLV; test 2 after 22. The simulated risk of ruin was 82.1% (bootstrap) and 87.6% (closing line right) for test 3.

- **1% stakes (\$0.30).** Neither strategy went bust. Test 3 ended at \$38.30 (maximum drawdown 36%), with simulated ruin probabilities of 0.1% and 1.0% and a 23%--37% chance of finishing below \$30.

- **Test 2 at 1%.** It ended at \$37.57. That profit coexists with a CLV of $-$`<!-- -->`{=html}3.1%, and under the closing-line-right simulation the median final bankroll is \$26.44.

::: {#tab:bankroll}
  Strategy                Stake           Ruin (boot.)   Ruin (market) $P$(loss)   Median final          Realised final Realised ruin
  ----------------------- ------------- -------------- --------------- ----------- ------------------- ---------------- ---------------
  H-DISAGREE (352 bets)   \$5 (16.7%)            45.1%           87.7% 45% / 88%   \$92.88 / \$3.20              \$2.05 after 22 bets
  H-DISAGREE (352 bets)   \$0.30 (1%)             0.0%            0.0% 9% / 71%    \$37.46 / \$26.44            \$37.57 no
  H-DISAGREE (352 bets)   \$0.60 (2%)             0.0%            4.2% 9% / 71%    \$44.91 / \$22.88            \$45.13 no
  C-SOFT (1,373 bets)     \$5 (16.7%)            82.1%           87.6% 82% / 88%   \$3.60 / \$3.25               \$4.25 after 18 bets
  C-SOFT (1,373 bets)     \$0.30 (1%)             0.1%            1.0% 23% / 37%   \$38.14 / \$34.67            \$38.30 no
  C-SOFT (1,373 bets)     \$0.60 (2%)             6.2%           18.4% 24% / 39%   \$46.27 / \$38.87            \$46.60 no

  : Bankroll outcomes on the holdout bets, starting bankroll \$30, flat stakes, no compounding. Monte Carlo (2,000 paths over the same number of bets): 'boot.' resamples realised matchweeks; 'market' draws each result from its closing-line probability. Pairs are boot. / market. Ruin = bankroll below the next stake.
:::

<figure id="fig:bankroll" data-latex-placement="t">
<img src="figures/fig_bankroll.png" />
<figcaption>Bankroll paths on the holdout bets: realised (black, in the order the bets were placed) and Monte Carlo medians with 50% and 90% bands (bootstrap: blue; closing-line-right: orange). Left: $5 per bet (first 150 bets shown); right: 1% ($0.30) per bet. The fan charts are an independent re-simulation for display. The ruin probabilities quoted in the text and in Table <a href="#tab:bankroll" data-reference-type="ref" data-reference="tab:bankroll">10</a> come from the run’s committed Monte Carlo output.</figcaption>
</figure>

## Exploratory analyses (post hoc) {#sec:res-explore}

Nothing in this subsection was pre-registered. These analyses use only the bet tables written by the single holdout run. They do not query the database again and they do not re-test the holdout. They involve many subgroup comparisons with no multiplicity correction, so they describe patterns and suggest hypotheses. They are not findings.

**Where test 3's CLV comes from.** Table [11](#tab:explore){reference-type="ref" reference="tab:explore"} and Figure [7](#fig:test3){reference-type="ref" reference="fig:test3"} break the test-3 CLV down along several dimensions.

- **One bookmaker.** 1xBet, a bookmaker absent from the development data, supplied 826 of the 1,373 bets (60%) and 90% of the summed CLV. Its bets had CLV +1.8% \[+1.3%, +2.2%\]. The remaining 547 bets had CLV +0.3% \[$-$`<!-- -->`{=html}0.4%, +1.0%\], indistinguishable from zero (two-sided $p=0.399$). Bet365's selected prices had CLV $-$`<!-- -->`{=html}0.7%.

- **Not outlier quotes.** Unlike aggregated maximum odds, the selected prices are rarely far from the consensus: only 9 bets had a claimed edge of 5% or more. Excluding them leaves CLV at +1.16% \[+0.73%, +1.56%\]. Instead, 1xBet's prices beat the close even when they barely beat the consensus. For claimed edges below 1%, 1xBet bets had CLV +1.1% \[+0.4%, +1.7%\] against $-$`<!-- -->`{=html}0.3% \[$-$`<!-- -->`{=html}1.1%, +0.4%\] for the other books. This pattern fits a bookmaker whose pre-closing prices systematically anticipate the closing line (a low-margin book that moves early, or a book whose pre-closing snapshot is taken later), rather than isolated erroneous quotes.

- **Seasons.** CLV was +1.4% \[+0.9%, +1.9%\] in 2024/25 (1,032 bets) but +0.5% \[$-$`<!-- -->`{=html}0.1%, +1.2%\] in 2025/26 (341 bets). This apparent fade coincides with the change in the bookmaker set. 1xBet quotes 97% of 2024/25 matches and 0% of 2025/26 matches. The 2024/25 bets priced by other bookmakers had CLV $-$`<!-- -->`{=html}0.1% \[$-$`<!-- -->`{=html}1.6%, +1.5%\] (206 bets). The "concentration" and the "fade" are therefore largely one fact: the signal came from 1xBet's prices in 2024/25.

- **Benchmark.** CLV against Pinnacle closing was +1.4% (1,183 bets); against Betfair Exchange closing it was +0.0% \[$-$`<!-- -->`{=html}0.9%, +0.8%\] (159 bets). Within 2025/26 alone, the 151 Pinnacle-benchmarked bets (before the January gap) had CLV +1.0% \[$-$`<!-- -->`{=html}0.2%, +2.2%\]. The 190 later bets had +0.1% \[$-$`<!-- -->`{=html}0.6%, +0.9%\]. This within-season comparison holds the bookmaker set fixed, because 1xBet is absent throughout 2025/26. However, the benchmark switch coincides with the second half of the season, so a within-season change and a benchmark effect remain confounded.

- **Leagues.** By league, CLV ranged from +0.1% to +2.2%, positive in 8 of eight.

::: {#tab:explore}
  Breakdown      Group                                Bets   Avg. odds Fair CLV \[95% CI\]                                            ROI \[95% CI\]
  -------------- --------------------------------- ------- ----------- -------------------------------------------------------------- -----------------------------------------------------------------------------------
  Season         2024/25                             1,032        2.74 +1.4% \[+0.9%, +1.9%\]                                         +0.6% \[$-$`<!-- -->`{=html}5.9%, +7.5%\]
                 2025/26                               341        2.09 +0.5% \[$-$`<!-- -->`{=html}0.1%, +1.2%\]                      +6.3% \[$-$`<!-- -->`{=html}4.4%, +18.0%\]
  Bookmaker      1xBet                                 826        2.49 +1.8% \[+1.3%, +2.2%\]                                         +0.9% \[$-$`<!-- -->`{=html}6.8%, +8.2%\]
                 Bet&Win                               148        1.41 +0.2% \[$-$`<!-- -->`{=html}0.5%, +0.9%\]                      $-$`<!-- -->`{=html}0.9% \[$-$`<!-- -->`{=html}9.5%, +7.3%\]
                 Bet365                                115        3.47 $-$`<!-- -->`{=html}0.7% \[$-$`<!-- -->`{=html}2.0%, +0.7%\]   +12.7% \[$-$`<!-- -->`{=html}9.3%, +36.1%\]
                 BetMGM                                 80        2.87 +2.3% \[+1.1%, +3.7%\]                                         +27.4% \[$-$`<!-- -->`{=html}4.0%, +56.1%\]
                 Betfair Sportsbook                     79        4.72 $-$`<!-- -->`{=html}0.9% \[$-$`<!-- -->`{=html}4.2%, +2.1%\]   $-$`<!-- -->`{=html}10.8% \[$-$`<!-- -->`{=html}46.7%, +25.7%\]
                 Coral                                  71        1.41 +1.5% \[+0.5%, +2.5%\]                                         $-$`<!-- -->`{=html}6.1% \[$-$`<!-- -->`{=html}24.1%, +11.3%\]
                 Betfred                                30        3.45 $-$`<!-- -->`{=html}1.5% \[$-$`<!-- -->`{=html}4.2%, +1.4%\]   +11.8% \[$-$`<!-- -->`{=html}30.8%, +70.9%\]
                 William Hill                           21        2.69 +1.5% \[$-$`<!-- -->`{=html}0.6%, +3.9%\]                      $-$`<!-- -->`{=html}37.8% \[$-$`<!-- -->`{=html}73.8%, $-$`<!-- -->`{=html}3.1%\]
  Benchmark      Betfair Exchange closing              159        1.92 +0.0% \[$-$`<!-- -->`{=html}0.9%, +0.8%\]                      +11.7% \[$-$`<!-- -->`{=html}0.5%, +25.4%\]
                 Market-average closing                 31        1.63 +0.9% \[+0.1%, +1.8%\]                                         $-$`<!-- -->`{=html}3.2% \[$-$`<!-- -->`{=html}23.7%, +30.0%\]
                 Pinnacle closing                    1,183        2.69 +1.4% \[+0.9%, +1.8%\]                                         +0.8% \[$-$`<!-- -->`{=html}5.2%, +7.0%\]
  Odds band      1.00-1.49                             451        1.32 +0.3% \[$-$`<!-- -->`{=html}0.1%, +0.7%\]                      +4.1% \[$-$`<!-- -->`{=html}1.8%, +9.5%\]
                 1.50-1.99                             313        1.68 +1.0% \[+0.3%, +1.7%\]                                         $-$`<!-- -->`{=html}1.2% \[$-$`<!-- -->`{=html}11.0%, +8.9%\]
                 2.00-2.99                             121        2.43 +0.3% \[$-$`<!-- -->`{=html}1.1%, +1.8%\]                      $-$`<!-- -->`{=html}3.9% \[$-$`<!-- -->`{=html}24.8%, +17.1%\]
                 3.00-4.99                             409        3.69 +2.5% \[+1.7%, +3.3%\]                                         +8.9% \[$-$`<!-- -->`{=html}4.3%, +22.7%\]
                 5.00+                                  79        7.71 +1.7% \[$-$`<!-- -->`{=html}0.9%, +4.6%\]                      $-$`<!-- -->`{=html}23.8% \[$-$`<!-- -->`{=html}67.6%, +29.3%\]
  Claimed edge   0-1%                                  919        2.29 +0.5% \[+0.0%, +0.9%\]                                         +3.8% \[$-$`<!-- -->`{=html}3.0%, +10.3%\]
                 1-2%                                  327        2.77 +2.5% \[+1.8%, +3.4%\]                                         +0.5% \[$-$`<!-- -->`{=html}10.1%, +11.9%\]
                 2-5%                                  118        3.79 +2.6% \[+1.1%, +4.0%\]                                         $-$`<!-- -->`{=html}4.4% \[$-$`<!-- -->`{=html}31.0%, +21.8%\]
  League         Germany 1                             201        2.58 +1.1% \[+0.0%, +2.0%\]                                         $-$`<!-- -->`{=html}7.2% \[$-$`<!-- -->`{=html}22.4%, +9.3%\]
                 England 1                             155        2.57 +0.8% \[$-$`<!-- -->`{=html}0.1%, +1.7%\]                      +9.8% \[$-$`<!-- -->`{=html}9.6%, +31.0%\]
                 England 2                             125        2.84 +2.2% \[+1.1%, +3.4%\]                                         +11.0% \[$-$`<!-- -->`{=html}14.4%, +36.5%\]
                 France 1                              209        2.37 +1.5% \[+0.5%, +2.4%\]                                         +0.6% \[$-$`<!-- -->`{=html}13.9%, +14.5%\]
                 Italy 1                               266        2.67 +1.3% \[+0.5%, +2.1%\]                                         +1.6% \[$-$`<!-- -->`{=html}11.8%, +16.5%\]
                 Netherlands 1                          93        2.48 +0.8% \[$-$`<!-- -->`{=html}1.0%, +2.9%\]                      +11.7% \[$-$`<!-- -->`{=html}13.9%, +44.1%\]
                 Portugal 1                             76        2.04 +0.1% \[$-$`<!-- -->`{=html}1.8%, +1.8%\]                      +10.6% \[$-$`<!-- -->`{=html}13.8%, +37.1%\]
                 Spain 1                               248        2.72 +1.1% \[+0.1%, +2.1%\]                                         $-$`<!-- -->`{=html}4.7% \[$-$`<!-- -->`{=html}17.1%, +7.8%\]
  Subset         excluding claimed edge 5%+          1,364        2.53 +1.2% \[+0.7%, +1.6%\]                                         +2.3% \[$-$`<!-- -->`{=html}3.1%, +7.7%\]
                 excluding 1xBet                       547        2.70 +0.3% \[$-$`<!-- -->`{=html}0.4%, +1.0%\]                      +3.6% \[$-$`<!-- -->`{=html}6.6%, +13.4%\]
                 1xBet only                            826        2.49 +1.8% \[+1.3%, +2.2%\]                                         +0.9% \[$-$`<!-- -->`{=html}6.8%, +8.2%\]
                 2024/25 excluding 1xBet               206        3.71 $-$`<!-- -->`{=html}0.1% \[$-$`<!-- -->`{=html}1.6%, +1.5%\]   $-$`<!-- -->`{=html}0.8% \[$-$`<!-- -->`{=html}18.5%, +18.3%\]
                 Pinnacle benchmark, 2025/26           151        2.36 +1.0% \[$-$`<!-- -->`{=html}0.2%, +2.2%\]                      +2.6% \[$-$`<!-- -->`{=html}15.8%, +24.0%\]
                 non-Pinnacle benchmark, 2025/26       190        1.87 +0.1% \[$-$`<!-- -->`{=html}0.6%, +0.9%\]                      +9.3% \[$-$`<!-- -->`{=html}2.0%, +20.6%\]

  : EXPLORATORY (post hoc): breakdown of the pre-registered test-3 bets on the holdout. No test here was pre-registered and no multiplicity correction is applied; CIs are matchweek-cluster bootstrap and describe uncertainty only. Groups with fewer than 20 bets are omitted. Claimed edge = consensus probability $\times$ price $-$ 1 at selection.
:::

<figure id="fig:test3" data-latex-placement="t">
<img src="figures/fig_test3.png" />
<figcaption>Exploratory: test-3 fair CLV on the holdout with 95% cluster-bootstrap intervals, by bookmaker (development values in blue where the bookmaker existed in development; 1xBet, BetMGM and Betfair Sportsbook did not), by season and by quarter. Pinnacle closing prices stop in January 2026.</figcaption>
</figure>

**CLV distributions and placebos.** Figure [8](#fig:clv_dist){reference-type="ref" reference="fig:clv_dist"} compares per-bet CLV distributions. For C-SOFT the whole distribution, not just its tail, is shifted to the right of the random-outcome placebo. For H-DISAGREE it is centred below zero.

<figure id="fig:clv_dist" data-latex-placement="t">
<img src="figures/fig_clv_dist.png" />
<figcaption>Per-bet fair CLV (clipped to <span class="math inline">±0.3</span>) for each strategy in development and in the holdout, and for a development placebo that bets a random outcome of the same matches at the same price source.</figcaption>
</figure>

**Power: what this study could and could not detect.** Table [12](#tab:power){reference-type="ref" reference="tab:power"} and Figure [9](#fig:power){reference-type="ref" reference="fig:power"} give the minimum detectable effects (80% power) implied by the realised holdout standard errors.

- **Test 1** could detect an encompassing weight of about 0.32.

- **Tests 2 and 3** could detect CLV of 1.2% and 0.53% respectively.

- **ROI** is another matter: the minimum detectable ROI was 13.2% for test 2 and 7.2% for test 3.

Figure [10](#fig:bets_needed){reference-type="ref" reference="fig:bets_needed"} generalises the point. At odds of 2.6, detecting a true 1% edge through profit needs about 99,286 independent bets. Through CLV it needs about 321, roughly 310 times fewer. A study powered on ROI for edges of the size that plausibly exist is not feasible with a few seasons of data.

::: {#tab:power}
  Test                    Statistic           MDE, one-sided $\alpha=0.05$   MDE, $\alpha=0.05/3$
  ----------------------- ----------------- ------------------------------ ----------------------
  1 (model information)   weight $b$                                  0.32                   0.39
  2 (H-DISAGREE)          fair CLV                                   1.22%                  1.46%
  2 (H-DISAGREE)          ROI (secondary)                            13.2%                  15.8%
  3 (C-SOFT)              fair CLV                                   0.53%                  0.64%
  3 (C-SOFT)              ROI (secondary)                             7.2%                   8.5%

  : Minimum detectable effects (80% power) given the realised holdout standard errors.
:::

<figure id="fig:power" data-latex-placement="t">
<img src="figures/fig_power.png" />
<figcaption>Power of the three pre-registered tests as a function of the true effect, given the realised holdout standard errors (solid: one-sided <span class="math inline"><em>α</em> = 0.05</span>; dashed: Holm’s first step, <span class="math inline"><em>α</em>/3</span>). The vertical line marks the test-3 estimate.</figcaption>
</figure>

<figure id="fig:bets_needed" data-latex-placement="t">
<img src="figures/fig_bets_needed.png" style="width:60.0%" />
<figcaption>Independent bets needed for 80% power (one-sided <span class="math inline"><em>α</em> = 0.05</span>) to detect a true edge: through flat-stake profit at various odds, and through CLV using the holdout per-bet CLV standard deviation of test 3 (0.072).</figcaption>
</figure>

# Why the results came out this way {#sec:theory}

## Why public-data models cannot beat a calibrated closing line {#sec:theory-info}

Let $Y\in\{H,D,A\}$ be the outcome and let $\mathcal F_{\mathrm{pub}}$ be the information in public match data: results, goals, shots and ratings. Let $\mathcal F_{\mathrm{close}}$ be the information reflected in closing prices. The closing line additionally reflects team news, confirmed line-ups, injuries, weather, motivation and the positions of informed bettors. Market makers who accept large stakes, such as Pinnacle and the exchanges, move their prices in response to that money (Glosten and Milgrom 1985; Levitt 2004). Two assumptions are natural.

- *Information ordering:* $\mathcal F_{\mathrm{pub}}\subseteq\mathcal F_{\mathrm{close}}$. Everything in our data was public before the match and is cheap to process.

- *Calibration:* the devigged closing probabilities satisfy $m=P(Y\mid\mathcal F_{\mathrm{close}})$.

::: {#prop:info .proposition}
**Proposition 1**. *Under (A1)--(A2), any forecast $q$ that is $\mathcal F_{\mathrm{pub}}$-measurable satisfies $$\mathbb E\bigl[-\log q_Y\bigr]-\mathbb E\bigl[-\log m_Y\bigr]=\mathbb E\bigl[\mathrm{KL}(m\,\|\,q)\bigr]\;\ge 0,$$ with equality only if $q=m$ almost surely. In the log-pool (3), the population weight on $q$ is $b=0$.*
:::

::: proof
*Proof.* Conditioning on $\mathcal F_{\mathrm{close}}$ (to which $q$ is measurable, by A1) and using A2, $\mathbb E[-\log q_Y+\log m_Y\mid\mathcal F_{\mathrm{close}}]=\sum_k m_k\log(m_k/q_k)=\mathrm{KL}(m\|q)\ge0$. Taking expectations gives the first claim. For the second, the likelihood of the pooled model in (3) is maximised in population at the true conditional law. Since $P(Y\mid m,q)=P(Y\mid m)=m$ by A1--A2, this is attained at $a=1$, $b=0$ and $c=0$. ◻
:::

Two caveats apply. Proposition [1](#prop:info){reference-type="ref" reference="prop:info"} concerns population quantities. In finite samples, or if the devig recovers $m$ only approximately, the estimated $b$ can differ from zero even when (A1)--(A2) hold. This is why we test $b$ against an interval rather than a point.

The proposition is the forecasting analogue of the efficient-markets hypothesis in its semi-strong form (Fama 1970). Prices aggregate dispersed information (Hayek 1945; Wolfers and Zitzewitz 2004), so a forecaster with strictly less information cannot win on a proper scoring rule. The empirical content lies in (A2). If the closing line were mis-calibrated in a way that public data could detect, $b$ would be positive. We find $b<0$ in development and in the holdout, with confidence intervals ruling out $b\ge 0.25$. A negative population $b$ would mean the market slightly *over*-reacts to rating-type information. That is plausible if recreational money follows recent form, though our intervals cannot distinguish a small negative $b$ from zero with confidence.

Grossman and Stiglitz (1980) explain why (A2) can hold only approximately. If prices were perfectly informative, nobody would pay to gather information. In equilibrium the residual inefficiency is bounded by the cost of acquiring and trading on information. In fixed-odds betting that cost includes the bookmaker margin, a few percent per bet. A public-data model competes against informed traders who already paid that cost. The gap we measure (+0.0158 nats per match) means the public model forgoes a large amount of information, not a small one.

## A simple model of soft-bookmaker deviations {#sec:theory-soft}

Why should a soft bookmaker ever offer a price *better* than the fair consensus? Let $p$ be the true probability of an outcome, which the consensus estimates well. Bookmaker $j$ quotes $$\begin{equation}
o_j = \frac{1}{(p+\varepsilon_j)(1+\mu_j)},
\end{equation}$$ where $\mu_j>0$ is its margin and $\varepsilon_j$ is a pricing deviation. The deviation can arise from:

- *latency*: the book updates after the market has moved;

- *risk management*: shading prices to balance liabilities or to exploit predictable customer biases (Levitt 2004; Whelan 2024);

- *promotional pricing*: boosted odds;

- *customer base*: a book serving different markets may price for a different clientele.

The expected one-unit return of backing at book $j$ is $$\begin{equation}
\mathbb E[o_jY]-1=\frac{p}{(p+\varepsilon_j)(1+\mu_j)}-1\;\approx\;-\mu_j-\frac{\varepsilon_j}{p}\quad(\text{small }\mu_j,\varepsilon_j/p),
\end{equation}$$ which is positive only when $-\varepsilon_j/p>\mu_j$, that is, when the book under-prices the outcome by more than its margin. A bettor choosing the best of $J$ books captures the extreme of $-\varepsilon_j/p-\mu_j$. If relative errors are roughly independent with standard deviation $s$, the maximum of $J$ draws is about $s\sqrt{2\log J}$ (Feller 1968), so $$\begin{equation}
\mathbb E\Bigl[\max_j\bigl(\mathbb E[o_jY]-1\bigr)\Bigr]\;\approx\; s\sqrt{2\log J}-\bar\mu. \qquad\text{(5)}
\end{equation}$$ Positive value at the best price therefore needs price dispersion that is large relative to the margin. That is the regime the consensus-deviation rule selects. Three consequences follow, and the data match each.

1.  **Small effects.** With soft-book margins of several percent, (5) is positive only on the minority of matches with unusually large $|\varepsilon_j|$, and the surplus is of the order of a percent. That matches test 3's +1.19%.

2.  **Short lives.** Latency errors decay as books update. A deviation visible in a snapshot may last minutes, which is why timestamps matter (Section [8](#sec:limitations){reference-type="ref" reference="sec:limitations"}).

3.  **Concentration.** The surplus comes from the books with the largest $s_j$ relative to $\mu_j$. In the holdout that was 1xBet, whose selected prices supplied most of the CLV.

Finally, a book with persistent negative $\varepsilon_j$ for informed customers loses money to them. It can raise $\mu_j$, correct its prices, or limit those customers. The reported regulatory evidence (Covers.com 2025) and the experience of Kaunitz et al. (2017) suggest the third response is common.

## CLV and expected return {#sec:theory-clv}

::: {#prop:clv .proposition}
**Proposition 2**. *Let a bet on outcome $k$ be placed at price $o$, with the decision based on information $\mathcal G\subseteq\mathcal F_{\mathrm{close}}$. If the closing line is conditionally calibrated, $P(Y=k\mid\mathcal F_{\mathrm{close}})=p^{\mathrm{close}}_k$, then $\mathbb E[oY_k-1\mid\mathcal F_{\mathrm{close}}]=o\,p^{\mathrm{close}}_k-1=\mathrm{CLV}$. Averaged over any rule whose bets are $\mathcal F_{\mathrm{close}}$-measurable, expected ROI equals expected CLV.*
:::

::: proof
*Proof.* $o$ and the selection event are $\mathcal F_{\mathrm{close}}$-measurable, so $\mathbb E[oY_k\mid\mathcal F_{\mathrm{close}}]=o\,P(Y=k\mid\mathcal F_{\mathrm{close}})$. Iterated expectations give the unconditional statement. ◻
:::

The proposition explains why CLV is a better measure than ROI. It removes the outcome noise $o(Y_k-p^{\mathrm{close}}_k)$, which has mean zero but a large variance (Section [6.4](#sec:theory-roi){reference-type="ref" reference="sec:theory-roi"}). It also shows that CLV is an expectation *under a model*, and it is exactly right only under four conditions:

1.  **Conditional calibration.** The closing line must be calibrated on every subset a strategy can select, not just on average. This is stronger than aggregate calibration, and a selection rule can find exactly the subsets where it fails.

2.  **The right devig.** The devig must recover $p^{\mathrm{close}}$. Power and Shin differ most for longshots (Table [3](#tab:margin){reference-type="ref" reference="tab:margin"}).

3.  **A sharp benchmark.** After the Pinnacle gap, a noisier benchmark adds noise to CLV. If the benchmark's errors are correlated with the selection, it also adds bias.

4.  **Executable prices.** The prices must be obtainable at the stake assumed, with no limits or cancellations.

Section [6.4](#sec:theory-roi){reference-type="ref" reference="sec:theory-roi"} gives evidence that (i) may fail for test 2. Section [6.6](#sec:theory-fragile){reference-type="ref" reference="sec:theory-fragile"} gives evidence that (iii) matters for test 3.

## Why ROI is so noisy, and test 2's ROI with negative CLV {#sec:theory-roi}

For a one-unit bet at odds $o$ with win probability $p$, $R=oY-1$ has $$\begin{equation}
\mathbb E[R]=op-1,\qquad \operatorname{Var}(R)=o^2p(1-p)\;\approx\;o-1\ \ \text{when }p\approx1/o.
\end{equation}$$ For $n$ independent bets, $\mathrm{SD}(\widehat{\mathrm{ROI}})=\sqrt{\overline{o^2p(1-p)}/n}$. At even-money odds of 2.0, 1,000 bets give an ROI standard deviation of 3.2%. A 95% interval from 350 bets is $\pm$`<!-- -->`{=html}10.5%. For a strategy with a true edge of about 1%, a season's ROI is almost pure noise. By contrast CLV, as a per-bet expectation, has a per-bet standard deviation of only 0.072 for test 3. That is why far fewer bets are needed to detect an edge through CLV (Figure [10](#fig:bets_needed){reference-type="ref" reference="fig:bets_needed"}).

**Is test 2 consistent with no edge?** Table [13](#tab:theory){reference-type="ref" reference="tab:theory"} applies this to the strategies carried to the holdout. If the closing line is right, test 2's expected ROI equals its CLV, $-$`<!-- -->`{=html}3.1%. The realised ROI was +7.2%. With a per-bet standard deviation of 1.06 units and 352 bets, the standard error of ROI is 5.7% assuming independence. The cluster-robust statistic for realised minus expected return is $z=+1.92$ (two-sided $p=0.059$).

- **The holdout alone** is not inconsistent with zero edge at the 5% level. Test 2 won 54.0% of its bets against a mean closing probability of 50.1% ($z=+1.54$).

- **Development showed the same sign more strongly**: realised minus expected $z=+2.97$ ($p=0.003$), with wins exceeding the closing-implied number by $z=+2.98$.

Two readings are possible.

- **Selection on luck.** H-DISAGREE was chosen *because* its development ROI looked good. Its development $z$ is therefore biased upwards, by the same winner's-curse logic that the Reality Check corrects for. On this reading the holdout's $z=+1.92$ is the only clean evidence, and it is weak.

- **A failure of condition (i).** Outcomes that the market rates far above a ratings model may be teams whose strength has changed for reasons the market has seen but has not fully priced. This is a subset on which the power-devigged closing line under-states the win probability, a residual favourite--longshot or under-reaction effect (Moskowitz 2021; Whelan 2024).

We did not pre-register this question, so the holdout cannot settle it. It is a well-defined hypothesis for new data: on H-DISAGREE selections, realised wins exceed closing-implied wins. If true, it would show that CLV can understate the value of some bets, and that "beat the closing line" is a model-based criterion with its own blind spots. For test 3, by contrast, realised ROI and CLV agree ($z=+0.29$), so CLV gives a coherent account of those bets.

::: {#tab:theory}
  Bet set                   $n$     ROI                        CLV     $z_{\mathrm{ROI-CLV}}$     $p$    Wins   $\bar p^{\mathrm{close}}$   $z_{\mathrm{wins}}$   $f^*$
  --------------------- ------- ------- -------------------------- -------------------------- ------- ------- --------------------------- --------------------- -------
  H-DISAGREE, dev.        2,507   +4.4%   $-$`<!-- -->`{=html}1.6%                      +2.97   0.003   54.4%                       51.5%                 +2.98   0.00%
  H-DISAGREE, holdout       352   +7.2%   $-$`<!-- -->`{=html}3.1%                      +1.92   0.059   54.0%                       50.1%                 +1.54   0.00%
  C-SOFT, dev.            1,922   +0.2%                      +1.5%   $-$`<!-- -->`{=html}0.36   0.719   43.4%                       43.0%                 +0.41   0.50%
  C-SOFT, holdout         1,373   +2.0%                      +1.2%                      +0.29   0.773   52.7%                       51.8%                 +0.69   0.75%

  : Is realised ROI consistent with the closing line? If the power-devigged closing probability $p^{\mathrm{close}}$ is the true win probability, expected ROI equals mean fair CLV. $z_{\mathrm{ROI-CLV}}$: cluster-robust $t$ of realised minus expected return (two-sided $p$). Wins: realised win rate; $\bar p^{\mathrm{close}}$: mean closing probability; $z_{\mathrm{wins}}$: realised minus expected wins over the binomial SD. Kelly $f^*$: growth-optimal flat fraction if the closing line is right (0 when CLV $<0$). Post hoc.
:::

## Gambler's ruin and the Kelly criterion {#sec:theory-ruin}

Measure the bankroll in units of the flat stake: $k=B/s$. A sequence of bets with per-unit mean $\mu$ and variance $\sigma^2$ is approximately a Brownian motion with drift, and the probability of *ever* being ruined is $$\begin{equation}
P_{\mathrm{ruin}}\approx\exp\!\bigl(-2\mu k/\sigma^2\bigr)\quad(\mu>0),\qquad P_{\mathrm{ruin}}=1\quad(\mu\le0),\qquad\text{(6)}
\end{equation}$$ the diffusion limit of the classical gambler's-ruin problem (Feller 1968). For test 3, take $\mu$ = CLV = +1.19% and $\sigma^2=1.60$:

- with \$5 stakes on \$30 ($k=6$), $P_{\mathrm{ruin}}\approx91\%$;

- with 1% stakes ($k=100$), $P_{\mathrm{ruin}}\approx23\%{}$ over an infinite horizon, and much less over two seasons (Table [10](#tab:bankroll){reference-type="ref" reference="tab:bankroll"}).

For any strategy with $\mu\le0$, ruin is certain eventually, at any stake.

The Kelly (1956) criterion chooses the stake fraction $f$ that maximises expected log growth, $g(f)=\mathbb E\log(1+fR)\approx f\mu-\tfrac12 f^2\sigma^2$. This gives $f^*\approx\mu/\sigma^2$, and $g(f)<0$ for $f>2f^*$. Using the holdout test-3 bets under the closing-line-right model, we get $f^*\approx0.74\%$ (exact numerical maximum: 0.75%; development bets: 0.50%). The expected growth per bet is:

- +0.40$\times10^{-4}$ at a 1% stake;

- $-$`<!-- -->`{=html}0.72$\times10^{-4}$ at 2%, which is already past $2f^*$;

- $-$`<!-- -->`{=html}1.67% at 16.7% (the \$5 stake).

Figure [11](#fig:kelly){reference-type="ref" reference="fig:kelly"} plots these curves. Even if the edge were certain, a \$5 stake is about 22 times Kelly and has strongly negative growth. With the edge estimated rather than known, Baker and McHale (2013) show that the stake should be shrunk below $f^*$. The 1% stake used here is already 1.3 times $f^*$, so a fraction of it would be the prudent choice.

<figure id="fig:kelly" data-latex-placement="t">
<img src="figures/fig_kelly.png" style="width:62.0%" />
<figcaption>Expected log growth per bet as a function of the flat stake fraction, if the closing line is right (<span class="math inline"><em>p</em><sup>close</sup></span> = true probability). It is positive only up to about twice the Kelly fraction, and negative everywhere for H-DISAGREE.</figcaption>
</figure>

## Is the surviving edge structural or temporary? {#sec:theory-fragile}

The model of Section [6.2](#sec:theory-soft){reference-type="ref" reference="sec:theory-soft"} predicts that consensus-deviation value comes from books whose price errors are large relative to their margins, and that it lasts only until those books correct or restrict. The exploratory results fit that description more than a structural anomaly.

- **Concentration.** One bookmaker that was not in the development data supplied 90% of the summed holdout CLV. Without it the CLV is +0.3%. Its value appears even at small claimed edges, which suggests a systematic pricing difference (for example, earlier price moves) rather than occasional errors.

- **Season.** CLV fell from +1.4% to +0.5% between seasons. This coincides with 1xBet dropping out of the source; without 1xBet, 2024/25 shows no value either ($-$`<!-- -->`{=html}0.1%).

- **Benchmark dependence.** CLV against exchange closing prices is about zero (+0.0%). Those bets all fall in 2025/26 (mostly after the January gap), when 1xBet is absent.

Taken together, the three caveats reduce largely to one observation. One bookmaker's pre-closing prices in one season beat the Pinnacle close, and the prices of the other soft bookmakers did not. Two readings remain.

- That bookmaker's quotes genuinely anticipated the closing line, and any bettor with access could have captured the value while the quotes lasted.

- Its quotes in the source were captured later than the other books' pre-closing quotes, which would give them an information advantage no bettor actually had.

Without timestamps we cannot tell these apart. Either way, the evidence supports a venue-specific (and possibly data-specific) pricing anomaly rather than a durable property of football betting markets.

# Discussion {#sec:discussion}

## What the evidence says

The main result is negative and, for the question we set out to answer, decisive. With free public data and standard models, we found no information beyond the closing market, in twelve development seasons or in two unseen seasons. The development search of 162 variants produced no profitable strategy after correction. One qualification concerns test 2. Its FAILURE is a statement about closing-line value. Its realised returns were above what the closing line implies, in development and again in the holdout (Section [6.4](#sec:theory-roi){reference-type="ref" reference="sec:theory-roi"}). We regard this as luck plus selection until a fresh test says otherwise, but the verdict itself does not exclude a small edge that CLV fails to see. One of the strategies that looked best on profit in development (H-DISAGREE) had negative closing-line value there and again on the holdout. Readers who judge strategies by backtested ROI should take note: the most attractive development ROIs among model-based rules came from rules whose bets were systematically worse than the closing price.

The one positive confirmatory result, test 3, is a statement about *prices*, not *predictions*. It says that the best soft-bookmaker price, chosen when it deviates favourably from the margin-free consensus, tends to beat the sharp closing line by about a percent. The literature on bookmaker price dispersion predicts exactly this effect (Kaunitz et al. 2017; Angelini and De Angelis 2019). Our contribution is to confirm it under pre-registration, with a frozen pipeline and a single-use holdout. We also show how fragile it is. It comes from one bookmaker that is quoted in the data in only one of the two holdout seasons, and the other soft bookmakers' selected prices have no closing-line value.

## Comparison with the literature

- **Models versus the market.** Our results *agree* with the conclusion of Hvattum and Arntzen (2010), Forrest et al. (2005), Štrumbelj and Šikonja (2010) and Wunderlich and Memmert (2018) that odds are better forecasts than result-based models. The encompassing test sharpens this to "no residual information" in the sense of Proposition [1](#prop:info){reference-type="ref" reference="prop:info"}.

- **Earlier profits.** Our results *contrast* with the profitable model-based strategies of Dixon and Coles (1997), Dixon and Pope (2004), Koopman and Lit (2015) and Constantinou and Fenton (2013). The likely reasons are the benchmark (sharp closing odds versus average or single soft-bookmaker odds), the period (lower margins and better pricing today, as Forrest et al. (2005) anticipated) and the absence of a selection correction in some earlier work.

- **Consensus deviation.** Our results *partially replicate* Kaunitz et al. (2017). The direction of the effect survives a strict test, but profit is not demonstrated, and an important part of their apparent edge at maximum odds reflects outlier quotes.

- **Decorrelation.** Consistent with Hubáček et al. (2019) and Hubáček and Šı́r (2023), only information orthogonal to the market could matter, and our public-data models have none.

- **Methodology.** The strategy search behaves as the finance data-snooping literature predicts (White 2000; Sullivan et al. 1999; Bailey et al. 2017; Harvey et al. 2016). The best of many variants looks good in sample and is consistent with luck once the search is accounted for.

## Practical implications

Using the test-3 signal would require several things, none of which our data supply.

**Live, timestamped odds from many bookmakers.** The signal exists in snapshots of unknown age. Acting on it means polling a dozen or more soft bookmakers continuously and betting within minutes. Commercial odds feeds that do this usually charge, and free tiers have tight request limits. Without timestamps we cannot say what fraction of the deviations could actually have been taken.

**Legality and the specific bookmaker.** 60% of the holdout signal came from 1xBet, a bookmaker not licensed in many jurisdictions. Without it the evidence is weak (+0.3%, Section [5.7](#sec:res-explore){reference-type="ref" reference="sec:res-explore"}). Anyone considering this must check the law where they live. We give no advice to bet with any operator.

**Account restrictions.** Consistently beating the closing line at soft bookmakers is exactly the profile that gets accounts limited (Kaunitz et al. 2017; Covers.com 2025). Any edge lasts only as long as the accounts do. A strategy whose value depends on soft-book errors is self-limiting.

**Minimum stakes and bankroll size.** With a \$30 bankroll, 1% stakes are \$0.30. That is near or below many bookmakers' minimum bet, and \$5 stakes go bust under any strategy we tested (Table [10](#tab:bankroll){reference-type="ref" reference="tab:bankroll"}). At a CLV of about +1.19% and the holdout's average of 686 bets per season, expected profit is about 8.1 stakes per season, with a standard deviation of about 33 stakes. Meaningful income would need a bankroll in the thousands, staked at or below the Kelly fraction (0.75%), and would still include losing seasons.

**Monitoring.** The edge disappeared from the data when the bookmaker that carried it stopped being quoted. Any live use should begin with paper trading on timestamped prices and should track CLV, not profit, against a pre-declared stopping rule.

## Lessons for forecasting and betting research

1.  **Benchmark against sharp closing prices.** Use a margin-removal method that handles the favourite--longshot bias. Beating average or single soft-bookmaker odds is a much weaker claim.

2.  **Use an encompassing test.** Ask whether the model adds information to the market, not just whether it is accurate.

3.  **Evaluate strategies by CLV, and audit CLV's own assumptions.** Test 2 shows that a selection rule can find subsets where the closing line may be conditionally mis-calibrated.

4.  **Count everything that was tried.** Correct the search with RC/SPA, and confirm on a single-use holdout with a pre-registered, hash-frozen pipeline. The cost is small and the credibility gain is large.

# Limitations {#sec:limitations}

1.  **Untimed prices.** Pre-closing prices are snapshots of unknown age, and we do not know whether a recorded price was available, for how long, or at what stake. CLV computed from such snapshots is an upper bound on what a live bettor could have captured. This is the most important practical limitation of test 3.

2.  **The Pinnacle gap and benchmark changes.**

    - From January 2026 the holdout benchmark switches from Pinnacle to Betfair Exchange or the market average.

    - The three sources were equally sharp on common matches for test 1, but test 3's CLV differs sharply between them.

    - The benchmark switch coincides with the second half of 2025/26, so time and benchmark are confounded.

    - Exchange prices are devigged as quoted. With lay-side spreads unobserved, the exchange benchmark may be noisier.

3.  **A changing bookmaker set.** The set of soft bookmakers differs between development and holdout. Test 3 is a *rule* that adapts to whichever books exist, which is how a bettor would use it, but its development estimate describes a different mix of books. Its holdout success rests mostly on a bookmaker that did not exist in the development data.

4.  **The amendment.** Test 3 was added by an amendment after development results were known. It was committed before the holdout was unlocked, and it tightened the Holm thresholds for the other tests. Even so, a stricter design would have fixed the full family before any consensus-deviation analysis. The original pre-specified rule would have excluded test 3.

5.  **Exploratory findings are post hoc.** The bookmaker concentration, the season difference, the benchmark dependence and the ROI--CLV discrepancy of test 2 were found after the confirmatory run. They suggest hypotheses for new data and should not be read as tests. We deliberately did not re-open the holdout database for further analyses (for example margin-method sensitivity or a holdout placebo). Those checks are therefore available only on development data.

6.  **Scope.**

    - Eight European leagues, two markets (1X2 and over/under 2.5) and public match statistics.

    - No player-level data, expected goals (not available historically in our source), line-ups or in-play markets.

    - Asian handicap markets, which are often sharper and lower-margin, were not studied.

    A model using line-ups or player availability is the natural candidate for adding information. That information is available only shortly before kick-off and is exactly what the closing line already reflects.

7.  **Power.** The holdout could detect CLV effects of about a percent and model information of moderate size. It could not detect ROI effects smaller than 7.2%. Absence of significant profit is therefore weak evidence of absence of profit; the CLV results carry the inferential weight.

8.  **Dependence and inference.** Standard errors cluster by ISO week. Some dependence across weeks (for example, team-level persistence of pricing errors) may remain. The stationary bootstrap in the RC/SPA tests partly addresses this.

9.  **Single investigator, single repository.** The study was designed, run and written by one team, with an AI coding assistant. Independent replication from the published repository is the appropriate next check.

# Conclusion {#sec:conclusion}

Can free data beat the football betting market? For forecasting, no. Public-data models, from Elo to gradient boosting, are clearly less accurate than the closing odds and add no information to them. This was established on twelve development seasons and confirmed by a pre-registered test on two unseen seasons. For betting, the only signal to survive a strict, single-use holdout is a price-dispersion effect. Taking soft bookmakers' prices when they deviate favourably from the margin-free consensus beat the sharp closing line by about one percent. That signal comes from one bookmaker that is quoted in the data only in 2024/25. The other bookmakers' selected prices showed no such value, so the development signal, which came from a different set of bookmakers, did not replicate. The signal may also be a data-recording artifact. If that bookmaker's "pre-closing" quotes were captured later than the others', they would carry information no bettor had at the time. Without timestamps we cannot rule this out. The signal did not produce statistically detectable profit. Small bankrolls with large stakes go bust whatever the edge. Growth-optimal stakes for an edge of this size are under one percent of the bankroll.

Methodologically, the study shows that the standard tools of empirical finance (counting every variant, Reality Check and SPA, and pre-registered, hash-frozen, single-use holdouts) are cheap to apply to sports forecasting and change the conclusions that backtests would otherwise suggest. The natural next steps are to collect timestamped multi-bookmaker prices and to test the two exploratory hypotheses raised here on 2026/27 data, which no part of this study has touched:

- whether soft-book consensus deviations survive at executable prices;

- whether outcomes that the market rates far above rating models win more often than the closing line implies.

# Reproducibility statement {#sec:repro .unnumbered}

**Repository structure.**

- `edgelab/`: the Python package (data ingestion and validation, margin removal, models, evaluation, backtester, multiple-testing statistics, and the holdout gate in `edgelab/data/access.py`);

- `research/phase3/` and `research/phase4/`: the analysis scripts, with outputs in their `results/` folders;

- `docs/PREREGISTRATION.md`: the pre-registration;

- `research/holdout_access.log`: the holdout access log;

- `paper/`: this paper. `paper/scripts/` generates every number (`generated/numbers.tex`), table and figure from the committed result files, and `check_numbers.py` cross-checks them.

**Rerunning.**

1.  `python -m edgelab ingest --fetch` rebuilds the database from Football-Data.co.uk.

2.  The Phase 3 scripts `c1`--`c6` and the Phase 4 scripts `s2`, `s2b` and `s3` reproduce the development results with a fixed seed.

3.  `cd paper/scripts && python run_all.py --with-data --refs` regenerates the paper's derived data, numbers, tables, figures, and the HTML and Markdown versions. It then runs the cross-check, whose report (`paper/generated/check_report.md`) must read "PASS" with zero mismatches and zero hard-coded numerals, and re-verifies the references (`paper/refs_verification.md`).

The LaTeX sources are canonical. The HTML preview numbers equations and tables in its own order, which can differ from the typeset PDF.

**The holdout.** The holdout run itself cannot be repeated by design: the runner refuses a second run.

- **Committed:** its aggregate outputs (test statistics, Monte Carlo summaries, bankroll paths and model predictions).

- **Not distributed:** its two per-bet tables, which contain bookmaker prices (see the Data availability statement).

The relevant commits are:

- `5c56de1`: frozen code;

- `550ac31`: pre-registration;

- `064f916`: Amendment 1;

- `778f495`: unlock;

- `2b4d8b3`: outputs;

- `80b0cea`: re-lock.

These hashes refer to the author's private archive repository, which keeps the complete commit history and can be made available to reviewers on request. The public repository is a snapshot of the same files with a fresh history.

**Software.** Python 3.12, NumPy, pandas, SciPy and LightGBM.

# Data availability statement {#data-availability-statement .unnumbered}

All match results and bookmaker odds come from Football-Data.co.uk (Football-Data.co.uk 2026).

**Terms of use.** The site's terms allow use by private individuals for league match prediction only. They exclude commercial use and grant no redistribution rights. We therefore distribute no data from the source:

- neither the raw files nor the database built from them;

- none of our per-bet tables, which contain individual bookmaker prices. These are the two tables written by the holdout run and the development rehearsal table.

The repository contains only code and derived aggregate results (scores, test statistics, confidence intervals, counts and simulation summaries).

**Regenerating the data.**

1.  From the repository root, `python -m edgelab ingest --fetch` downloads the source files with a one-second delay between requests. It rebuilds the database and records each file's SHA-256 hash.

2.  `research/phase4/rebuild_bet_tables.py` regenerates the per-bet tables with exactly the frozen code path of the holdout runner. It compares their SHA-256 hashes with the values published in `research/phase4/results/holdout/BET_TABLES_SHA256.txt`. With `--dry-run` it rebuilds the development rehearsal table without touching the holdout; we verified that this reproduces the original table byte for byte.

3.  Rebuilding the holdout tables requires setting the pre-registered unlock in a local copy (the unlock procedure at the end of Appendix C). Every access is logged.

4.  The paper's figures and exploratory breakdowns that use per-bet holdout data are then regenerated by `run_all.py --with-data`.

**A caveat on file versions.** Football-Data.co.uk occasionally revises its files. A rebuilt table that differs from the published hash should be compared row by row before drawing conclusions.

# Acknowledgements and disclosure {#acknowledgements-and-disclosure .unnumbered}

Software development and drafting were assisted by AI tools. The author designed the study, made every analytical decision (including the amendment adding test 3) and takes full responsibility for the content. No real money was wagered. The author has no relationship with any bookmaker. Nothing in this paper is betting advice.

# Appendix A. Derivations {#app:derivations .unnumbered}

**Power devig.** For $B=\sum_k\pi_k>1$ with $\pi_k\in(0,1)$, the function $S(c)=\sum_k\pi_k^c$ is continuous and strictly decreasing in $c$, with $S(1)=B>1$ and $S(c)\to0$ as $c\to\infty$. So a unique $c>1$ solves $S(c)=1$. Since $\pi_k^c/\pi_k=\pi_k^{c-1}$ is smaller for smaller $\pi_k$, longshots lose proportionally more probability than favourites.

**Cluster design effect.** With $G$ matchweek clusters of sizes $n_g$ and bet returns $R_{gi}$, the variance of the mean is $\operatorname{Var}(\bar R)=n^{-2}\sum_g\operatorname{Var}\bigl(\sum_iR_{gi}\bigr)$. Positive within-week correlation (for example, several bets on one match in test 2) inflates it relative to $\sigma^2/n$. All our standard errors use the cluster-robust estimator $n^{-2}\sum_g\bigl(\sum_i(R_{gi}-\bar R)\bigr)^2\cdot G/(G-1)$, with $t_{G-1}$ reference distributions.

**Diffusion approximation to ruin.** Let $W_t$ be the bankroll in stake units, with drift $\mu$ and variance $\sigma^2$ per bet. For Brownian motion with drift started at $k>0$, the function $u(x)=P(\text{hit }0\mid W_0=x)$ solves $\tfrac12\sigma^2u''+\mu u'=0$ with $u(0)=1$ and $u(\infty)=0$. The solution is $u(x)=e^{-2\mu x/\sigma^2}$ for $\mu>0$. For $\mu\le0$ the boundary at infinity cannot be held and $u\equiv1$. The discrete random walk converges to this limit as the stake becomes small relative to the bankroll (Feller 1968). With only six stake units the approximation is rough, which is why we report Monte Carlo figures as well.

**Kelly fraction.** For flat fraction $f$, $g(f)=\mathbb E\log(1+fR)=f\mathbb E R-\tfrac12f^2\mathbb ER^2+O(f^3)$. Maximising gives $f^*\approx\mu/(\sigma^2+\mu^2)\approx\mu/\sigma^2$ and $g(f^*)\approx\mu^2/(2\sigma^2)$. Moreover $g(f)<0$ for $f>2f^*$ to the same order, so over-betting by a factor of two or more turns a positive edge into a negative growth rate. We also maximise $g$ numerically over the empirical bet set (Table [13](#tab:theory){reference-type="ref" reference="tab:theory"}).

**Maximum of $J$ price errors.** If $X_1,\dots,X_J$ are independent $N(0,s^2)$, then $\mathbb E\max_jX_j\le s\sqrt{2\log J}$, with equality asymptotically. Equation (5) applies this to relative price errors. Correlated errors (books copying each other) reduce the effective $J$.

# Appendix B. All development strategy variants {#app:variants .unnumbered}

::: {#tab:variants}
  Variant                                                 Bets                         ROI                   $p$                   Fair CLV                    $p$          ROI Holm $p$           CLV Holm $p$
  --------------------------------------------------- -------- --------------------------- --------------------- -------------------------- ---------------------- --------------------- ----------------------
  Variant                                                 Bets                         ROI                   $p$                   Fair CLV                    $p$          ROI Holm $p$           CLV Holm $p$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`ALL`                 65,127    $-$`<!-- -->`{=html}3.5%   $8.9\times10^{-20}$   $-$`<!-- -->`{=html}3.2%   $1.6\times10^{-253}$   $1.4\times10^{-17}$   $2.0\times10^{-251}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`elo_pi`$|$`0.0`      27,593    $-$`<!-- -->`{=html}5.6%    $2.9\times10^{-8}$   $-$`<!-- -->`{=html}3.4%   $3.6\times10^{-173}$    $4.4\times10^{-6}$   $4.4\times10^{-171}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`elo_pi`$|$`0.02`     23,940    $-$`<!-- -->`{=html}6.0%    $8.2\times10^{-8}$   $-$`<!-- -->`{=html}3.5%   $2.1\times10^{-164}$    $1.2\times10^{-5}$   $2.6\times10^{-162}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`elo_pi`$|$`0.05`     19,125    $-$`<!-- -->`{=html}6.5%    $2.7\times10^{-7}$   $-$`<!-- -->`{=html}3.7%   $2.1\times10^{-146}$    $4.0\times10^{-5}$   $2.5\times10^{-144}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`elo_pi`$|$`0.1`      12,961    $-$`<!-- -->`{=html}7.4%    $6.4\times10^{-6}$   $-$`<!-- -->`{=html}4.0%   $4.8\times10^{-123}$    $8.2\times10^{-4}$   $5.3\times10^{-121}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`dc`$|$`0.0`          28,529    $-$`<!-- -->`{=html}6.3%    $3.9\times10^{-9}$   $-$`<!-- -->`{=html}4.0%   $5.2\times10^{-163}$    $6.1\times10^{-7}$   $6.4\times10^{-161}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`dc`$|$`0.02`         25,153    $-$`<!-- -->`{=html}6.7%    $2.9\times10^{-8}$   $-$`<!-- -->`{=html}4.2%   $4.3\times10^{-156}$    $4.4\times10^{-6}$   $5.1\times10^{-154}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`dc`$|$`0.05`         20,964    $-$`<!-- -->`{=html}6.7%    $8.8\times10^{-7}$   $-$`<!-- -->`{=html}4.4%   $4.1\times10^{-146}$    $1.2\times10^{-4}$   $4.7\times10^{-144}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`dc`$|$`0.1`          15,590    $-$`<!-- -->`{=html}6.3%    $1.8\times10^{-4}$   $-$`<!-- -->`{=html}4.7%   $1.6\times10^{-127}$                 0.020   $1.8\times10^{-125}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`lgbm`$|$`0.0`        26,820    $-$`<!-- -->`{=html}5.0%    $1.3\times10^{-6}$   $-$`<!-- -->`{=html}3.2%   $8.2\times10^{-161}$    $1.7\times10^{-4}$   $9.9\times10^{-159}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`lgbm`$|$`0.02`       23,134    $-$`<!-- -->`{=html}5.7%    $6.5\times10^{-7}$   $-$`<!-- -->`{=html}3.3%   $1.9\times10^{-149}$    $9.3\times10^{-5}$   $2.3\times10^{-147}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`lgbm`$|$`0.05`       18,203    $-$`<!-- -->`{=html}5.9%    $1.2\times10^{-5}$   $-$`<!-- -->`{=html}3.4%   $7.6\times10^{-133}$                 0.001   $8.6\times10^{-131}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`lgbm`$|$`0.1`        12,090    $-$`<!-- -->`{=html}7.2%    $8.1\times10^{-5}$   $-$`<!-- -->`{=html}3.7%   $3.6\times10^{-109}$                 0.010   $3.9\times10^{-107}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`ens`$|$`0.0`         26,604    $-$`<!-- -->`{=html}6.4%    $4.2\times10^{-9}$   $-$`<!-- -->`{=html}3.6%   $6.3\times10^{-159}$    $6.5\times10^{-7}$   $7.6\times10^{-157}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`ens`$|$`0.02`        22,693    $-$`<!-- -->`{=html}6.8%    $2.0\times10^{-8}$   $-$`<!-- -->`{=html}3.8%   $3.7\times10^{-148}$    $3.1\times10^{-6}$   $4.3\times10^{-146}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`ens`$|$`0.05`        17,769    $-$`<!-- -->`{=html}7.0%    $1.1\times10^{-6}$   $-$`<!-- -->`{=html}4.0%   $2.4\times10^{-133}$    $1.5\times10^{-4}$   $2.7\times10^{-131}$
  `C4`$|$`1X2`$|$`pinnacle_pre`$|$`ens`$|$`0.1`         12,142    $-$`<!-- -->`{=html}7.3%    $1.0\times10^{-4}$   $-$`<!-- -->`{=html}4.3%   $2.5\times10^{-116}$                 0.011   $2.7\times10^{-114}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`ALL`                      26,862    $-$`<!-- -->`{=html}5.4%   $7.5\times10^{-22}$   $-$`<!-- -->`{=html}5.6%   $2.3\times10^{-163}$   $1.2\times10^{-19}$   $2.8\times10^{-161}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`elo_pi`$|$`0.0`           10,004    $-$`<!-- -->`{=html}7.9%    $1.8\times10^{-6}$   $-$`<!-- -->`{=html}6.1%   $1.5\times10^{-106}$    $2.4\times10^{-4}$   $1.6\times10^{-104}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`elo_pi`$|$`0.02`           8,564    $-$`<!-- -->`{=html}7.8%    $3.6\times10^{-5}$   $-$`<!-- -->`{=html}6.3%   $1.9\times10^{-103}$                 0.004   $1.9\times10^{-101}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`elo_pi`$|$`0.05`           6,727    $-$`<!-- -->`{=html}8.2%    $1.8\times10^{-4}$   $-$`<!-- -->`{=html}6.6%    $1.9\times10^{-94}$                 0.020    $1.8\times10^{-92}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`elo_pi`$|$`0.1`            4,493   $-$`<!-- -->`{=html}10.3%    $9.4\times10^{-5}$   $-$`<!-- -->`{=html}7.2%    $6.0\times10^{-84}$                 0.011    $5.3\times10^{-82}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`dc`$|$`0.0`               10,215    $-$`<!-- -->`{=html}9.7%    $3.1\times10^{-8}$   $-$`<!-- -->`{=html}7.5%   $7.8\times10^{-115}$    $4.7\times10^{-6}$   $8.5\times10^{-113}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`dc`$|$`0.02`               8,922    $-$`<!-- -->`{=html}9.8%    $3.5\times10^{-7}$   $-$`<!-- -->`{=html}7.7%   $1.1\times10^{-107}$    $5.0\times10^{-5}$   $1.2\times10^{-105}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`dc`$|$`0.05`               7,302   $-$`<!-- -->`{=html}10.3%    $2.1\times10^{-6}$   $-$`<!-- -->`{=html}8.2%   $1.2\times10^{-103}$    $2.7\times10^{-4}$   $1.2\times10^{-101}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`dc`$|$`0.1`                5,249   $-$`<!-- -->`{=html}11.2%    $2.6\times10^{-5}$   $-$`<!-- -->`{=html}8.7%    $1.9\times10^{-95}$                 0.003    $1.9\times10^{-93}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`lgbm`$|$`0.0`              9,320    $-$`<!-- -->`{=html}8.4%    $1.1\times10^{-6}$   $-$`<!-- -->`{=html}5.9%   $7.6\times10^{-105}$    $1.5\times10^{-4}$   $7.9\times10^{-103}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`lgbm`$|$`0.02`             7,933    $-$`<!-- -->`{=html}9.1%    $2.4\times10^{-6}$   $-$`<!-- -->`{=html}6.1%   $4.5\times10^{-101}$    $3.2\times10^{-4}$    $4.5\times10^{-99}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`lgbm`$|$`0.05`             6,063   $-$`<!-- -->`{=html}10.3%    $7.9\times10^{-6}$   $-$`<!-- -->`{=html}6.5%    $7.0\times10^{-94}$    $1.0\times10^{-3}$    $6.6\times10^{-92}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`lgbm`$|$`0.1`              3,888    $-$`<!-- -->`{=html}8.7%                 0.007   $-$`<!-- -->`{=html}7.2%    $7.8\times10^{-84}$                 0.698    $6.8\times10^{-82}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`ens`$|$`0.0`               9,251    $-$`<!-- -->`{=html}9.0%    $7.5\times10^{-7}$   $-$`<!-- -->`{=html}6.8%   $2.9\times10^{-106}$    $1.0\times10^{-4}$   $3.0\times10^{-104}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`ens`$|$`0.02`              7,744   $-$`<!-- -->`{=html}10.4%    $7.3\times10^{-7}$   $-$`<!-- -->`{=html}7.1%   $2.4\times10^{-100}$    $1.0\times10^{-4}$    $2.4\times10^{-98}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`ens`$|$`0.05`              5,874   $-$`<!-- -->`{=html}10.3%    $4.3\times10^{-5}$   $-$`<!-- -->`{=html}7.5%    $1.5\times10^{-93}$                 0.005    $1.4\times10^{-91}$
  `C4`$|$`1X2`$|$`avg_pre`$|$`ens`$|$`0.1`               3,870   $-$`<!-- -->`{=html}10.3%                 0.002   $-$`<!-- -->`{=html}8.1%    $8.3\times10^{-83}$                 0.194    $7.1\times10^{-81}$
  `C4`$|$`OU25`$|$`pinnacle_pre`$|$`ALL`                17,786    $-$`<!-- -->`{=html}3.5%   $6.5\times10^{-45}$   $-$`<!-- -->`{=html}3.2%   $2.2\times10^{-175}$   $1.0\times10^{-42}$   $2.8\times10^{-173}$
  `C4`$|$`OU25`$|$`pinnacle_pre`$|$`dc`$|$`0.0`          6,964    $-$`<!-- -->`{=html}4.7%    $3.4\times10^{-4}$   $-$`<!-- -->`{=html}3.5%    $1.9\times10^{-79}$                 0.037    $1.6\times10^{-77}$
  `C4`$|$`OU25`$|$`pinnacle_pre`$|$`dc`$|$`0.02`         5,782    $-$`<!-- -->`{=html}5.3%    $2.3\times10^{-4}$   $-$`<!-- -->`{=html}3.7%    $6.9\times10^{-76}$                 0.025    $5.5\times10^{-74}$
  `C4`$|$`OU25`$|$`pinnacle_pre`$|$`dc`$|$`0.05`         4,276    $-$`<!-- -->`{=html}5.3%                 0.001   $-$`<!-- -->`{=html}3.8%    $2.8\times10^{-66}$                 0.119    $2.1\times10^{-64}$
  `C4`$|$`OU25`$|$`pinnacle_pre`$|$`dc`$|$`0.1`          2,361    $-$`<!-- -->`{=html}6.1%                 0.007   $-$`<!-- -->`{=html}4.2%    $6.1\times10^{-51}$                 0.749    $4.1\times10^{-49}$
  `C4`$|$`OU25`$|$`pinnacle_pre`$|$`lgbm`$|$`0.0`        6,965    $-$`<!-- -->`{=html}6.1%    $2.5\times10^{-6}$   $-$`<!-- -->`{=html}4.0%    $1.8\times10^{-80}$    $3.3\times10^{-4}$    $1.5\times10^{-78}$
  `C4`$|$`OU25`$|$`pinnacle_pre`$|$`lgbm`$|$`0.02`       5,783    $-$`<!-- -->`{=html}6.4%    $1.3\times10^{-5}$   $-$`<!-- -->`{=html}4.2%    $1.4\times10^{-75}$                 0.002    $1.1\times10^{-73}$
  `C4`$|$`OU25`$|$`pinnacle_pre`$|$`lgbm`$|$`0.05`       4,261    $-$`<!-- -->`{=html}7.1%    $6.7\times10^{-5}$   $-$`<!-- -->`{=html}4.6%    $1.9\times10^{-70}$                 0.008    $1.5\times10^{-68}$
  `C4`$|$`OU25`$|$`pinnacle_pre`$|$`lgbm`$|$`0.1`        2,484    $-$`<!-- -->`{=html}7.4%                 0.003   $-$`<!-- -->`{=html}5.2%    $7.3\times10^{-62}$                 0.338    $5.1\times10^{-60}$
  `C4`$|$`OU25`$|$`pinnacle_pre`$|$`ens`$|$`0.0`         6,389    $-$`<!-- -->`{=html}6.5%    $2.0\times10^{-6}$   $-$`<!-- -->`{=html}4.0%    $1.4\times10^{-77}$    $2.6\times10^{-4}$    $1.1\times10^{-75}$
  `C4`$|$`OU25`$|$`pinnacle_pre`$|$`ens`$|$`0.02`        4,964    $-$`<!-- -->`{=html}6.8%    $1.8\times10^{-5}$   $-$`<!-- -->`{=html}4.2%    $8.5\times10^{-70}$                 0.002    $6.3\times10^{-68}$
  `C4`$|$`OU25`$|$`pinnacle_pre`$|$`ens`$|$`0.05`        3,226    $-$`<!-- -->`{=html}8.3%    $1.2\times10^{-4}$   $-$`<!-- -->`{=html}4.7%    $9.1\times10^{-62}$                 0.013    $6.3\times10^{-60}$
  `C4`$|$`OU25`$|$`pinnacle_pre`$|$`ens`$|$`0.1`         1,508   $-$`<!-- -->`{=html}10.8%    $6.9\times10^{-4}$   $-$`<!-- -->`{=html}5.5%    $2.3\times10^{-50}$                 0.074    $1.5\times10^{-48}$
  `C4`$|$`OU25`$|$`avg_pre`$|$`ALL`                     17,814    $-$`<!-- -->`{=html}5.3%   $3.8\times10^{-74}$   $-$`<!-- -->`{=html}5.1%   $2.4\times10^{-205}$   $6.1\times10^{-72}$   $3.0\times10^{-203}$
  `C4`$|$`OU25`$|$`avg_pre`$|$`dc`$|$`0.0`               5,781    $-$`<!-- -->`{=html}6.3%    $5.8\times10^{-6}$   $-$`<!-- -->`{=html}5.4%   $6.1\times10^{-101}$    $7.5\times10^{-4}$    $6.1\times10^{-99}$
  `C4`$|$`OU25`$|$`avg_pre`$|$`dc`$|$`0.02`              4,704    $-$`<!-- -->`{=html}6.5%    $3.2\times10^{-5}$   $-$`<!-- -->`{=html}5.6%    $1.2\times10^{-93}$                 0.004    $1.1\times10^{-91}$
  `C4`$|$`OU25`$|$`avg_pre`$|$`dc`$|$`0.05`              3,341    $-$`<!-- -->`{=html}7.0%    $1.7\times10^{-4}$   $-$`<!-- -->`{=html}5.7%    $3.3\times10^{-79}$                 0.020    $2.7\times10^{-77}$
  `C4`$|$`OU25`$|$`avg_pre`$|$`dc`$|$`0.1`               1,756    $-$`<!-- -->`{=html}9.8%    $6.5\times10^{-4}$   $-$`<!-- -->`{=html}6.2%    $1.7\times10^{-61}$                 0.071    $1.1\times10^{-59}$
  `C4`$|$`OU25`$|$`avg_pre`$|$`lgbm`$|$`0.0`             5,713    $-$`<!-- -->`{=html}8.8%    $2.8\times10^{-9}$   $-$`<!-- -->`{=html}6.4%    $3.1\times10^{-99}$    $4.4\times10^{-7}$    $3.1\times10^{-97}$
  `C4`$|$`OU25`$|$`avg_pre`$|$`lgbm`$|$`0.02`            4,638    $-$`<!-- -->`{=html}8.8%    $3.9\times10^{-8}$   $-$`<!-- -->`{=html}6.6%    $2.6\times10^{-92}$    $5.8\times10^{-6}$    $2.4\times10^{-90}$
  `C4`$|$`OU25`$|$`avg_pre`$|$`lgbm`$|$`0.05`            3,288    $-$`<!-- -->`{=html}9.2%    $6.8\times10^{-6}$   $-$`<!-- -->`{=html}7.2%    $5.7\times10^{-85}$    $8.7\times10^{-4}$    $5.1\times10^{-83}$
  `C4`$|$`OU25`$|$`avg_pre`$|$`lgbm`$|$`0.1`             1,796   $-$`<!-- -->`{=html}11.5%    $7.4\times10^{-5}$   $-$`<!-- -->`{=html}7.9%    $1.0\times10^{-73}$                 0.009    $8.0\times10^{-72}$
  `C4`$|$`OU25`$|$`avg_pre`$|$`ens`$|$`0.0`              4,849    $-$`<!-- -->`{=html}8.8%    $9.2\times10^{-8}$   $-$`<!-- -->`{=html}6.3%    $1.1\times10^{-87}$    $1.3\times10^{-5}$    $1.0\times10^{-85}$
  `C4`$|$`OU25`$|$`avg_pre`$|$`ens`$|$`0.02`             3,546   $-$`<!-- -->`{=html}10.2%    $2.8\times10^{-7}$   $-$`<!-- -->`{=html}6.7%    $6.2\times10^{-81}$    $4.0\times10^{-5}$    $5.3\times10^{-79}$
  `C4`$|$`OU25`$|$`avg_pre`$|$`ens`$|$`0.05`             2,193   $-$`<!-- -->`{=html}13.3%    $3.5\times10^{-7}$   $-$`<!-- -->`{=html}7.2%    $1.8\times10^{-65}$    $5.0\times10^{-5}$    $1.3\times10^{-63}$
  `C4`$|$`OU25`$|$`avg_pre`$|$`ens`$|$`0.1`                977    $-$`<!-- -->`{=html}7.8%                 0.056   $-$`<!-- -->`{=html}8.0%    $1.8\times10^{-44}$                 1.000    $1.2\times10^{-42}$
  `E6`$|$`elo_pi`$|$`pinnacle_close`$|$`0.05`           10,663                       +0.1%                 0.903                         --                     --                 1.000                     --
  `E6`$|$`elo_pi`$|$`pinnacle_close`$|$`0.1`             3,257                       +3.9%                 0.024                         --                     --                 1.000                     --
  `E6`$|$`elo_pi`$|$`pinnacle_pre`$|$`0.05`              9,336                       +0.4%                 0.732   $-$`<!-- -->`{=html}2.1%    $3.4\times10^{-70}$                 1.000    $2.5\times10^{-68}$
  `E6`$|$`elo_pi`$|$`pinnacle_pre`$|$`0.1`               2,507                       +4.3%                 0.035   $-$`<!-- -->`{=html}1.6%    $7.1\times10^{-18}$                 1.000    $3.6\times10^{-16}$
  `E6`$|$`dc`$|$`pinnacle_close`$|$`0.05`               10,538                       +1.2%                 0.256                         --                     --                 1.000                     --
  `E6`$|$`dc`$|$`pinnacle_close`$|$`0.1`                 3,746                       +1.8%                 0.177                         --                     --                 1.000                     --
  `E6`$|$`dc`$|$`pinnacle_pre`$|$`0.05`                  9,606                       +0.9%                 0.378   $-$`<!-- -->`{=html}1.8%    $3.3\times10^{-75}$                 1.000    $2.5\times10^{-73}$
  `E6`$|$`dc`$|$`pinnacle_pre`$|$`0.1`                   3,044                       +2.5%                 0.101   $-$`<!-- -->`{=html}1.8%    $2.8\times10^{-36}$                 1.000    $1.7\times10^{-34}$
  `E6`$|$`lgbm`$|$`pinnacle_close`$|$`0.05`              9,220    $-$`<!-- -->`{=html}1.0%                 0.391                         --                     --                 1.000                     --
  `E6`$|$`lgbm`$|$`pinnacle_close`$|$`0.1`               2,313                       +2.6%                 0.209                         --                     --                 1.000                     --
  `E6`$|$`lgbm`$|$`pinnacle_pre`$|$`0.05`                8,149    $-$`<!-- -->`{=html}1.0%                 0.475   $-$`<!-- -->`{=html}2.6%    $1.3\times10^{-89}$                 1.000    $1.1\times10^{-87}$
  `E6`$|$`lgbm`$|$`pinnacle_pre`$|$`0.1`                 1,727    $-$`<!-- -->`{=html}0.4%                 0.859   $-$`<!-- -->`{=html}2.2%    $1.3\times10^{-19}$                 1.000    $7.3\times10^{-18}$
  `E6`$|$`ens`$|$`pinnacle_close`$|$`0.05`               8,857                       +0.9%                 0.437                         --                     --                 1.000                     --
  `E6`$|$`ens`$|$`pinnacle_close`$|$`0.1`                2,495                       +3.8%                 0.041                         --                     --                 1.000                     --
  `E6`$|$`ens`$|$`pinnacle_pre`$|$`0.05`                 7,486                       +1.1%                 0.379   $-$`<!-- -->`{=html}2.0%    $2.6\times10^{-64}$                 1.000    $1.8\times10^{-62}$
  `E6`$|$`ens`$|$`pinnacle_pre`$|$`0.1`                  1,808                       +4.6%                 0.039   $-$`<!-- -->`{=html}1.7%    $3.6\times10^{-15}$                 1.000    $1.7\times10^{-13}$
  `E7`$|$`1.10-1.20`$|$`o_pc`                              750    $-$`<!-- -->`{=html}1.4%                 0.370                         --                     --                 1.000                     --
  `E7`$|$`1.10-1.20`$|$`o_ac`                              270    $-$`<!-- -->`{=html}6.3%                 0.016                         --                     --                 1.000                     --
  `E7`$|$`1.10-1.20`$|$`o_pp`                              714    $-$`<!-- -->`{=html}1.9%                 0.255   $-$`<!-- -->`{=html}0.8%    $7.8\times10^{-14}$                 1.000    $3.4\times10^{-12}$
  `E7`$|$`1.20-1.30`$|$`o_pc`                            1,135    $-$`<!-- -->`{=html}1.6%                 0.336                         --                     --                 1.000                     --
  `E7`$|$`1.20-1.30`$|$`o_ac`                              480    $-$`<!-- -->`{=html}5.8%                 0.031                         --                     --                 1.000                     --
  `E7`$|$`1.20-1.30`$|$`o_pp`                            1,134    $-$`<!-- -->`{=html}0.6%                 0.706   $-$`<!-- -->`{=html}0.9%    $9.3\times10^{-18}$                 1.000    $4.7\times10^{-16}$
  `E7`$|$`1.10-1.30`$|$`o_pc`                            1,791    $-$`<!-- -->`{=html}1.8%                 0.116                         --                     --                 1.000                     --
  `E7`$|$`1.10-1.30`$|$`o_ac`                              714    $-$`<!-- -->`{=html}6.3%                 0.002                         --                     --                 0.197                     --
  `E7`$|$`1.10-1.30`$|$`o_pp`                            1,740    $-$`<!-- -->`{=html}0.8%                 0.478   $-$`<!-- -->`{=html}0.9%    $2.8\times10^{-23}$                 1.000    $1.6\times10^{-21}$
  `E7`$|$`1.30-1.50`$|$`o_pc`                            2,675                       +1.0%                 0.423                         --                     --                 1.000                     --
  `E7`$|$`1.30-1.50`$|$`o_ac`                            1,220    $-$`<!-- -->`{=html}0.1%                 0.950                         --                     --                 1.000                     --
  `E7`$|$`1.30-1.50`$|$`o_pp`                            2,684                       +0.9%                 0.477   $-$`<!-- -->`{=html}1.3%    $3.6\times10^{-42}$                 1.000    $2.2\times10^{-40}$
  `E7`$|$`1.10-1.30`$|$`o_pp`$|$`ens_filter`               376                       +2.6%                 0.282   $-$`<!-- -->`{=html}0.5%                  0.006                 1.000                  0.133
  `S2`$|$`1X2`$|$`K0.02`$|$`max_raw`$|$`pre`             5,546    $-$`<!-- -->`{=html}0.2%                 0.883                      +1.6%    $1.8\times10^{-26}$                 1.000    $1.1\times10^{-24}$
  `S2`$|$`1X2`$|$`K0.02`$|$`max_cap5`$|$`pre`            5,310                       +0.3%                 0.861                      +1.3%    $1.7\times10^{-19}$                 1.000    $9.3\times10^{-18}$
  `S2`$|$`1X2`$|$`K0.02`$|$`max_raw`$|$`close_REF`      10,000                       +1.2%                 0.401                         --                     --                 1.000                     --
  `S2`$|$`1X2`$|$`P0`$|$`max_raw`$|$`pre`               10,687                       +1.2%                 0.348                      +1.1%    $1.6\times10^{-26}$                 1.000    $9.7\times10^{-25}$
  `S2`$|$`1X2`$|$`P0`$|$`max_cap5`$|$`pre`              10,613                       +1.6%                 0.191                      +0.8%    $4.3\times10^{-18}$                 1.000    $2.2\times10^{-16}$
  `S2`$|$`1X2`$|$`P0`$|$`max_raw`$|$`close_REF`         13,242    $-$`<!-- -->`{=html}0.0%                 0.987                         --                     --                 1.000                     --
  `S2`$|$`1X2`$|$`P0.02`$|$`max_raw`$|$`close_REF`       7,040                       +1.0%                 0.628                         --                     --                 1.000                     --
  `S2`$|$`OU25`$|$`K0.02`$|$`max_raw`$|$`pre`            9,567    $-$`<!-- -->`{=html}0.6%                 0.548   $-$`<!-- -->`{=html}0.6%    $3.6\times10^{-10}$                 1.000     $1.5\times10^{-8}$
  `S2`$|$`OU25`$|$`K0.02`$|$`max_cap5`$|$`pre`           9,516    $-$`<!-- -->`{=html}1.4%                 0.160   $-$`<!-- -->`{=html}0.7%    $6.0\times10^{-15}$                 1.000    $2.7\times10^{-13}$
  `S2`$|$`OU25`$|$`K0.02`$|$`max_raw`$|$`close_REF`     13,346                       +0.1%                 0.957                         --                     --                 1.000                     --
  `S2`$|$`OU25`$|$`K0.02`$|$`named_best`$|$`pre`         1,806    $-$`<!-- -->`{=html}5.7%                 0.048   $-$`<!-- -->`{=html}3.8%    $1.2\times10^{-53}$                 1.000    $8.3\times10^{-52}$
  `S2`$|$`1X2`$|$`K0.02`$|$`named_best`$|$`pre`          1,112    $-$`<!-- -->`{=html}1.3%                 0.780                      +1.2%                  0.002                 1.000                  0.048
  `S2`$|$`1X2`$|$`K0.02`$|$`soft_best`$|$`pre`             844                       +0.7%                 0.896                      +2.3%     $2.4\times10^{-7}$                 1.000     $7.9\times10^{-6}$
  `S2`$|$`1X2`$|$`K0.02`$|$`bet365`$|$`pre`                301                       +8.0%                 0.517                      +0.7%                  0.359                 1.000                  1.000
  `S2`$|$`1X2`$|$`P0`$|$`named_best`$|$`pre`             2,829    $-$`<!-- -->`{=html}2.3%                 0.427                      +0.3%                  0.101                 1.000                  1.000
  `S2`$|$`1X2`$|$`P0`$|$`soft_best`$|$`pre`              1,922                       +0.2%                 0.960                      +1.5%     $2.0\times10^{-7}$                 1.000     $6.6\times10^{-6}$
  `S2`$|$`1X2`$|$`P0`$|$`bet365`$|$`pre`                   525                       +2.8%                 0.730                      +0.8%                  0.137                 1.000                  1.000
  `S2`$|$`1X2`$|$`P0.02`$|$`max_raw`$|$`pre`             2,211    $-$`<!-- -->`{=html}0.3%                 0.935                      +3.5%    $9.0\times10^{-27}$                 1.000    $5.5\times10^{-25}$
  `S2`$|$`1X2`$|$`P0.02`$|$`max_cap5`$|$`pre`            1,765    $-$`<!-- -->`{=html}3.8%                 0.323                      +2.6%    $3.7\times10^{-15}$                 1.000    $1.7\times10^{-13}$
  `S2`$|$`1X2`$|$`P0.02`$|$`named_best`$|$`pre`            584   $-$`<!-- -->`{=html}11.9%                 0.170                      +3.7%     $4.2\times10^{-7}$                 1.000     $1.3\times10^{-5}$
  `S2`$|$`1X2`$|$`P0.02`$|$`soft_best`$|$`pre`             514   $-$`<!-- -->`{=html}11.1%                 0.243                      +3.9%     $6.1\times10^{-7}$                 1.000     $1.8\times10^{-5}$
  `S2`$|$`1X2`$|$`P0.02`$|$`bet365`$|$`pre`                148    $-$`<!-- -->`{=html}4.8%                 0.794                      +1.4%                  0.260                 1.000                  1.000
  `S2`$|$`OU25`$|$`K0.03`$|$`max_raw`$|$`close_REF`      6,188                       +3.4%                 0.011                         --                     --                 1.000                     --
  `S2`$|$`OU25`$|$`P0`$|$`max_raw`$|$`close_REF`         9,726                       +1.6%                 0.108                         --                     --                 1.000                     --
  `S2`$|$`1X2`$|$`K0.03`$|$`max_raw`$|$`pre`               641                       +6.3%                 0.132                      +4.7%    $7.7\times10^{-24}$                 1.000    $4.4\times10^{-22}$
  `S2`$|$`1X2`$|$`K0.03`$|$`max_cap5`$|$`pre`              499                       +2.8%                 0.546                      +3.6%    $9.6\times10^{-16}$                 1.000    $4.6\times10^{-14}$
  `S2`$|$`1X2`$|$`K0.03`$|$`named_best`$|$`pre`            152    $-$`<!-- -->`{=html}1.3%                 0.895                      +7.0%     $3.4\times10^{-8}$                 1.000     $1.3\times10^{-6}$
  `S2`$|$`1X2`$|$`K0.03`$|$`soft_best`$|$`pre`             149    $-$`<!-- -->`{=html}4.0%                 0.676                      +7.0%     $4.7\times10^{-8}$                 1.000     $1.7\times10^{-6}$
  `S2`$|$`1X2`$|$`K0.03`$|$`bet365`$|$`pre`                 23   $-$`<!-- -->`{=html}63.4%                 0.003                      +5.1%                  0.232                 0.329                  1.000
  `S2`$|$`1X2`$|$`P0.05`$|$`max_raw`$|$`pre`               329                       +0.6%                 0.966                      +6.3%    $1.8\times10^{-10}$                 1.000     $7.6\times10^{-9}$
  `S2`$|$`1X2`$|$`P0.05`$|$`max_cap5`$|$`pre`              140   $-$`<!-- -->`{=html}20.7%                 0.229                      +3.6%                  0.024                 1.000                  0.464
  `S2`$|$`1X2`$|$`P0.05`$|$`named_best`$|$`pre`            135   $-$`<!-- -->`{=html}17.9%                 0.287                      +6.4%     $9.9\times10^{-4}$                 1.000                  0.024
  `S2`$|$`1X2`$|$`P0.05`$|$`soft_best`$|$`pre`             134   $-$`<!-- -->`{=html}20.3%                 0.227                      +6.3%                  0.001                 1.000                  0.030
  `S2`$|$`1X2`$|$`P0.05`$|$`bet365`$|$`pre`                 35    $-$`<!-- -->`{=html}6.9%                 0.878                      +1.4%                  0.594                 1.000                  1.000
  `S2`$|$`1X2`$|$`K0.03`$|$`max_raw`$|$`close_REF`       2,953                       +6.1%                 0.010                         --                     --                 0.974                     --
  `S2`$|$`1X2`$|$`P0.05`$|$`max_raw`$|$`close_REF`       2,244                       +5.2%                 0.238                         --                     --                 1.000                     --
  `S2`$|$`OU25`$|$`K0.03`$|$`max_raw`$|$`pre`            1,147                       +2.9%                 0.224                      +2.2%    $3.9\times10^{-16}$                 1.000    $1.9\times10^{-14}$
  `S2`$|$`OU25`$|$`K0.03`$|$`max_cap5`$|$`pre`             914                       +0.7%                 0.794                      +1.4%     $2.6\times10^{-9}$                 1.000     $1.1\times10^{-7}$
  `S2`$|$`OU25`$|$`P0`$|$`max_raw`$|$`pre`               3,973                       +1.7%                 0.209                      +1.1%    $3.2\times10^{-18}$                 1.000    $1.7\times10^{-16}$
  `S2`$|$`OU25`$|$`P0`$|$`max_cap5`$|$`pre`              3,848                       +1.7%                 0.218                      +0.8%    $1.8\times10^{-12}$                 1.000    $7.6\times10^{-11}$
  `S2`$|$`OU25`$|$`P0.02`$|$`max_raw`$|$`close_REF`      3,337                       +3.1%                 0.067                         --                     --                 1.000                     --
  `S2`$|$`OU25`$|$`P0`$|$`named_best`$|$`pre`              216    $-$`<!-- -->`{=html}3.2%                 0.609   $-$`<!-- -->`{=html}2.0%     $4.6\times10^{-8}$                 1.000     $1.7\times10^{-6}$
  `S2`$|$`OU25`$|$`K0.02`$|$`soft_best`$|$`pre`            198                       +9.8%                 0.229   $-$`<!-- -->`{=html}2.3%     $3.7\times10^{-4}$                 1.000                  0.010
  `S2`$|$`OU25`$|$`K0.02`$|$`bet365`$|$`pre`               198                       +9.8%                 0.229   $-$`<!-- -->`{=html}2.3%     $3.7\times10^{-4}$                 1.000                  0.010
  `S2`$|$`OU25`$|$`K0.03`$|$`named_best`$|$`pre`            74   $-$`<!-- -->`{=html}13.7%                 0.136   $-$`<!-- -->`{=html}2.0%                  0.016                 1.000                  0.329
  `S2`$|$`OU25`$|$`K0.05`$|$`max_raw`$|$`close_REF`        452                       +2.9%                 0.566                         --                     --                 1.000                     --
  `S2`$|$`OU25`$|$`P0.05`$|$`max_raw`$|$`close_REF`        495                       +8.2%                 0.071                         --                     --                 1.000                     --
  `S2`$|$`1X2`$|$`K0.05`$|$`max_raw`$|$`close_REF`         342    $-$`<!-- -->`{=html}5.8%                 0.286                         --                     --                 1.000                     --
  `S2`$|$`OU25`$|$`P0.02`$|$`max_raw`$|$`pre`              310                      +10.1%                 0.028                      +4.6%    $8.1\times10^{-25}$                 1.000    $4.7\times10^{-23}$
  `S2`$|$`OU25`$|$`P0.02`$|$`max_cap5`$|$`pre`             134                       +6.7%                 0.376                      +2.6%     $9.3\times10^{-8}$                 1.000     $3.3\times10^{-6}$
  `S2`$|$`OU25`$|$`K0.05`$|$`max_raw`$|$`pre`               41                      +24.9%                 0.055                      +7.4%     $3.8\times10^{-7}$                 1.000     $1.2\times10^{-5}$
  `S2`$|$`OU25`$|$`P0.05`$|$`max_raw`$|$`pre`               30                      +36.1%                 0.065                      +9.0%     $1.5\times10^{-8}$                 1.000     $6.0\times10^{-7}$
  `S2`$|$`1X2`$|$`K0.05`$|$`max_raw`$|$`pre`                34    $-$`<!-- -->`{=html}0.0%                 0.999                      +8.6%     $7.1\times10^{-7}$                 1.000     $2.1\times10^{-5}$
  `S2`$|$`1X2`$|$`K0.05`$|$`max_cap5`$|$`pre`               10                      +14.6%                 0.604                      +6.0%                  0.033                 1.000                  0.568
  `S2`$|$`1X2`$|$`K0.05`$|$`named_best`$|$`pre`             21                      +27.6%                 0.341                     +13.2%                  0.042                 1.000                  0.630
  `S2`$|$`1X2`$|$`K0.05`$|$`soft_best`$|$`pre`              21                      +27.6%                 0.341                     +13.2%                  0.042                 1.000                  0.630
  `S2`$|$`OU25`$|$`K0.05`$|$`max_cap5`$|$`pre`               3    $-$`<!-- -->`{=html}7.3%                 0.890                      +1.8%                  0.549                 1.000                  1.000
  `S2`$|$`OU25`$|$`P0`$|$`soft_best`$|$`pre`                19                      +23.3%                 0.358                      +3.6%                  0.032                 1.000                  0.568
  `S2`$|$`OU25`$|$`P0`$|$`bet365`$|$`pre`                   19                      +23.3%                 0.358                      +3.6%                  0.032                 1.000                  0.568
  `S2`$|$`1X2`$|$`K0.05`$|$`bet365`$|$`pre`                  2    $-$`<!-- -->`{=html}5.0%                 0.967                     +20.1%                  0.098                 1.000                  1.000
  `S2`$|$`OU25`$|$`K0.03`$|$`soft_best`$|$`pre`             10                      +18.6%                 0.591                      +5.1%                  0.082                 1.000                  1.000
  `S2`$|$`OU25`$|$`K0.03`$|$`bet365`$|$`pre`                10                      +18.6%                 0.591                      +5.1%                  0.082                 1.000                  1.000
  `S2`$|$`OU25`$|$`K0.05`$|$`named_best`$|$`pre`            19    $-$`<!-- -->`{=html}3.6%                 0.765   $-$`<!-- -->`{=html}3.0%     $2.3\times10^{-6}$                 1.000     $6.4\times10^{-5}$
  `S2`$|$`OU25`$|$`K0.05`$|$`soft_best`$|$`pre`              1                          --                 1.000                         --                     --                 1.000                     --
  `S2`$|$`OU25`$|$`K0.05`$|$`bet365`$|$`pre`                 1                          --                 1.000                         --                     --                 1.000                     --
  `S2`$|$`OU25`$|$`P0.02`$|$`named_best`$|$`pre`            39    $-$`<!-- -->`{=html}6.7%                 0.465   $-$`<!-- -->`{=html}0.6%                  0.567                 1.000                  1.000
  `S2`$|$`OU25`$|$`P0.02`$|$`soft_best`$|$`pre`              3   $-$`<!-- -->`{=html}33.3%                 0.667                      +2.0%                  0.796                 1.000                  1.000
  `S2`$|$`OU25`$|$`P0.02`$|$`bet365`$|$`pre`                 3   $-$`<!-- -->`{=html}33.3%                 0.667                      +2.0%                  0.796                 1.000                  1.000
  `S2`$|$`OU25`$|$`P0.05`$|$`named_best`$|$`pre`            14    $-$`<!-- -->`{=html}7.1%                 0.696   $-$`<!-- -->`{=html}3.0%     $3.1\times10^{-4}$                 1.000                  0.008
  `S2`$|$`OU25`$|$`P0.05`$|$`soft_best`$|$`pre`              1                          --                 1.000                         --                     --                 1.000                     --
  `S2`$|$`OU25`$|$`P0.05`$|$`bet365`$|$`pre`                 1                          --                 1.000                         --                     --                 1.000                     --

  : All rebuilt development strategy variants (Holm across all of them). Families: C4 model-value rules, E6 market--model disagreement, E7 low-odds rules, S2 consensus deviation (`close_REF` = closing-price reference, not implementable). The tally of 162 adds the feasibility study's descriptive favourites rule and one S2 variant that placed no bets.
:::

# Appendix C. The pre-registration document {#app:prereg .unnumbered}

The pre-registration is reproduced below exactly as committed (Amendment 1 included); its status lines describe the state at the time of that commit, before the holdout run. Its SHA-256 (line endings normalised to LF) was the unlock key for the holdout. Section numbers below refer to the document's own sections.

### Pre-registration: holdout evaluation (2024/25 + 2025/26)

**Status:** written and committed **before any holdout data was loaded for evaluation**. Holdout evaluations so far: **0**. `research/holdout_access.log` does not exist, because every unlocked access appends to it. The holdout stays locked (`config/holdout.yaml: holdout_unlock.enabled: false`) until the user writes "open the holdout".

**Frozen code version:** git commit **`1b8c122`** (originally `5c56de1`; the only change is `test3_active = True`, see the amendment below). The frozen files and their SHA-256 hashes are listed in §6. `research/phase4/holdout_run.py` refuses to run if any of them differs.

**Run once:** `research/phase4/holdout_run.py` writes `results/holdout/RUN_COMPLETE` and refuses a second run. All results are reported in full, whatever they are. Nothing below may be changed after unlocking, because editing this file changes its hash and re-locks the holdout.

**Amendment 1 (user decision, 2026-11-30, committed before unlocking):** test 3 (soft-book consensus deviation) is **included**, exactly as specified in §4. Its primary metric is fair CLV (one-sided); ROI is secondary and descriptive only (reported with its CI, not part of pass/fail). Holm now runs across **3 tests**. All holdout bankroll results are reported for **\$5 fixed and 1% flat stakes side by side**, each with risk of ruin; \$5 on \$30 is flagged as **not a viable stake size**. No other specification changed.

------------------------------------------------------------------------

#### 0. Common definitions (all tests)

  --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
  Item                                     Specification
  ---------------------------------------- ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
  Holdout seasons                          2024/25 (`2425`) and 2025/26 (`2526`): every completed match in the database with a full-time result

  Leagues                                  Tests 1--2: top 5 (E0, SP1, I1, D1, F1). Test 3 (active by Amendment 1, see §4): all 8 (also E1, N1, P1)

  Model history                            Walk-forward. Each holdout season S is predicted from matches before S only (ratings, form and Dixon--Coles fits are as of each match). 2024/25 results are training history for 2025/26.

  Closing benchmark (fair probabilities)   Per match, the first available of: **Pinnacle closing → Betfair Exchange closing → market-average closing**, power-method devig. Pinnacle quotes stop during 2025/26 (last dates: E0 2026-01-08, SP1 2026-01-12, I1/D1 2026-01-14, F1 2026-01-04), so later matches fall back automatically. Betfair Exchange odds are devigged as quoted. Commission (5%) applies to exchange *returns*, not probabilities. Books outside the quality thresholds (`config/leagues.yaml`) count as missing.

  Matchweek cluster                        ISO year-week of the match date. This is the unit for all standard errors and bootstraps.

  Exclusions                               Matches without a result, without the required prices, or without any closing benchmark are excluded before testing and counted in the report.

  Family error rate                        **One-sided α = 0.05, Holm** across the active primary tests (3 tests: the smallest p must be \< 0.0167, the next \< 0.025, the last \< 0.05; step-down, stopping at the first non-rejection). Raw and Holm-adjusted p-values are both reported.

  Seeds                                    20261130 everywhere (bootstrap CIs, Monte Carlo).
  --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

##### Why the correction counts holdout tests, not all 162 development variants

On development data, 162 strategy variants were tried (`docs/ROADMAP.md`). Searching through them can only bias *which* hypotheses are chosen, and the holdout tests below are fixed before the holdout is seen. So the holdout family error rate is controlled by correcting across the holdout tests themselves.

The search itself was audited on development data with White's Reality Check and Hansen's SPA over all 160 rebuilt variants (`research/phase4/results/s3_global_spa.md`): - **ROI:** SPA p = 0.28; no variant has Holm-significant positive ROI. - **CLV:** SPA p \< 0.001, coming only from the consensus-deviation family.

For context, a whole-tally Bonferroni level would be 0.05/162 = 3.1×10⁻⁴. It is reported alongside each holdout p-value but is **not** the decision rule.

------------------------------------------------------------------------

#### 1. Test 1: model information (H-INFO), confirmatory null

  ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
  Item                                Specification
  ----------------------------------- ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
  Hypothesis                          H1: the frozen ensemble carries information about 1X2 outcomes that the closing market lacks. H0: it doesn't (encompassing weight b ≤ 0).

  Model                               `ens` = mean of Elo+pi ordered logit, Dixon--Coles and LightGBM 1X2 probabilities, built by `frozen_pipeline.predict()`. Hyperparameters were frozen from development tuning (Elo K=10, HFA=20, λ=0.75, regression 0; pi λ=0.035, γ=0.9, regression 0.1; DC ξ=0.0019/day, κ=3, refit twice weekly; LightGBM 8 leaves, 152 trees; ordered logit trained 2008/09..S−1, LightGBM 2007/08..S−1).

  Data                                Top-5 1X2, 2024/25--2025/26, closing benchmark as in §0. Expected n ≈ 3,600 matches.

  Primary statistic                   Encompassing weight **b** in the log-pool blend p ∝ exp(c_k + a·log m_k + b·log q_k), fitted by maximum likelihood **on the holdout matches**, with a matchweek-cluster sandwich SE. z = b/SE, **one-sided p = 1 − Φ(z)**.

  Decision                            **SUCCESS** if Holm-adjusted p \< 0.05 (the model adds information). **FAILURE** (null confirmed) if not significant **and** the upper end of the two-sided 95% CI for b is \< 0.25. **INCONCLUSIVE** otherwise.

  Power                               Development fit: b = −0.119 (SE 0.049, n = 21,733). Expected holdout SE ≈ 0.12. Power (one-sided α = 0.025) is **55% for b = 0.25** and **91% for b = 0.40**. If b truly equals its development value, P(FAILURE) ≈ 86%.

  Prediction                          FAILURE. Development data showed the ensemble \~0.016 nats/match worse than the market and b \< 0.

  Secondaries (descriptive, no α)     Raw ΔLL (ensemble − market) with cluster-bootstrap CI, overall and by benchmark source (Pinnacle / Betfair / average segments). Frozen development blend vs frozen recalibrated market (coefficients in `results/frozen_blend.json`). O/U 2.5 ensemble vs market ΔLL. Sharpness of Pinnacle vs Betfair Exchange vs market-average closing on common matches.
  ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

#### 2. Test 2: market-disagreement rule (H-DISAGREE), evaluated by CLV

  -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
  Item                                Specification
  ----------------------------------- -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
  Hypothesis                          H1: backing outcomes the pre-closing market rates well above the Elo+pi model gets better than closing value (mean fair CLV \> 0). H0: mean fair CLV ≤ 0.

  Strategy                            `strategies.disagreement_bets(δ = 0.10)`. Back outcome k of a top-5 1X2 match when m_k − q_k \> 0.10. m is the power-devigged **pre-closing** probability: Pinnacle pre-closing if all three Pinnacle prices exist, otherwise market-average pre-closing. q is the frozen `elo_pi` ordered-logit probability. Several outcomes of one match can qualify, as in development experiment E6.

  Price taken                         The pre-closing price of the same source used for m (`price_label` pinnacle_pre or avg_pre).

  Stake                               Flat, 1 unit per bet, for the test. Bankroll paths are reported for \$5 fixed (≈17% of \$30, **very high risk; a research parameter only, not a recommendation**), \$0.30 (1%) and \$0.60 (2%) of the starting bankroll. Stakes never escalate.

  Primary metric                      Mean **fair CLV** = price × p_close − 1 (p_close from §0). Matchweek-cluster t-test, one-sided, with G−1 degrees of freedom.

  Decision                            **SUCCESS** if Holm-adjusted p \< 0.05. **FAILURE** if not significant **and** the upper end of the 95% cluster-bootstrap CI of CLV is \< +1.0%. **INCONCLUSIVE** otherwise.

  Power                               Expected ≈ 418 bets (209/season on development). One-sided α = 0.025: **CLV +1%: 61%; +2%: 99%**. The minimum detectable CLV at 80% power is 1.25%. For the secondary ROI, power to detect +4% is only **12%** (minimum detectable ROI at 80% power ≈ 14%). The Phase 3 figure of "\~19%" was for two-sided α = 0.05 without a design effect.

  Prediction                          FAILURE. On development data this rule had ROI +4.5% \[+0.3, +8.4\] but **CLV −1.6% \[−2.0, −1.3\], negative in all 12 seasons**. That means its ROI was most likely luck.

  Secondaries (descriptive)           Flat ROI with CI, win rate vs break-even, beat-close rate, ROI and CLV by season and by price source, bankroll paths, Monte Carlo risk of ruin and drawdowns for the three stake rules.
  -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

#### 3. Reporting rules (all tests)

- Every number comes from `holdout_run.py` output (`research/phase4/results/holdout/results.json` and CSVs), committed as produced.
- Report all tests, all verdicts and all secondaries, including any test that fails or errors.
- Bankroll results (tests 2 and 3) are shown for **\$5 fixed and \$0.30 (1%) flat side by side**, each with Monte Carlo risk of ruin and the historical path; 2% is reported too. **\$5 on \$30 (≈17% per bet) is not a viable stake size**; it is a research parameter only.
- A SUCCESS on test 2 is evidence of value against the closing line, **not** proof of bettable profit. See the practical limits in §5.
- After the run the holdout is used up: `holdout_unlock.enabled` goes back to `false` and the holdout is never re-tested with modified strategies.

#### 4. Test 3: consensus deviation, **INCLUDED by Amendment 1** (originally excluded by the pre-specified rule)

Development research (`research/phase4/results/s2_consensus_summary.md`) tested 72 Kaunitz-style variants. The rule fixed before running was: include only if the SPA p for **ROI** \< 0.05 and a gettable-price variant has Holm-significant positive ROI **and** CLV.

- **ROI failed:** SPA p = 0.38 (60 variants) and 0.78 (48 gettable-price variants). No variant has significant ROI.
- **CLV is strong and robust:** SPA p \< 0.001, 27 variants Holm-significant. It survives alternative devigs, a different closing benchmark and removing stale-looking Max prices, it's positive in every season, and a random-outcome placebo is negative.

**Following the rule, test 3 was excluded; the user then chose to include it (Amendment 1).** Your Phase 4 brief said to drop it "if no variant survives the multiple-testing correction". On CLV, variants *do* survive, so this is your call to make before unlocking. If you want it, it would be added exactly as follows, as an amendment committed before unlocking. `holdout_run.py` already implements it; set `PREREG["test3_active"] = True`, then recompute the §6 hashes. Holm would then run across 3 tests.

  ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
  Item                                Specification (ACTIVE: Amendment 1)
  ----------------------------------- ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
  Strategy                            `strategies.soft_consensus_bets(τ = 0)` (development variant `1X2|P0|soft_best|pre`). Consensus p = power-devigged market-average pre-closing. Price = best pre-closing quote among the **named sportsbooks** in the row (1xBet, Bet365, Bet&Win, Betfair Sportsbook, Betfred, BetMGM, BetVictor, Coral, Interwetten, Ladbrokes, Paddy Power, Sky Bet, William Hill). Pinnacle, exchanges and aggregates are excluded. Back the single max-edge outcome if p·price − 1 \> 0. All 8 leagues.

  Primary / decision                  As for test 2: fair CLV, one-sided cluster t, Holm across 3 tests. **SUCCESS** if Holm-adjusted p \< 0.05; **FAILURE** if not significant and the 95% CI upper bound \< +1%; **INCONCLUSIVE** otherwise. ROI: secondary, descriptive only (with CI), not part of the verdict.

  Development result                  1,922 bets (2019/20--2023/24); CLV **+1.5% \[+1.0, +2.1\]**; ROI +0.2% \[−6.9, +7.4\].

  Power                               Expected ≈ 768 bets. One-sided α = 0.025: **93% at the development CLV**, 62% for +1%. ROI is essentially undetectable (10% power for +4%).

  Caveats                             The development book set differs from the holdout's: Interwetten supplied 34% of development prices and is absent in 2025/26. This variant was *selected* among 60, so its development CLV is optimistic, which is exactly what the holdout would check.
  ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

#### 5. Practical limits stated in advance

- **Account restrictions.** Kaunitz et al. (2017) report that their bookmaker accounts were restricted soon after they started winning. Positive CLV against soft books is exactly the profile bookmakers limit, so a historical edge may not be bettable.
- **Timing.** football-data.co.uk pre-closing prices are Friday/Tuesday snapshots with no timestamp. We don't know how long any quote was available, or at what stake.
- **Max prices.** Aggregated maximum odds include stale or erroneous quotes. 12--76% of development Max-price bets were more than 5% above every named major bookmaker, and those carried most of the apparent profit. No pre-registered test uses Max prices.
- **Stakes.** \$5 on \$30 is ≈17% of the bankroll per bet. On development data it went bust in 54--86% of simulated seasons, even for strategies with zero or positive CLV (`results/s3_backtest_summary.md`).

#### 6. Frozen files (SHA-256, LF-normalised; checked by `holdout_run.py` before it touches data)

  ------------------------------------------------------------------------------------------------------------------
  File                                          SHA-256
  --------------------------------------------- --------------------------------------------------------------------
  `edgelab/backtest/engine.py`                  `b3d1d9b72c089662bfe572148d2157e1e7dfdda6dccdfdeaf9b2bb24eec794fe`

  `edgelab/backtest/stats.py`                   `3be1c1e99bd5d8cc762c34a3f2dc2798f3e76c0cbbea0eef25520288d065b4a8`

  `edgelab/data/access.py`                      `9c0a5a4cfce5b113e51ef0b13a673131f76c0a520a3996322df53eb44caf76a1`

  `edgelab/data/market.py`                      `f922dc4905f15ae481e14e13868405829b70ac6cf6c3feffa44126d4295cb81e`

  `edgelab/odds/margin.py`                      `dc44493eb83ebb9341f83b884140708c9a476a09e466886ccb43b81be447f9e7`

  `edgelab/models/blend.py`                     `f5ac9481bbd6144e2f4614d77b59f42b6a88868702489c8cd69924541ae6bc80`

  `edgelab/models/dixon_coles.py`               `299ab675b742e5f8571c47e170bf59c1711e4d8fa8d2c88cd7e17d52a024908c`

  `edgelab/models/ordered_logit.py`             `1c7a19f6ce7038d09b2f57d758335e0f2310af676c12312bc805e11bf681f5ee`

  `edgelab/features/elo.py`                     `2facfc19cbcd27aa894570af29e6407410e3b660b58b1c676ea8e36913943e41`

  `edgelab/features/pi.py`                      `ba60f6ccaff64d0c9879449ffac6adb904c5fd866964420a2cb4dc945854ecf9`

  `edgelab/features/form.py`                    `7aae04275614f89a2ba441ab4b5c976ff9548f8f04a4b8b7ca8525c1b5da798c`

  `edgelab/evaluation/compare.py`               `1742258f9e263bcabefabb34e0a2cf52ac55dbfce7dcd37a91419452ad61d20c`

  `edgelab/evaluation/metrics.py`               `343d1f5613d1566a825dc2a21914a14d6bc5b90b598bb0192bee8095841d609d`

  `edgelab/settings.py`                         `ca0f283dce575a432605055c98b9e14bdc6368a60fc1ba3999b28041f9b19177`

  `edgelab/database/db.py`                      `54e46751843573c67607f24da5585329c7211c6bd1a2808645fb498de6d6c6ee`

  `research/phase3/common.py`                   `83afa519ceef824f1cab65f2d72d58d2f4fa60886fc2e0f6e076bba0ba2a74c1`

  `research/phase4/p4common.py`                 `d057a16bcfd0aa2a6d174b3e7c96a802a277b0e6405c7c62ba5e0e21677a8bd4`

  `research/phase4/strategies.py`               `87be1a4da28f1c3d0ddd27f901a1313ed41aa33ddd02830860c4bcde3ca7e44f`

  `research/phase4/frozen_pipeline.py`          `bbd0ffeee8c78637899ad5387a9849e3e0a2ed7b40633cca547d6ac0d128f024`

  `research/phase4/holdout_run.py`              `36d130b337837b55d46a17fda6d803880b6d00b42e9367a6e052c00ceb9829ad`

  `research/phase4/results/frozen_blend.json`   `6c1190ab6ee8ad49142103d28286b83f3baa4970988f4628269f6db11c47f17c`

  `config/settings.yaml`                        `5e17aface74aa0333df903420d3abe80290ec47eee3d93a2b060bd14f1ad26c9`

  `config/leagues.yaml`                         `d1575d7e4d96f0cb2b83593efb8e8d92a7720c481aef75844d12e7a2ac769b68`
  ------------------------------------------------------------------------------------------------------------------

`config/holdout.yaml` isn't listed because unlocking has to edit it. The **only** permitted change is `holdout_unlock.enabled: true` and `holdout_unlock.prereg_sha256: <sha256 of this file as committed>`. The holdout seasons and every other key must stay as they are.

#### 7. Unlock procedure (after the user writes "open the holdout")

1.  Confirm whether test 3 is wanted. If it is, commit the amendment (§4) and the updated §6 hashes **first**. (Done: test 3 wanted; Amendment 1.)
2.  Set the two unlock keys in `config/holdout.yaml` and commit with the message "Unlock holdout for pre-registered run".
3.  Run `research/phase4/holdout_run.py` once. It checks the §6 hashes, refuses to run twice, and logs access to `research/holdout_access.log`.
4.  Commit all outputs unchanged, set `enabled: false` again, and report every result in full.

The dry run (`holdout_run.py --dry-run`) on development seasons 2022/23--2023/24 completed end to end (`research/phase4/results/dryrun/`). It is a pipeline check, not evidence.


::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::: {#refs .references .csl-bib-body .hanging-indent}
::: {#ref-angelini2019 .csl-entry}
Angelini, Giovanni, and Luca De Angelis. 2019. "Efficiency of Online Football Betting Markets." *International Journal of Forecasting* 35 (2): 712--21. <https://doi.org/10.1016/j.ijforecast.2018.07.008>.
:::

::: {#ref-bailey2017 .csl-entry}
Bailey, David H., Jonathan M. Borwein, Marcos López de Prado, and Qiji Jim Zhu. 2017. "The Probability of Backtest Overfitting." *The Journal of Computational Finance* 20 (4). <https://doi.org/10.21314/JCF.2016.322>.
:::

::: {#ref-bailey2014 .csl-entry}
Bailey, David H., and Marcos López de Prado. 2014. "The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting, and Non-Normality." *The Journal of Portfolio Management* 40 (5): 94--107. <https://doi.org/10.3905/jpm.2014.40.5.094>.
:::

::: {#ref-baker2013 .csl-entry}
Baker, Rose D., and Ian G. McHale. 2013. "Optimal Betting Under Parameter Uncertainty: Improving the Kelly Criterion." *Decision Analysis* 10 (3): 189--99. <https://doi.org/10.1287/deca.2013.0271>.
:::

::: {#ref-berrar2019 .csl-entry}
Berrar, Daniel, Philippe Lopes, and Werner Dubitzky. 2019. "Incorporating Domain Knowledge in Machine Learning for Soccer Outcome Prediction." *Machine Learning* 108 (1): 97--126. <https://doi.org/10.1007/s10994-018-5747-8>.
:::

::: {#ref-boshnakov2017 .csl-entry}
Boshnakov, Georgi, Tarak Kharrat, and Ian G. McHale. 2017. "A Bivariate Weibull Count Model for Forecasting Association Football Scores." *International Journal of Forecasting* 33 (2): 458--66. <https://doi.org/10.1016/j.ijforecast.2016.11.006>.
:::

::: {#ref-brier1950 .csl-entry}
Brier, Glenn W. 1950. "Verification of Forecasts Expressed in Terms of Probability." *Monthly Weather Review* 78 (1): 1--3. [https://doi.org/10.1175/1520-0493(1950)078\<0001:VOFEIT\>2.0.CO;2](https://doi.org/10.1175/1520-0493(1950)078<0001:VOFEIT>2.0.CO;2).
:::

::: {#ref-cameron2008 .csl-entry}
Cameron, A. Colin, Jonah B. Gelbach, and Douglas L. Miller. 2008. "Bootstrap-Based Improvements for Inference with Clustered Errors." *The Review of Economics and Statistics* 90 (3): 414--27. <https://doi.org/10.1162/rest.90.3.414>.
:::

::: {#ref-clarke2017 .csl-entry}
Clarke, Stephen, Stephanie Kovalchik, and Martin Ingram. 2017. "Adjusting Bookmaker's Odds to Allow for Overround." *American Journal of Sports Science* 5 (6): 45--49. <https://doi.org/10.11648/j.ajss.20170506.12>.
:::

::: {#ref-constantinou2012 .csl-entry}
Constantinou, Anthony C., and Norman E. Fenton. 2012. "Solving the Problem of Inadequate Scoring Rules for Assessing Probabilistic Football Forecast Models." *Journal of Quantitative Analysis in Sports* 8 (1). <https://doi.org/10.1515/1559-0410.1418>.
:::

::: {#ref-constantinou2013 .csl-entry}
Constantinou, Anthony C., and Norman E. Fenton. 2013. "Determining the Level of Ability of Football Teams by Dynamic Ratings Based on the Relative Discrepancies in Scores Between Adversaries." *Journal of Quantitative Analysis in Sports* 9 (1): 37--50. <https://doi.org/10.1515/jqas-2012-0036>.
:::

::: {#ref-covers2025 .csl-entry}
Covers.com. 2025. *Why Massachusetts May Free Some Limited Sports Bettors from "the Box" (Report on a Massachusetts Gaming Commission Staff Analysis of Account Limits)*. Trade-press news article (not peer reviewed), 30 September 2025. <https://www.covers.com/industry/massachusetts-limiting-sports-betting-prediction-markets-exchanges-sharps-box-september-2025>.
:::

::: {#ref-croxson2014 .csl-entry}
Croxson, Karen, and J. James Reade. 2014. "Information and Efficiency: Goal Arrival in Soccer Betting." *The Economic Journal* 124 (575): 62--91. <https://doi.org/10.1111/ecoj.12033>.
:::

::: {#ref-deutscher2018 .csl-entry}
Deutscher, Christian, Bernd Frick, and Marius Ötting. 2018. "Betting Market Inefficiencies Are Short-Lived in German Professional Football." *Applied Economics* 50 (30): 3240--46. <https://doi.org/10.1080/00036846.2017.1418082>.
:::

::: {#ref-diebold1995 .csl-entry}
Diebold, Francis X., and Roberto S. Mariano. 1995. "Comparing Predictive Accuracy." *Journal of Business & Economic Statistics* 13 (3): 253--63. <https://doi.org/10.1080/07350015.1995.10524599>.
:::

::: {#ref-direr2013 .csl-entry}
Direr, Alexis. 2013. "Are Betting Markets Efficient? Evidence from European Football Championships." *Applied Economics* 45 (3): 343--56. <https://doi.org/10.1080/00036846.2011.602010>.
:::

::: {#ref-dixon1997 .csl-entry}
Dixon, Mark J., and Stuart G. Coles. 1997. "Modelling Association Football Scores and Inefficiencies in the Football Betting Market." *Journal of the Royal Statistical Society: Series C (Applied Statistics)* 46 (2): 265--80. <https://doi.org/10.1111/1467-9876.00065>.
:::

::: {#ref-dixonpope2004 .csl-entry}
Dixon, Mark J., and Peter F. Pope. 2004. "The Value of Statistical Forecasts in the UK Association Football Betting Market." *International Journal of Forecasting* 20 (4): 697--711. <https://doi.org/10.1016/j.ijforecast.2003.12.007>.
:::

::: {#ref-elo1978 .csl-entry}
Elo, Arpad E. 1978. *The Rating of Chessplayers, Past and Present*. Arco.
:::

::: {#ref-epstein1969 .csl-entry}
Epstein, Edward S. 1969. "A Scoring System for Probability Forecasts of Ranked Categories." *Journal of Applied Meteorology* 8 (6): 985--87. [https://doi.org/10.1175/1520-0450(1969)008\<0985:ASSFPF\>2.0.CO;2](https://doi.org/10.1175/1520-0450(1969)008<0985:ASSFPF>2.0.CO;2).
:::

::: {#ref-fama1970 .csl-entry}
Fama, Eugene F. 1970. "Efficient Capital Markets: A Review of Theory and Empirical Work." *The Journal of Finance* 25 (2): 383--417. <https://doi.org/10.2307/2325486>.
:::

::: {#ref-feller1968 .csl-entry}
Feller, William. 1968. *An Introduction to Probability Theory and Its Applications, Volume I*. Third. Wiley.
:::

::: {#ref-footballdata .csl-entry}
Football-Data.co.uk. 2026. *Historical Football Results and Betting Odds Data*. Website, accessed 30 November 2026. <https://www.football-data.co.uk/data.php>.
:::

::: {#ref-forrest2005 .csl-entry}
Forrest, David, John Goddard, and Robert Simmons. 2005. "Odds-Setters as Forecasters: The Case of English Football." *International Journal of Forecasting* 21 (3): 551--64. <https://doi.org/10.1016/j.ijforecast.2005.03.003>.
:::

::: {#ref-franck2010 .csl-entry}
Franck, Egon, Erwin Verbeek, and Stephan Nüesch. 2010. "Prediction Accuracy of Different Market Structures---Bookmakers Versus a Betting Exchange." *International Journal of Forecasting* 26 (3): 448--59. <https://doi.org/10.1016/j.ijforecast.2010.01.004>.
:::

::: {#ref-glosten1985 .csl-entry}
Glosten, Lawrence R., and Paul R. Milgrom. 1985. "Bid, Ask and Transaction Prices in a Specialist Market with Heterogeneously Informed Traders." *Journal of Financial Economics* 14 (1): 71--100. <https://doi.org/10.1016/0304-405X(85)90044-3>.
:::

::: {#ref-gneiting2007 .csl-entry}
Gneiting, Tilmann, and Adrian E. Raftery. 2007. "Strictly Proper Scoring Rules, Prediction, and Estimation." *Journal of the American Statistical Association* 102 (477): 359--78. <https://doi.org/10.1198/016214506000001437>.
:::

::: {#ref-goddard2005 .csl-entry}
Goddard, John. 2005. "Regression Models for Forecasting Goals and Match Results in Association Football." *International Journal of Forecasting* 21 (2): 331--40. <https://doi.org/10.1016/j.ijforecast.2004.08.002>.
:::

::: {#ref-goddard2004 .csl-entry}
Goddard, John, and Ioannis Asimakopoulos. 2004. "Forecasting Football Results and the Efficiency of Fixed-Odds Betting." *Journal of Forecasting* 23 (1): 51--66. <https://doi.org/10.1002/for.877>.
:::

::: {#ref-grossman1980 .csl-entry}
Grossman, Sanford J., and Joseph E. Stiglitz. 1980. "On the Impossibility of Informationally Efficient Markets." *The American Economic Review* 70 (3): 393--408. <https://econpapers.repec.org/RePEc:aea:aecrev:v:70:y:1980:i:3:p:393-408>.
:::

::: {#ref-hansen2005 .csl-entry}
Hansen, Peter Reinhard. 2005. "A Test for Superior Predictive Ability." *Journal of Business & Economic Statistics* 23 (4): 365--80. <https://doi.org/10.1198/073500105000000063>.
:::

::: {#ref-harvey2015 .csl-entry}
Harvey, Campbell R., and Yan Liu. 2015. "Backtesting." *The Journal of Portfolio Management* 42 (1): 13--28. <https://doi.org/10.3905/jpm.2015.42.1.013>.
:::

::: {#ref-harvey2016 .csl-entry}
Harvey, Campbell R., Yan Liu, and Heqing Zhu. 2016. "...And the Cross-Section of Expected Returns." *The Review of Financial Studies* 29 (1): 5--68. <https://doi.org/10.1093/rfs/hhv059>.
:::

::: {#ref-harvey1997 .csl-entry}
Harvey, David, Stephen Leybourne, and Paul Newbold. 1997. "Testing the Equality of Prediction Mean Squared Errors." *International Journal of Forecasting* 13 (2): 281--91. <https://doi.org/10.1016/S0169-2070(96)00719-4>.
:::

::: {#ref-hayek1945 .csl-entry}
Hayek, F. A. 1945. "The Use of Knowledge in Society." *The American Economic Review* 35 (4): 519--30. <https://www.jstor.org/stable/1809376>.
:::

::: {#ref-holm1979 .csl-entry}
Holm, Sture. 1979. "A Simple Sequentially Rejective Multiple Test Procedure." *Scandinavian Journal of Statistics* 6 (2): 65--70. <https://www.jstor.org/stable/4615733>.
:::

::: {#ref-hubacek2023 .csl-entry}
Hubáček, Ondřej, and Gustav Šı́r. 2023. "Beating the Market with a Bad Predictive Model." *International Journal of Forecasting* 39 (2): 691--719. <https://doi.org/10.1016/j.ijforecast.2022.02.001>.
:::

::: {#ref-hubacek2019 .csl-entry}
Hubáček, Ondřej, Gustav Šourek, and Filip Železný. 2019. "Exploiting Sports-Betting Market Using Machine Learning." *International Journal of Forecasting* 35 (2): 783--96. <https://doi.org/10.1016/j.ijforecast.2019.01.001>.
:::

::: {#ref-hvattum2010 .csl-entry}
Hvattum, Lars Magnus, and Halvard Arntzen. 2010. "Using ELO Ratings for Match Result Prediction in Association Football." *International Journal of Forecasting* 26 (3): 460--70. <https://doi.org/10.1016/j.ijforecast.2009.10.002>.
:::

::: {#ref-ioannidis2005 .csl-entry}
Ioannidis, John P. A. 2005. "Why Most Published Research Findings Are False." *PLoS Medicine* 2 (8): e124. <https://doi.org/10.1371/journal.pmed.0020124>.
:::

::: {#ref-karlis2003 .csl-entry}
Karlis, Dimitris, and Ioannis Ntzoufras. 2003. "Analysis of Sports Data by Using Bivariate Poisson Models." *Journal of the Royal Statistical Society: Series D (The Statistician)* 52 (3): 381--93. <https://doi.org/10.1111/1467-9884.00366>.
:::

::: {#ref-kaunitz2017 .csl-entry}
Kaunitz, Lisandro, Shenjun Zhong, and Javier Kreiner. 2017. *Beating the Bookies with Their Own Numbers -- and How the Online Sports Betting Market Is Rigged*. arXiv preprint. <https://arxiv.org/abs/1710.02824>.
:::

::: {#ref-ke2017 .csl-entry}
Ke, Guolin, Qi Meng, Thomas Finley, et al. 2017. "LightGBM: A Highly Efficient Gradient Boosting Decision Tree." *Advances in Neural Information Processing Systems 30 (NIPS 2017)*, 3146--54. <https://proceedings.neurips.cc/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html>.
:::

::: {#ref-kelly1956 .csl-entry}
Kelly, J. L., Jr. 1956. "A New Interpretation of Information Rate." *Bell System Technical Journal* 35 (4): 917--26. <https://doi.org/10.1002/j.1538-7305.1956.tb03809.x>.
:::

::: {#ref-koopman2015 .csl-entry}
Koopman, Siem Jan, and Rutger Lit. 2015. "A Dynamic Bivariate Poisson Model for Analysing and Forecasting Match Results in the English Premier League." *Journal of the Royal Statistical Society: Series A (Statistics in Society)* 178 (1): 167--86. <https://doi.org/10.1111/rssa.12042>.
:::

::: {#ref-kuypers2000 .csl-entry}
Kuypers, Tim. 2000. "Information and Efficiency: An Empirical Study of a Fixed Odds Betting Market." *Applied Economics* 32 (11): 1353--63. <https://doi.org/10.1080/00036840050151449>.
:::

::: {#ref-levitt2004 .csl-entry}
Levitt, Steven D. 2004. "Why Are Gambling Markets Organised so Differently from Financial Markets?" *The Economic Journal* 114 (495): 223--46. <https://doi.org/10.1111/j.1468-0297.2004.00207.x>.
:::

::: {#ref-maclean2010 .csl-entry}
MacLean, Leonard C., Edward O. Thorp, and William T. Ziemba. 2010. "Long-Term Capital Growth: The Good and Bad Properties of the Kelly and Fractional Kelly Capital Growth Criteria." *Quantitative Finance* 10 (7): 681--87. <https://doi.org/10.1080/14697688.2010.506108>.
:::

::: {#ref-maher1982 .csl-entry}
Maher, M. J. 1982. "Modelling Association Football Scores." *Statistica Neerlandica* 36 (3): 109--18. <https://doi.org/10.1111/j.1467-9574.1982.tb00782.x>.
:::

::: {#ref-mccullagh1980 .csl-entry}
McCullagh, Peter. 1980. "Regression Models for Ordinal Data." *Journal of the Royal Statistical Society: Series B (Methodological)* 42 (2): 109--27. <https://doi.org/10.1111/j.2517-6161.1980.tb01109.x>.
:::

::: {#ref-moskowitz2021 .csl-entry}
Moskowitz, Tobias J. 2021. "Asset Pricing and Sports Betting." *The Journal of Finance* 76 (6): 3153--209. <https://doi.org/10.1111/jofi.13082>.
:::

::: {#ref-newall2015 .csl-entry}
Newall, Philip W. S. 2015. "How Bookies Make Your Money." *Judgment and Decision Making* 10 (3): 225--31. <https://doi.org/10.1017/S1930297500004630>.
:::

::: {#ref-nosek2018 .csl-entry}
Nosek, Brian A., Charles R. Ebersole, Alexander C. DeHaven, and David T. Mellor. 2018. "The Preregistration Revolution." *Proceedings of the National Academy of Sciences* 115 (11): 2600--2606. <https://doi.org/10.1073/pnas.1708274114>.
:::

::: {#ref-osc2015 .csl-entry}
Open Science Collaboration. 2015. "Estimating the Reproducibility of Psychological Science." *Science* 349 (6251): aac4716. <https://doi.org/10.1126/science.aac4716>.
:::

::: {#ref-politis1994 .csl-entry}
Politis, Dimitris N., and Joseph P. Romano. 1994. "The Stationary Bootstrap." *Journal of the American Statistical Association* 89 (428): 1303--13. <https://doi.org/10.1080/01621459.1994.10476870>.
:::

::: {#ref-pope1989 .csl-entry}
Pope, Peter F., and David A. Peel. 1989. "Information, Prices and Efficiency in a Fixed-Odds Betting Market." *Economica* 56 (223): 323--41. <https://doi.org/10.2307/2554281>.
:::

::: {#ref-romano2005 .csl-entry}
Romano, Joseph P., and Michael Wolf. 2005. "Stepwise Multiple Testing as Formalized Data Snooping." *Econometrica* 73 (4): 1237--82. <https://doi.org/10.1111/j.1468-0262.2005.00615.x>.
:::

::: {#ref-rue2000 .csl-entry}
Rue, Håvard, and Øyvind Salvesen. 2000. "Prediction and Retrospective Analysis of Soccer Matches in a League." *Journal of the Royal Statistical Society: Series D (The Statistician)* 49 (3): 399--418. <https://doi.org/10.1111/1467-9884.00243>.
:::

::: {#ref-shin1991 .csl-entry}
Shin, Hyun Song. 1991. "Optimal Betting Odds Against Insider Traders." *The Economic Journal* 101 (408): 1179--85. <https://doi.org/10.2307/2234434>.
:::

::: {#ref-shin1993 .csl-entry}
Shin, Hyun Song. 1993. "Measuring the Incidence of Insider Trading in a Market for State-Contingent Claims." *The Economic Journal* 103 (420): 1141--53. <https://doi.org/10.2307/2234240>.
:::

::: {#ref-simmons2011 .csl-entry}
Simmons, Joseph P., Leif D. Nelson, and Uri Simonsohn. 2011. "False-Positive Psychology: Undisclosed Flexibility in Data Collection and Analysis Allows Presenting Anything as Significant." *Psychological Science* 22 (11): 1359--66. <https://doi.org/10.1177/0956797611417632>.
:::

::: {#ref-smith2006 .csl-entry}
Smith, Michael A., David Paton, and Leighton Vaughan Williams. 2006. "Market Efficiency in Person-to-Person Betting." *Economica* 73 (292): 673--89. <https://doi.org/10.1111/j.1468-0335.2006.00518.x>.
:::

::: {#ref-snowberg2010 .csl-entry}
Snowberg, Erik, and Justin Wolfers. 2010. "Explaining the Favorite--Long Shot Bias: Is It Risk-Love or Misperceptions?" *Journal of Political Economy* 118 (4): 723--46. <https://doi.org/10.1086/655844>.
:::

::: {#ref-spann2009 .csl-entry}
Spann, Martin, and Bernd Skiera. 2009. "Sports Forecasting: A Comparison of the Forecast Accuracy of Prediction Markets, Betting Odds and Tipsters." *Journal of Forecasting* 28 (1): 55--72. <https://doi.org/10.1002/for.1091>.
:::

::: {#ref-strumbelj2014 .csl-entry}
Štrumbelj, Erik. 2014. "On Determining Probability Forecasts from Betting Odds." *International Journal of Forecasting* 30 (4): 934--43. <https://doi.org/10.1016/j.ijforecast.2014.02.008>.
:::

::: {#ref-strumbelj2010 .csl-entry}
Štrumbelj, Erik, and Marko Robnik Šikonja. 2010. "Online Bookmakers' Odds as Forecasts: The Case of European Soccer Leagues." *International Journal of Forecasting* 26 (3): 482--88. <https://doi.org/10.1016/j.ijforecast.2009.10.005>.
:::

::: {#ref-sullivan1999 .csl-entry}
Sullivan, Ryan, Allan Timmermann, and Halbert White. 1999. "Data-Snooping, Technical Trading Rule Performance, and the Bootstrap." *The Journal of Finance* 54 (5): 1647--91. <https://doi.org/10.1111/0022-1082.00163>.
:::

::: {#ref-thaler1988 .csl-entry}
Thaler, Richard H., and William T. Ziemba. 1988. "Anomalies: Parimutuel Betting Markets: Racetracks and Lotteries." *Journal of Economic Perspectives* 2 (2): 161--74. <https://doi.org/10.1257/jep.2.2.161>.
:::

::: {#ref-thorp2006 .csl-entry}
Thorp, Edward O. 2006. "The Kelly Criterion in Blackjack, Sports Betting, and the Stock Market." In *Handbook of Asset and Liability Management, Volume 1*, edited by Stavros A. Zenios and William T. Ziemba. North-Holland. <https://doi.org/10.1016/S1872-0978(06)01009-X>.
:::

::: {#ref-vlastakis2009 .csl-entry}
Vlastakis, Nikolaos, George Dotsis, and Raphael N. Markellos. 2009. "How Efficient Is the European Football Betting Market? Evidence from Arbitrage and Trading Strategies." *Journal of Forecasting* 28 (5): 426--44. <https://doi.org/10.1002/for.1085>.
:::

::: {#ref-wheatcroft2021 .csl-entry}
Wheatcroft, Edward. 2021. "Evaluating Probabilistic Forecasts of Football Matches: The Case Against the Ranked Probability Score." *Journal of Quantitative Analysis in Sports* 17 (4): 273--87. <https://doi.org/10.1515/jqas-2019-0089>.
:::

::: {#ref-whelan2024 .csl-entry}
Whelan, Karl. 2024. "Risk Aversion and Favourite--Longshot Bias in a Competitive Fixed-Odds Betting Market." *Economica* 91 (361): 188--209. <https://doi.org/10.1111/ecca.12500>.
:::

::: {#ref-white2000 .csl-entry}
White, Halbert. 2000. "A Reality Check for Data Snooping." *Econometrica* 68 (5): 1097--126. <https://doi.org/10.1111/1468-0262.00152>.
:::

::: {#ref-winkelmann2021 .csl-entry}
Winkelmann, Dominik, Christian Deutscher, and Marius Ötting. 2021. "Bookmakers' Mispricing of the Disappeared Home Advantage in the German Bundesliga After the COVID-19 Break." *Applied Economics* 53 (26): 3054--64. <https://doi.org/10.1080/00036846.2021.1873234>.
:::

::: {#ref-wolfers2004 .csl-entry}
Wolfers, Justin, and Eric Zitzewitz. 2004. "Prediction Markets." *Journal of Economic Perspectives* 18 (2): 107--26. <https://doi.org/10.1257/0895330041371321>.
:::

::: {#ref-wunderlich2018 .csl-entry}
Wunderlich, Fabian, and Daniel Memmert. 2018. "The Betting Odds Rating System: Using Soccer Forecasts to Forecast Soccer." *PLOS ONE* 13 (6): e0198668. <https://doi.org/10.1371/journal.pone.0198668>.
:::
:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

[^1]: Version of 1 December 2026. © 2026 Abdelhafid Slamani. This paper and the accompanying documentation are licensed under the Creative Commons Attribution 4.0 International licence (CC BY 4.0), <https://creativecommons.org/licenses/by/4.0/>. The code is released under the MIT licence. Neither licence covers the Football-Data.co.uk data, which are not redistributed (see the Data availability statement). All code, data-processing scripts, aggregate result files and the pre-registration are in the accompanying repository, <https://github.com/slamaniabdelhafid/why-you-cant-win-football-bets> (see the Reproducibility statement). Paper trading only: no real money was wagered at any point.
