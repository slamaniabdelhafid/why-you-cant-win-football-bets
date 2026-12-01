# Data-Source Registry

Every entry here was tested on **2026-11-30** by downloading real files. Coverage numbers come
from `research/phase1_data_audit.py` → `research/phase1_coverage.csv` (176 files, 8 leagues,
2005/06–2026/27). Re-run that script to refresh them.

Status legend: ✅ verified working · ⚠️ works with caveats · 🔑 needs a free key from you · ❌ unavailable/blocked

---

## 1. football-data.co.uk: historical results + odds ✅ (primary)

| Item | Detail |
|---|---|
| URL pattern | `https://www.football-data.co.uk/mmz4281/{SSSS}/{DIV}.csv` (e.g. `2526/E0.csv`) |
| Leagues verified | E0 (Premier League), SP1 (La Liga), I1 (Serie A), D1 (Bundesliga), F1 (Ligue 1); expansion: E1 (Championship), N1 (Eredivisie), P1 (Portugal) |
| Seasons verified | 2005/06 → 2026/27 (current season file is updated within ~1 day of matches) |
| Format | CSV. Newer files UTF-8 with BOM; older ones ASCII/latin-1. Pre-2019 files: no `Time` column; some use 2-digit years (`18/08/12`). Column set **changes between seasons**, so the parser must be column-tolerant. |
| Update frequency | Current-season file updated around twice a week |
| Licensing / terms | Free to download; no API key. Disclaimer: informational use, user responsible for local gambling law, 18+. No explicit redistribution licence → **we do not redistribute the raw files** (they're gitignored and re-downloaded). Polite access: ≥1 s between requests, cache locally, only re-fetch the current season. |
| Integrity checks run | 0 unparseable dates, 0 duplicate fixtures, 0 odds ≤ 1.0 in the closing-1X2 sets, a handful (≤3 per set) of rows with implausible overround (to be flagged and excluded by validation). |

### Column coverage (fraction of rows with all fields present; top-5 leagues)

| Field group | Columns | Available |
|---|---|---|
| Result | FTHG, FTAG, FTR | all seasons, ~100% |
| Kickoff time | Time | 2019/20+ only (date only before) |
| Shots / shots on target | HS, AS, HST, AST | all seasons for E0/SP1/I1/F1; D1 from 2006/07. N1/P1 only from 2017/18 |
| **Expected goals** | HxG, AxG | **2026/27 only** (new this season), so not usable for training yet |
| **Pinnacle closing 1X2** | PSCH/PSCD/PSCA | **2012/13 – 2024/25 ≈100%; 2025/26 ≈50% (stops mid-Jan 2026); 2026/27 absent** |
| Pinnacle pre-closing 1X2 | PSH/PSD/PSA | same as above |
| Market avg / max / Bet365 closing 1X2 | AvgC*, MaxC*, B365C* | 2019/20+ ≈100% |
| Betfair Exchange closing 1X2 | BFEC* | 2024/25+ (≈93–100%) |
| Pinnacle closing O/U 2.5 | PC>2.5, PC<2.5 | 2019/20 – 2024/25 ≈97–100%; 2025/26 ≈50%; 2026/27 absent |
| Market avg closing O/U 2.5 | AvgC>2.5, AvgC<2.5 | 2019/20+ ≈100% |
| Pre-closing O/U 2.5 (BetBrain avg) | BbAv>2.5 | 2005/06 – 2018/19 (**pre-closing, not closing**) |
| Asian handicap | AHh, …AHH/AHA | 2019/20+ (not used in Milestone 1) |

Median closing overround (margin), all seasons: Pinnacle 1X2 ≈ **2.3%** (top-5) / 2.7–3.0% (E1, N1, P1);
Betfair Exchange ≈ **0.5%** (before exchange commission, which is typically 2–5% on net winnings
and **must be applied**).

### Odds timing semantics (important)
* Columns **without** `C` are **pre-closing** odds. Per the site's notes they're collected *Friday
  afternoon for weekend games, Tuesday afternoon for midweek games*. The exact timestamp isn't given.
* Columns **with** `C` are **closing** odds. Again, no timestamp.
* We store both as-is, labelled `odds_type = 'pre_closing' | 'closing'`, with `timestamp = NULL`.
  We never invent a timestamp.

## 2. football-data.co.uk `fixtures.csv`: upcoming round + pre-closing odds ✅⚠️

| Item | Detail |
|---|---|
| URL | `https://www.football-data.co.uk/fixtures.csv` |
| Content | Only the **current/next round** (on 2026-11-30 it held 26–30 Nov, 175 matches, 18 divisions incl. all top-5) |
| Odds | Pre-closing 1X2, O/U 2.5 and AH from B365, Betfred, BetVictor, Bet&Win, Paddy Power, Skybet, Max, Avg, **Betfair Exchange**. **No Pinnacle.** Closing columns are empty. |
| Team names | Same naming as the results files (verified: no unmatched E0 names) |
| Limitations | It doesn't look ahead beyond the next round, and it's updated only around twice a week, so the odds can be days old at kickoff. |
| Our usage | Daily engine snapshots it, storing **our retrieval UTC timestamp** and labelling the odds as "source-collected Fri/Tue afternoon, exact time unknown". Closing odds for CLV come later from the results file (`B365C`, `AvgC`, `BFEC`). |

## 3. openfootball / football.json (GitHub) ✅⚠️ (fixture-discovery fallback)

| Item | Detail |
|---|---|
| URL | `https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/{en.1,es.1,it.1,de.1,fr.1}.json` |
| Content | Full-season schedule (380 EPL matches), date, local time, round. Community maintained. |
| Limitations | Scores lag (50 of ~120 played EPL matches had scores); rescheduled dates may lag; different team-name spellings ("Arsenal FC") need a mapping table. No odds. |
| Licence | Public domain (CC0) per the openfootball project |
| Usage | Fallback/look-ahead for "upcoming matches" only. Never a source of results or odds. |

## 4. football-data.org API 🔑

Unauthenticated `/v4/competitions` works (listing). Match endpoints return **403 without a key**.
The free tier (registration required) covers top-5 leagues with rate limits. This is optional and
improves fixture discovery and rescheduling accuracy. **You'd need to register and put the key in `.env`.**

## 5. The Odds API 🔑

Returns `401 MISSING_KEY` without a key. It has a free tier with a limited monthly request quota
(quota not verified until a key exists). It would give genuinely timestamped live odds snapshots, including
closer-to-kickoff odds, which would make CLV measurement much better than relying on the Fri/Tue
fixtures.csv. Optional; Phase 5+. **Needs your key.**

## 6. ClubElo API ❌ (blocked in this environment)

`api.clubelo.com` connections were aborted by the sandbox network proxy during testing, so it's
**untested**. It isn't required: we compute our own Elo from results. Could be re-tested later as an
external benchmark.

## 7. Not used / rejected for now

* **Understat / FBref / Sofascore scraping (xG etc.)**: terms of service restrict automated
  scraping, so we don't use them. football-data.co.uk now ships xG (2026/27+), which we'll use once
  enough history accumulates.
* **Kaggle datasets**: possible later for history, but only with a permissive licence. Not needed for Milestone 1.
* **Bookmaker sites/APIs**: excluded by project rules (no automated interaction with bookmakers).
