# Data-quality report

Generated 2026-11-30T12:56:13Z by `python -m edgelab validate`.

League-seasons checked: 176. Failed checks: 84 (28 excluding closing-odds coverage).

## Failed checks (excluding expected low closing-odds coverage)

| league | season | check | value | detail |
|---|---|---|---|---|
| D1 | 1516 | implausible_overround_bbavg_pre_ou | 1 | median booksum 1.0592 |
| D1 | 1718 | implausible_overround_bbavg_pre_ou | 5 | median booksum 1.0545 |
| D1 | 1819 | implausible_overround_bbavg_pre_ou | 2 | median booksum 1.0558 |
| E0 | 1415 | implausible_overround_bbavg_pre_ou | 1 | median booksum 1.0562 |
| E0 | 2122 | shots_on_target_gt_shots | 1 |  |
| E1 | 2425 | shots_on_target_gt_shots | 1 |  |
| E1 | 2526 | implausible_overround_pin_close_1x2 | 1 | median booksum 1.0340 |
| E1 | 2526 | implausible_overround_bfe_close_1x2 | 1 | median booksum 1.0071 |
| E1 | 2526 | implausible_overround_pin_close_ou | 3 | median booksum 1.0332 |
| E1 | 2526 | implausible_overround_avg_close_ou | 2 | median booksum 1.0676 |
| F1 | 1617 | implausible_overround_bbavg_pre_ou | 1 | median booksum 1.0597 |
| F1 | 1718 | implausible_overround_bbavg_pre_ou | 2 | median booksum 1.0585 |
| F1 | 1920 | n_matches | 279 | expected 380 (20 teams) |
| F1 | 2425 | implausible_overround_bfe_close_1x2 | 1 | median booksum 1.0057 |
| I1 | 2526 | implausible_overround_avg_pre_1x2 | 1 | median booksum 1.0642 |
| I1 | 2627 | shots_on_target_gt_shots | 1 |  |
| N1 | 1314 | implausible_overround_bbavg_pre_ou | 1 | median booksum 1.0699 |
| N1 | 1516 | implausible_overround_bbavg_pre_ou | 1 | median booksum 1.0680 |
| N1 | 1617 | implausible_overround_bbavg_pre_ou | 1 | median booksum 1.0658 |
| N1 | 1718 | implausible_overround_bbavg_pre_ou | 2 | median booksum 1.0658 |
| N1 | 1819 | implausible_overround_bbavg_pre_ou | 4 | median booksum 1.0622 |
| N1 | 1920 | n_matches | 232 | expected 306 (18 teams) |
| N1 | 2526 | implausible_overround_bfe_close_1x2 | 1 | median booksum 1.0078 |
| P1 | 1617 | implausible_overround_bbavg_pre_ou | 1 | median booksum 1.0635 |
| P1 | 1718 | implausible_overround_bbavg_pre_ou | 1 | median booksum 1.0648 |
| P1 | 1819 | implausible_overround_bbavg_pre_ou | 1 | median booksum 1.0602 |
| SP1 | 1819 | implausible_overround_bbavg_pre_ou | 2 | median booksum 1.0543 |
| SP1 | 2526 | implausible_overround_avg_close_1x2 | 1 | median booksum 1.0607 |

## Closing 1X2 coverage (best of Pinnacle / market average) below threshold

