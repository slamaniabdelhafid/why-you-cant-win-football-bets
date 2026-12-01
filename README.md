<!-- AUTO-GENERATED from paper/readme/README.template.md by paper/scripts/make_showcase.py. Do not edit. -->
<p align="center">
  <img src="assets/hero.svg" width="100%" alt="This is exactly why you can't win at football bets. A pre-registered research paper: 8 leagues, 62,905 matches, 162 strategies tested.">
</p>

<p align="center">
  <a href="paper/main.pdf"><img alt="Research paper (PDF)" src="https://img.shields.io/badge/Research_paper-PDF-e8473d?style=flat-square"></a>
  <a href="docs/PREREGISTRATION.md"><img alt="Pre-registered" src="https://img.shields.io/badge/Pre--registered-hash--frozen-46b585?style=flat-square"></a>
  <a href="LICENSE"><img alt="Code licence: MIT" src="https://img.shields.io/badge/Code-MIT-1f6feb?style=flat-square"></a>
  <a href="LICENSE-DOCS.md"><img alt="Paper and docs licence: CC BY 4.0" src="https://img.shields.io/badge/Docs-CC_BY_4.0-f2c230?style=flat-square"></a>
  <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-3776ab?style=flat-square">
  <img alt="Tests passing" src="https://img.shields.io/badge/Tests-passing-46b585?style=flat-square">
</p>

**We tried to beat the bookmakers with free data and every trick in the literature. Here is exactly why we couldn't,
and why you can't either.** Twelve seasons of development, 162 strategy variants, a pre-registration frozen by
cryptographic hash, and two seasons of matches the models had never seen, opened exactly once. The bookmakers won the
game where it counts: nothing we built made a significant profit.

---

## 📄 The paper

> **Can Free Data Beat the Football Betting Market? A Pre-Registered Evaluation of Forecasting Models and
> Price-Dispersion Strategies**<br>
> Abdelhafid Slamani (2026) · working paper

Rating, goal and machine-learning models were built from free results and odds for 8 European leagues and
compared with the closing odds on 21,733 development matches. Every one of them lost to the market. Three tests
were then pre-registered and run once on a locked holdout (2024/25–2025/26). Two failed. The third found closing-line
value of +1.19%, but almost all of it came from one bookmaker in one season, and none of the tests produced a
statistically significant profit.

<p align="center">
  <a href="paper/main.pdf"><img alt="Read the paper" src="https://img.shields.io/badge/%F0%9F%93%84_Read_the_paper-PDF-e8473d?style=for-the-badge"></a>
</p>

---

## ⚽ Full-time result

<p align="center">
  <img src="assets/scoreboard.svg" width="100%" alt="Scoreboard: Bettor 1, Bookmaker 2. Test 1 failure, test 2 failure, test 3 success under review.">
</p>

| Pre-registered holdout test | Result | Verdict |
|---|---|---|
| **1. Do the models add information to the closing odds?** | blend weight b = −0.23 (95% CI −0.49 to +0.02) | 🟥 FAILURE |
| **2. Back outcomes the market likes more than our model** | closing-line value −3.1% over 352 bets | 🟥 FAILURE |
| **3. Take soft-bookmaker prices above the margin-free consensus** | closing-line value +1.19% (95% CI +0.75% to +1.58%) over 1,373 bets; profit +2.0%, not significant | 🟩 SUCCESS, 📺 under VAR review |

**The match report, in five lines**

1. **The market knows more.** All 7 models were less accurate than the closing odds, by +0.0150 to +0.0214 nats of log loss per match.
2. **No strategy survives the snooping check.** Across 162 variants, Hansen's SPA test gives p = 0.277.
3. **Profit is noise; CLV is signal.** Test 2 made +7.2% profit on the holdout while losing −3.1% to the closing line.
4. **The one surviving edge is suspect.** 90% of test 3's value came from one bookmaker quoted only in 2024/25. Without it: +0.3%.
5. **The stake kills you first.** $5 bets on a $30 bankroll went bust under every strategy, even the one with an edge.

---

## 🟥 The reasons you lose

### 1. The closing line knows more than any model built from free data

<img src="assets/fig_models_vs_market.png" width="100%" alt="Bar chart: all 7 models have a positive log-loss gap against the closing odds; none beats the market.">

Elo, pi-ratings, Dixon–Coles, logistic regression, LightGBM and an ensemble of all of them: every model sits on the
losing side of the line. The best, the ensemble, is still +0.0158 nats per match worse than the margin-free closing
odds over 21,733 matches. On the holdout, the optimal weight on the model in a blend with the market was
b = −0.23, so the market was better off ignoring it.

### 2. When your model disagrees with the market, the market is right

<img src="assets/fig_model_disagrees.png" width="100%" alt="Line chart: closing-line value falls as the model's claimed edge grows.">

