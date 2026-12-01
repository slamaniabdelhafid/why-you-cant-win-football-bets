# Architecture: Football Edge Lab

Design principles: **honesty over output** (no fabricated data, no edge claims without evidence),
**strict time ordering** (nothing after kickoff leaks into a prediction), **append-only records**,
**reproducibility** (versioned configs, fixed seeds, saved results), **small solid core first**.

## 1. Package layout

```
Football/   (repository root)
├── edgelab/                    # the Python package  (python -m edgelab <command>)
│   ├── __main__.py             # CLI: ingest | features | train | evaluate | backtest | daily | report | dashboard
│   ├── config/                 # loaders + schema validation for YAML configs
│   ├── database/               # SQLite connection, schema.sql, migrations, immutability triggers
│   ├── ingestion/              # football_data_results.py, football_data_fixtures.py, openfootball.py
│   ├── preprocessing/          # column normalisation, team-name aliasing, validation, data-quality scores
│   ├── odds/                   # margin removal (proportional / power / Shin), market-probability builder
│   ├── features/               # Elo, rolling form, rest days ... all computed "as of" kickoff
│   ├── models/                 # base interface, market_baseline, elo_model, dixon_coles, (later) ML
│   ├── evaluation/             # Brier, log loss, RPS, calibration, model-vs-market comparison, bootstrap CIs
│   ├── strategies/             # strategy interface + implementations; pre-registration checker
│   ├── backtesting/            # walk-forward engine, bankroll/staking sims, risk of ruin, holdout guard
│   ├── paper_trading/          # ledger (append-only), selection recorder, settlement, CLV
│   ├── notifications/          # telegram.py (reads token from env only)
│   ├── dashboard/              # Streamlit app
│   └── reporting/              # daily/weekly/monthly text + research report builders
├── config/
│   ├── settings.yaml           # paths, leagues, staking, seeds
│   ├── leagues.yaml            # league codes, seasons, enabled flags, data-quality thresholds
│   ├── holdout.yaml            # LOCKED holdout seasons
│   └── strategies/*.yaml       # pre-registered strategies (immutable once evaluated on holdout)
├── data/raw/                   # downloaded CSVs (gitignored, re-downloadable)
├── data/edgelab.sqlite         # database (gitignored)
├── research/                   # audit scripts, experiment outputs, research report
├── docs/                       # DATA_SOURCES.md, ARCHITECTURE.md, ROADMAP.md
├── scripts/                    # Windows Task Scheduler setup (.ps1)
└── tests/                      # unit + integration + leakage tests
```

## 2. Data flow

```
football-data CSVs ──► ingestion ──► preprocessing/validation ──► SQLite (matches, odds)
                                                                      │
                     features (as-of kickoff, chronological) ◄────────┘
                                   │
          models.fit(train ≤ t) ──► predict(match at t) ──► predictions (model prob)
                                                                      │
   odds ──► margin removal ──► market prob ───────────────────────────┤
                                                                      ▼
            evaluation (model vs market: Brier, log loss, calibration)   strategies ──► backtest / paper ledger
                                                                                              │
                                                       settlement + CLV ◄── closing odds ◄────┘
                                                              │
                                              reports ─► Telegram / Streamlit
```

## 3. Database (SQLite): core tables

| Table | Purpose / key fields |
|---|---|
| `leagues` | code (E0…), name, country, enabled, tier |
| `teams`, `team_aliases` | canonical team id; alias → id per source (football-data vs openfootball names) |
| `matches` | id, league, season, kickoff_date, kickoff_time (nullable pre-2019; never imputed as a real time), home_id, away_id, FTHG, FTAG, HT goals, shots, xG (nullable), source, ingested_at |
| `odds` | match_id, source, bookmaker, market (`1X2`, `OU25`), selection, price, **odds_type** (`pre_closing`/`closing`/`live_snapshot`), **observed_at_utc** (NULL unless we observed it live), retrieved_at_utc |
| `ingestion_log` | file, url, sha256, rows, retrieved_at, warnings |
| `data_quality` | league, season, metric, value, pass/fail |
| `model_runs` | model name, version, config hash, git commit, train window, seed, metrics |
| `backtest_bets` | run id, strategy version, match, selection, odds, stake, result, P/L, **rejected selections + reason** |
| `paper_predictions` | **append-only.** All fields from prompt §11 + `row_hash`, `prev_hash` (hash chain) |
| `paper_settlements` | **append-only.** prediction_id, result, P/L, closing odds, CLV, settled_at |

