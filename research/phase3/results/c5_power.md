# C5: power analysis

α = 0.05 two-sided, power = 0.80 → (z₀.₉₇₅ + z₀.₈₀)² = 7.85.

## 1. Bets needed to detect a flat-stake ROI edge at fixed odds (independent bets)

| odds | break-even win rate | n for +1% | n for +2% | n for +5% |
|---|---|---|---|---|
| 1.10 | 90.9% | 7,135 | 1,601 | 165 |
| 1.20 | 83.3% | 15,062 | 3,603 | 494 |
| 1.30 | 76.9% | 22,989 | 5,604 | 824 |
| 1.50 | 66.7% | 38,844 | 9,607 | 1,483 |
| 2.00 | 50.0% | 78,481 | 19,614 | 3,132 |
| 3.00 | 33.3% | 157,755 | 39,629 | 6,428 |
| 5.00 | 20.0% | 316,302 | 79,658 | 13,021 |

## 2. Candidate bet sets from C4 (threshold 0.02, Pinnacle pre-closing price)

σ_R = observed SD of flat-stake returns; bets/season = development-period average (top 5).

| market | model | bets | bets/season | avg odds | σ_R | n for +1% | +2% | +5% | years to +2% | sd(fair CLV) | n to detect CLV +1% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1X2 | elo_pi | 23,940 | 1,995 | 4.37 | 1.79 | 251,910 | 62,977 | 10,076 | 31.6 | 0.093 | 680 |
| 1X2 | dc | 25,153 | 2,096 | 5.15 | 1.99 | 310,747 | 77,687 | 12,430 | 37.1 | 0.104 | 843 |
| 1X2 | lgbm | 23,134 | 1,928 | 4.57 | 1.81 | 256,000 | 64,000 | 10,240 | 33.2 | 0.098 | 749 |
| 1X2 | ens | 22,693 | 1,891 | 4.91 | 1.92 | 288,496 | 72,124 | 11,540 | 38.1 | 0.102 | 815 |
| OU25 | dc | 5,782 | 1,156 | 2.12 | 1.05 | 85,781 | 21,445 | 3,431 | 18.5 | 0.071 | 394 |
| OU25 | lgbm | 5,783 | 1,157 | 2.36 | 1.15 | 103,241 | 25,810 | 4,130 | 22.3 | 0.078 | 480 |
| OU25 | ens | 4,964 | 993 | 2.34 | 1.13 | 100,744 | 25,186 | 4,030 | 25.4 | 0.078 | 477 |

## 3. Matches needed to detect a log-loss improvement over the market

Per-match SD of the log-loss difference (model − market) and the matchweek design effect come from `c5_ld_sd.csv` (research/phase3/c5_ld_sd.py).

| market | model | sd(d) | design effect | n for Δ=0.001 | n for Δ=0.002 | n for Δ=0.005 |
|---|---|---|---|---|---|---|
| 1X2 | elo | 0.1830 | 1.05 | 276,715 | 69,179 | 11,069 |
| 1X2 | pi | 0.1917 | 1.04 | 298,927 | 74,732 | 11,957 |
| 1X2 | elo_pi | 0.1822 | 1.05 | 274,602 | 68,651 | 10,984 |
| 1X2 | dc | 0.1780 | 1.07 | 266,973 | 66,743 | 10,679 |
| 1X2 | lr | 0.1605 | 1.12 | 226,019 | 56,505 | 9,041 |
| 1X2 | lgbm | 0.1652 | 1.07 | 228,259 | 57,065 | 9,130 |
| 1X2 | ens | 0.1586 | 1.09 | 214,248 | 53,562 | 8,570 |
| OU25 | dc | 0.1393 | 0.96 | 146,400 | 36,600 | 5,856 |
| OU25 | lr | 0.1454 | 0.86 | 142,416 | 35,604 | 5,697 |
| OU25 | lgbm | 0.1306 | 0.97 | 130,040 | 32,510 | 5,202 |
| OU25 | ens | 0.1116 | 0.88 | 85,917 | 21,479 | 3,437 |