Betting whenever the ensemble thinks a price is too long gives closing-line value of −3.6%
(26,604 bets). Insist on a 10-point "edge" and it gets *worse*: −4.3%. In 56 of the
56 model-versus-market variants we tried, the whole confidence interval is below zero. A big
disagreement most likely means the model is missing something the market has already priced in, such as team news.

### 3. Profit can lie: the +7.2% strategy that was really losing

<img src="assets/fig_profit_lies.png" width="100%" alt="Scatter plot of ROI against closing-line value; test 2 sits in the trap zone with positive ROI and negative CLV.">

Test 2 backed outcomes the market rated far above our model. On the holdout it returned +7.2%, which looks like a
winner. But its prices were −3.1% worse than the closing line, and the profit's confidence interval runs from
−3.1% to +17.4%. Over a few hundred bets, ROI is dominated by luck. Closing-line value needs far fewer
bets to tell skill from noise, and it said: losing.

### 4. The 1.10–1.30 "safe favourite" trap

<img src="assets/fig_favourite_trap.png" width="100%" alt="Favourites at odds 1.10 to 1.30 win most of the time but return negative ROI.">

Heavy favourites feel safe, and they do win: 81% of the time across 1,791 development bets. But at those
odds you need to win 83% just to break even. The result is −1.8% at the sharpest closing prices
and −6.3% (95% CI −10.1% to −2.6%) at a typical bookmaker's closing price. Low odds do
not mean low risk. They mean the margin is hidden inside a high win rate.

### 5. The bookmaker's margin

<img src="assets/fig_margin.png" width="100%" alt="Backing every outcome loses about the size of the bookmaker's margin.">

Odds are not fair probabilities: they include the bookmaker's cut. Back every match-result outcome at the sharpest
bookmaker's prices and you lose −3.5% (65,127 bets). At average prices it is
−5.4%. That is the hill you have to climb before skill even enters the game.

### 6. Bankroll maths: $5 on $30 goes bust even with an edge

<img src="assets/fig_house_always_wins.png" width="100%" alt="Bankroll paths: the five-dollar stake goes bust within a few dozen bets; the one-percent stake survives.">

Take the only strategy that beat the closing line. Staking $5 a bet (16.7% of the bankroll), the real
holdout sequence went bust after 18 bets, and 82.1% of the Monte Carlo runs went
bust too. Staking 1% of the bankroll, the same bets ended at $38.30. For an edge this size the
growth-optimal (Kelly) stake is about 0.75% of the bankroll. Big stakes don't speed up a small edge; they
end the game before it shows.

### 7. The one edge that survived came from one bookmaker in one season

<img src="assets/fig_one_bookmaker.png" width="100%" alt="Test 3 closing-line value by bookmaker: 1xBet carries the signal; all other bookmakers together are near zero.">

Test 3 passed its pre-registered test, so it stands. But 60% of its bets, and 90% of
its total closing-line value, were priced by one bookmaker, 1xBet. In the data, 1xBet is quoted in 97% of
2024/25 matches and 0% of 2025/26 matches. All the other bookmakers together gave +0.3%
(95% CI −0.4% to +1.0%), and the development signal did not replicate. The source files carry no
timestamps, so if that bookmaker's "pre-closing" quotes were recorded later than the others', the edge would be a
data-recording artifact rather than something a bettor could have taken.

---

## 🔬 How we tested it: the VAR check

Most "winning systems" are tested on the same data they were tuned on. This project used the rules of empirical
finance:

- **Pre-registration.** The hypotheses, metrics, thresholds and failure conditions were written down and committed
  *before* the holdout was opened ([`docs/PREREGISTRATION.md`](docs/PREREGISTRATION.md)).
- **Frozen code.** The holdout runner checks SHA-256 hashes of every file in the pipeline and refuses to run if
  anything changed.
- **One shot.** The holdout seasons were locked in configuration, unlocked once, run once, and locked again. Every
  access is logged in [`research/holdout_access.log`](research/holdout_access.log).
- **Counting every attempt.** All 162 strategy variants tried in development were counted and corrected for data
  snooping (White's Reality Check, Hansen's SPA, Holm).

```mermaid
flowchart LR
    A["Development<br/>2012/13 to 2023/24<br/>models + 162 variants"] --> B["Pre-registration<br/>commit 550ac31"]
    B --> C["Code frozen<br/>SHA-256 hashes"]
    C --> D["Holdout unlocked once<br/>2024/25 + 2025/26"]
    D --> E["3 tests run<br/>2 FAIL · 1 PASS"]
    E --> F["Re-locked<br/>commit 80b0cea"]
    F --> G["Next: new seasons<br/>2026/27+ pre-registered"]
```