| league | season | coverage | source |
|---|---|---|---|
| D1 | 0506 | 0.00 | pinnacle |
| D1 | 0607 | 0.00 | pinnacle |
| D1 | 0708 | 0.00 | pinnacle |
| D1 | 0809 | 0.00 | pinnacle |
| D1 | 0910 | 0.00 | pinnacle |
| D1 | 1011 | 0.00 | pinnacle |
| D1 | 1112 | 0.00 | pinnacle |
| E0 | 0506 | 0.00 | pinnacle |
| E0 | 0607 | 0.00 | pinnacle |
| E0 | 0708 | 0.00 | pinnacle |
| E0 | 0809 | 0.00 | pinnacle |
| E0 | 0910 | 0.00 | pinnacle |
| E0 | 1011 | 0.00 | pinnacle |
| E0 | 1112 | 0.00 | pinnacle |
| E1 | 0506 | 0.00 | pinnacle |
| E1 | 0607 | 0.00 | pinnacle |
| E1 | 0708 | 0.00 | pinnacle |
| E1 | 0809 | 0.00 | pinnacle |
| E1 | 0910 | 0.00 | pinnacle |
| E1 | 1011 | 0.00 | pinnacle |
| E1 | 1112 | 0.00 | pinnacle |
| F1 | 0506 | 0.00 | pinnacle |
| F1 | 0607 | 0.00 | pinnacle |
| F1 | 0708 | 0.00 | pinnacle |
| F1 | 0809 | 0.00 | pinnacle |
| F1 | 0910 | 0.00 | pinnacle |
| F1 | 1011 | 0.00 | pinnacle |
| F1 | 1112 | 0.00 | pinnacle |
| I1 | 0506 | 0.00 | pinnacle |
| I1 | 0607 | 0.00 | pinnacle |
| I1 | 0708 | 0.00 | pinnacle |
| I1 | 0809 | 0.00 | pinnacle |
| I1 | 0910 | 0.00 | pinnacle |
| I1 | 1011 | 0.00 | pinnacle |
| I1 | 1112 | 0.00 | pinnacle |
| N1 | 0506 | 0.00 | pinnacle |
| N1 | 0607 | 0.00 | pinnacle |
| N1 | 0708 | 0.00 | pinnacle |
| N1 | 0809 | 0.00 | pinnacle |
| N1 | 0910 | 0.00 | pinnacle |
| N1 | 1011 | 0.00 | pinnacle |
| N1 | 1112 | 0.00 | pinnacle |
| P1 | 0506 | 0.00 | pinnacle |
| P1 | 0607 | 0.00 | pinnacle |
| P1 | 0708 | 0.00 | pinnacle |
| P1 | 0809 | 0.00 | pinnacle |
| P1 | 0910 | 0.00 | pinnacle |
| P1 | 1011 | 0.00 | pinnacle |
| P1 | 1112 | 0.00 | pinnacle |
| SP1 | 0506 | 0.00 | pinnacle |
| SP1 | 0607 | 0.00 | pinnacle |
| SP1 | 0708 | 0.00 | pinnacle |
| SP1 | 0809 | 0.00 | pinnacle |
| SP1 | 0910 | 0.00 | pinnacle |
| SP1 | 1011 | 0.00 | pinnacle |
| SP1 | 1112 | 0.00 | pinnacle |

## Mean odds coverage by league (all seasons)

```
check_name  coverage_avg_close_1x2  coverage_avg_close_ou  coverage_avg_pre_1x2  coverage_avg_pre_ou  coverage_b365_close_1x2  coverage_bbavg_pre_1x2  coverage_bbavg_pre_ou  coverage_bfe_close_1x2  coverage_pin_close_1x2  coverage_pin_close_ou  coverage_pin_pre_1x2
league                                                                                                                                                                                                                                                                   
D1                            0.36                   0.36                  0.36                 0.36                     0.36                    0.64                   0.64                    0.13                    0.61                   0.29                  0.61
E0                            0.36                   0.36                  0.36                 0.36                     0.36                    0.64                   0.64                    0.13                    0.62                   0.30                  0.62
E1                            0.36                   0.36                  0.36                 0.36                     0.36                    0.64                   0.64                    0.13                    0.61                   0.29                  0.61
F1                            0.36                   0.36                  0.36                 0.36                     0.36                    0.64                   0.64                    0.13                    0.61                   0.29                  0.61
I1                            0.36                   0.36                  0.36                 0.36                     0.36                    0.64                   0.64                    0.13                    0.61                   0.30                  0.61
N1                            0.36                   0.36                  0.36                 0.36                     0.36                    0.64                   0.64                    0.13                    0.61                   0.29                  0.60
P1                            0.36                   0.36                  0.36                 0.36                     0.36                    0.64                   0.64                    0.13                    0.61                   0.30                  0.61
SP1                           0.36                   0.36                  0.36                 0.36                     0.36                    0.64                   0.64                    0.13                    0.61                   0.29                  0.61
```
