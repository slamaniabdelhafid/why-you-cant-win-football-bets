# Roadmap, limitations and blockers

Each phase ends with: tests passing → git commit → project notes updated → report → **wait for approval**.

| Phase | Scope | Exit criteria |
|---|---|---|
| **1 Research & design** ✅ | Environment check, source verification, architecture, roadmap | This document set + audit script committed |
| 2 Data foundation ✅ | Package skeleton, configs, SQLite schema (ledger tables + immutability triggers deferred to Phase 5), football-data ingestion (8 leagues, 2005/06+), normaliser for changing column sets, team aliasing, validation + per-league data-quality report, Elo + rolling-form features, **leakage tests** | `python -m edgelab ingest` builds the DB from scratch; tests green |
| 3 Models & evaluation ✅ | Margin removal (3 methods), market baseline, Elo, Dixon–Coles; walk-forward predictions on development seasons; Brier/log loss/RPS/calibration vs market with bootstrap CIs | Model-vs-market comparison report (honest, whatever it says) |
| 4 Strategy & backtesting ✅ (holdout run once 2026-11-30; see docs/FINAL_RESEARCH_REPORT.md) | Strategy framework, pre-registration YAML, walk-forward backtest, odds-range break-even table, staking comparison + risk of ruin, variants-tried counter, single holdout evaluation | Backtest report + holdout verdict |
| 5 Paper trading | Append-only hash-chained ledger, daily engine, fixtures snapshotting, settlement, CLV, metrics | `python -m edgelab daily` works end to end |
| 6 Interfaces | Telegram reports, Streamlit dashboard, Task Scheduler script | Bot message received; dashboard runs locally |
| 7 Expansion | E1/N1/P1 (already downloaded and audited), more markets, ML models (LightGBM/XGBoost/LR), xG features once history exists, research report | Research report answering §19 |

## Variants-tried tally
| # | Date | What | Data touched |
|---|---|---|---|
| 1 | 2026-11-30 | Descriptive: back every Pinnacle-closing favourite at 1.10–1.30 (no tuning) | 2012/13–2025/26 incl. holdout |
| 2–61 | 2026-11-30 | Phase 3 C4: model value-betting rules at pre-closing odds (56) + 4 no-model baselines | dev 2012/13–2023/24 |
| 62–77 | 2026-11-30 | Phase 3 E6: "market disagreement" rules (16), Holm p ≥ 0.38 | dev 2012/13–2023/24 |
| 78–90 | 2026-11-30 | Phase 3 E7: low-odds (1.10–1.50) rules (13) | dev 2012/13–2023/24 |
| 91–162 | 2026-11-30 | Phase 4 E9: consensus deviation (60 pre-closing + 12 closing-odds reference), SPA p (ROI) = 0.38 | dev 2019/20–2023/24 |

**Total strategy variants tried: 162.** Holdout evaluations: **1** (the single pre-registered run, 2026-11-30: test 1 FAILURE,
test 2 FAILURE, test 3 SUCCESS on CLV; `docs/FINAL_RESEARCH_REPORT.md`). The holdout is now used up and re-locked. Global data-snooping audit over all development
variants (`research/phase4/results/s3_global_spa.md`): ROI SPA p = 0.28, no variant with Holm-significant positive ROI.
Details: `research/EXPERIMENT_LOG.md`.

## Early feasibility facts (Phase 1, descriptive only, not a strategy)
Pinnacle-closing favourites priced 1.10–1.30, top-5 leagues, 2012/13–2025/26: **1,996 matches (~143 per season)**.

| Odds bucket | n | Win rate | Break-even win rate (1/avg odds) | Flat ROI |
|---|---|---|---|---|
| 1.10–1.15 | 381 | 87.4% | 88.7% | −1.5% |
| 1.15–1.20 | 445 | 84.7% | 84.6% | +0.2% |
| 1.20–1.25 | 569 | 80.8% | 81.3% | −0.5% |
| 1.25–1.30 | 601 | 75.7% | 78.1% | −3.1% |

Win rates of 76–87% still lose money overall. The market prices these favourites roughly
correctly. That's the expected starting point, not a conclusion.

**Statistical power (CORRECTED in Phase 3):** Phase 1 stated ≈1,800 bets to detect +2% ROI at odds 1.20.
That used z₀.₉₇₅ only, which corresponds to just **50% power**. At the conventional 80% power the requirement is
n = (z₀.₉₇₅ + z₀.₈₀)² · o²p(1−p) / e² ≈ **3,600 bets** at 1.20 (`research/phase3/results/c5_power.md`). At the
observed ~150 such bets per season (top 5) that's ~25 seasons. **CLV and model-vs-market log loss** are
the faster evidence channels, and even a log-loss gain of 0.002 nats/match needs ~55,000–70,000 matches to detect.

## Known limitations
1. **Pinnacle is gone from football-data.co.uk since mid-Jan 2026.** The live benchmark must use Betfair Exchange / market-average closing.
2. **No odds timestamps** in historical data. Pre-closing odds are "Fri/Tue afternoon", exact time unknown.
3. **fixtures.csv covers only the next round** and is refreshed ~twice a week, so live odds can be days old at kickoff. Our CLV will measure Fri/Tue-odds vs closing, not "bet-time" odds a user could take minutes before kickoff.
4. **Closing O/U 2.5 odds only from 2019/20**, so the O/U development sample is 5 seasons (~9,000 top-5 matches).
5. **xG only from 2026/27**, so it can't be used for training for at least a season.
6. Kickoff times missing before 2019/20, so rest-day features before then are date-based.
7. Mid-season fixture changes and postponements need careful handling (match identity = league + season + home + away).
8. Backtests at closing odds assume you could bet at closing, which is optimistic for a retail bettor whose soft-book accounts may be limited if they win.
9. Daily runs depend on the PC being on at the scheduled time.

## Blockers / things I need from you (none block Phase 2)
* **Telegram:** create a bot via @BotFather and give me (in `.env`) `TELEGRAM_BOT_TOKEN` and your `TELEGRAM_CHAT_ID`. Needed in Phase 6.
* **Optional free API keys** (Phase 5+): football-data.org (better fixtures and rescheduling) and The Odds API (timestamped live odds near kickoff, which means better CLV).
* **Daily run time** for Task Scheduler (suggest 09:00 local).
* **Confirm the holdout** = 2024/25 + 2025/26 (recommended).