The commit hashes cited in the paper refer to the author's private archive repository, which keeps the full history
and can be shared with reviewers on request. This public repository is a snapshot with a fresh history. A follow-up
test on new seasons is already pre-registered in
[`docs/PREREGISTRATION_2627_CALIBRATION.md`](docs/PREREGISTRATION_2627_CALIBRATION.md).

---

## 📊 Data

- **Source:** [Football-Data.co.uk](https://www.football-data.co.uk/data.php): results and bookmaker odds for
  8 leagues (England 1–2, Spain, Italy, Germany, France, Netherlands and Portugal), 176
  league-seasons, 62,905 matches.
- **Splits:** warm-up 2005/06–2011/12, development 2012/13–2023/24, locked holdout 2024/25–2025/26.
- **Data notice:** the data are **not included and not redistributed**. The site's terms allow use by private
  individuals for league match prediction only, with no commercial use and no redistribution. The download script
  fetches the files directly from the source, and you use them under the source's terms. The committed result files
  are aggregates only (scores, test statistics, intervals, counts, simulation summaries); none contains bookmaker
  prices.

---

## 🛠️ Reproduce it

Python 3.12 is required. Run everything from the repository root.

**Windows** (tested):

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHONUTF8 = "1"
.venv\Scripts\python.exe -m edgelab ingest --fetch      # download the data (about one request per second)
.venv\Scripts\python.exe -m edgelab validate
.venv\Scripts\python.exe -m pytest -q                   # tests
```

**Linux / macOS** (not tested yet):

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
export PYTHONUTF8=1
.venv/bin/python -m edgelab ingest --fetch
.venv/bin/python -m edgelab validate
.venv/bin/python -m pytest -q
```

**Rebuild the results and the paper:**

1. **Phase 3 (models).** In `research/phase3/`, run `c2_ratings.py`, `c2_dixon_coles.py` and `c2_ml.py` first (they
   build the feature caches). Then run `c1_margin_removal.py`, `c3_compare.py`, `c4_clv.py`, `c5_power.py`,
   `c5_ld_sd.py`, `c6_diagnostics.py`, `c6_e8_preclose_info.py` and `c6_iterations.py`.
2. **Phase 4 (strategies).** In `research/phase4/`, run `s2_consensus.py`, `s2b_clv_robustness.py`, `s3_backtest.py`
   and `s3_global_spa.py`.
3. **Paper.** In `paper/scripts/`, run `python run_all.py --with-data --pdf`. It regenerates every number, table,
   figure, this README and its images, then cross-checks them all against the result files. The PDF step needs
   `pdflatex` and `bibtex` (MiKTeX or TeX Live).

The holdout has been used and cannot be re-run. Its per-bet tables contain bookmaker prices, so they are not
distributed. `research/phase4/rebuild_bet_tables.py` regenerates them from the downloaded data and checks them
against the published SHA-256 hashes. The paper's Data availability statement has the details.

---

## 🗂️ Repository structure

```
├── paper/                 the paper: LaTeX sources, main.pdf, HTML/Markdown builds
│   ├── scripts/           generate every number, table, figure and this README; cross-check
│   └── readme/            README template (numbers filled in from result files)
├── edgelab/               Python package: ingestion, margin removal, models, backtester, statistics, holdout gate
├── research/
│   ├── phase3/            model development scripts and aggregate results
│   ├── phase4/            strategy search, backtests, holdout runner, results
│   └── prereg_2627/       power analysis for the 2026/27 pre-registration
├── docs/                  pre-registrations, phase reports, final report, maths, literature review
├── config/                settings, leagues, holdout lock
├── tests/                 unit, integration and leakage tests
└── assets/                README images (generated)
```

---

## 📚 Cite this work

Citation metadata is in [`CITATION.cff`](CITATION.cff); GitHub's "Cite this repository" button uses it.

```bibtex
@techreport{slamani2026freedata,
  author = {Slamani, Abdelhafid},
  title  = {Can Free Data Beat the Football Betting Market? A Pre-Registered Evaluation of
            Forecasting Models and Price-Dispersion Strategies},
  year   = {2026},
  type   = {Working paper},
  url    = {https://github.com/slamaniabdelhafid/why-you-cant-win-football-bets}
}
```

---

## ⚠️ Disclaimer and responsible gambling

This is research, carried out with **paper trading only**: no real money was wagered. Nothing here is betting advice,
and nothing here is a system for winning.

Gambling can cause serious financial, personal and health harm. If gambling is affecting you or someone close to you,
free and confidential help is available from national gambling-support services and helplines in most countries.

---

## Licence

- **Code:** MIT ([`LICENSE`](LICENSE)), © 2026 Abdelhafid Slamani.
- **Paper and documentation:** Creative Commons Attribution 4.0 International ([`LICENSE-DOCS.md`](LICENSE-DOCS.md)).
- **Data:** excluded from both licences. Download it from Football-Data.co.uk under that site's terms.