**Immutability:** SQLite `BEFORE UPDATE` / `BEFORE DELETE` triggers on `paper_predictions` and
`paper_settlements` raise an error, and each row carries a SHA-256 hash chained to the previous
row, so tampering is detectable by `edgelab verify-ledger`.

## 4. Key methodological decisions (Phase 1)

### 4.1 Time splits (holdout locked)
| Period | Use |
|---|---|
| 2005/06 – 2011/12 | **Warm-up only.** Builds Elo/form history; no evaluation (no closing odds). |
| 2012/13 – 2023/24 | **Development** for 1X2: model selection, walk-forward, strategy design (Pinnacle closing ≈100%). |
| 2019/20 – 2023/24 | **Development** for O/U 2.5 (closing O/U only exists from 2019/20). |
| **2024/25 – 2025/26** | **LOCKED HOLDOUT.** Only pre-registered strategies, evaluated once, every access logged. Code refuses to load these seasons for evaluation unless `--holdout` is passed together with a registered strategy hash. |
| 2026/27 → | **Live paper trading** (truly unseen, forward). |

Disclosure: during Phase 1, a *descriptive* feasibility count ("back every 1.10–1.30 favourite")
touched 2012/13–2025/26, including the holdout seasons. No parameters were tuned on it. It's
recorded here so it counts toward the variants-tried tally (see ROADMAP).

### 4.2 Market benchmark ("the market")
Priority for the margin-removed benchmark probability:
1. **Pinnacle closing** (2012/13 – Jan 2026), the sharpest widely available line.
2. **Betfair Exchange closing** (2024/25+). Near-zero margin, good sharp proxy after Pinnacle disappeared.
3. **Market-average closing** (2019/20+).

The source used is stored per match. All model-vs-market comparisons use the *same matches*.
Because Pinnacle vanishes from 2026, live benchmarking uses Betfair Exchange/avg closing. This is
a known discontinuity, and we'll measure it on 2024/25 where both exist.

### 4.3 Margin removal
Implement **proportional**, **power**, and **Shin** methods. Default: **Shin** for 1X2 (it accounts
for favourite–longshot bias), proportional for 2-way O/U (Shin ≈ proportional there). Each
benchmark records which method was used; Phase 3 reports sensitivity across methods.

### 4.4 Executable odds in backtests
The benchmark price isn't necessarily a price you could get. Backtests report:
* **A (primary, conservative):** bet at **market-average closing** (2019/20+) or **Pinnacle closing** (2012–2019, labelled).
* **B (sensitivity):** Bet365 closing (a typical soft book a retail bettor uses).
* Max-of-market odds are shown **only** as a labelled "best case with line shopping", never as headline numbers.
* Betfair Exchange prices always have **commission (default 5%)** applied to winnings.

All backtests are stated as using **closing odds** (prompt §10). In live paper trading, bets are taken at
pre-closing snapshot odds, and the closing odds from the results file give **CLV**.

### 4.5 Models (Milestone 1)
* `market_baseline`: Shin-normalised closing probabilities (it's the benchmark, not a betting model).
* `elo`: goal-difference-aware Elo with home advantage, mapped to 1X2 via ordered-logit fitted on training data only.
* `dixon_coles`: Poisson with low-score correlation and exponential time decay, refit on a rolling schedule; gives 1X2 and O/U 2.5 from the score matrix.

All models implement `fit(matches_before_t)` / `predict_proba(match)` and are versioned.

### 4.6 Evaluation
Brier score, log loss, ranked probability score (1X2), reliability curves, calibration slope/intercept,
and **paired bootstrap CIs of (model − market) loss differences** plus Diebold–Mariano-style tests. A model
"beats the market" only if the loss difference is significantly negative out of sample.

### 4.7 Staking and risk
Fixed $5 on $30 (flagged as **≈17% of bankroll per bet, a very high risk level, a research parameter and not a
recommendation**), plus 1% and 2% flat stakes. Monte-Carlo risk of ruin from the empirical bet distribution.
No compounding, martingale or loss recovery. The code has no such option.

### 4.8 Reproducibility
Fixed seeds; each run stores config hash + git commit + data file sha256s; experiment outputs saved
under `research/experiments/<timestamp>_<name>/`.

## 5. Runtime
* Python 3.12 venv at `.venv` (deps in `requirements.txt`, all verified to install on this machine, including LightGBM/XGBoost).
* `python -m edgelab daily`, run by Windows Task Scheduler (the PC must be on; a missed run is caught up on the next run and noted in the report).
* Secrets (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, optional API keys) only in `.env`, never logged.
* No AI APIs at runtime.
