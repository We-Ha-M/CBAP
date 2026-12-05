# Contract Ablation Summary

Mechanism ablation: actions, stage schedule and budgets are fixed and the contract mechanism is replaced.  Action-collection ablation: the contract mechanism is fixed and actions are removed.  `Gained`/`Lost` count root cases solved by the variant but not by the reference, and conversely.  `Violating steps` are accepted steps that fail the contract inequality `actual >= eta (E - loss)`; `Bound violations` are single-merit segments on which the a posteriori bound of Corollary 1 is false.

Cross-check: 990 reference rows compared with the baseline run, 0 mismatches.

## A1. Mechanism ablation, baseline suite (500 calls)

| Method | Mechanism | Root success | Gained | Lost | Median residual | Median budget | Traps | Diverged/escaped | Accepted steps | Rejected trials | Violating steps | Merit increases | Segments | Bound violations |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| l3_lm | contract | 27/62 (43.5%) | 0 | 0 | 5.58e-07 | 56.0 | 13 | 2 | 2066 | 10585 | 0 | 0 | 62 | 0 |
| l3_lm | descent_accept | 27/62 (43.5%) | 0 | 0 | 5.58e-07 | 56.0 | 13 | 2 | 2066 | 10585 | 0 | 0 | 62 | 0 |
| l3_lm | no_accept_test | 34/62 (54.8%) | 7 | 0 | 1.93e-09 | 35.0 | 23 | 2 | 2518 | 834 | 353 | 353 | 62 | 1 |
| l3_lm | no_ranking | 25/62 (40.3%) | 5 | 7 | 1.38e-06 | 44.0 | 13 | 2 | 3177 | 5499 | 0 | 0 | 62 | 0 |
| l3_lm | no_screening | 27/62 (43.5%) | 0 | 0 | 5.58e-07 | 56.0 | 13 | 2 | 2320 | 11502 | 0 | 0 | 62 | 0 |
| l3_lm | descent_unranked_unscreened | 25/62 (40.3%) | 5 | 7 | 1.38e-06 | 44.0 | 13 | 2 | 3174 | 6194 | 0 | 0 | 62 | 0 |
| l3_krylov_lm | contract | 24/62 (38.7%) | 0 | 0 | 1.89e-03 | 95.0 | 10 | 2 | 2943 | 9787 | 0 | 0 | 62 | 0 |
| l3_krylov_lm | descent_accept | 24/62 (38.7%) | 0 | 0 | 1.89e-03 | 95.0 | 10 | 2 | 2943 | 9787 | 0 | 0 | 62 | 0 |
| l3_krylov_lm | no_accept_test | 31/62 (50.0%) | 7 | 0 | 2.13e-07 | 36.5 | 21 | 2 | 3166 | 1300 | 352 | 352 | 62 | 0 |
| l3_krylov_lm | no_ranking | 25/62 (40.3%) | 4 | 3 | 2.05e-03 | 82.0 | 9 | 2 | 3950 | 6107 | 0 | 0 | 62 | 0 |
| l3_krylov_lm | no_screening | 24/62 (38.7%) | 0 | 0 | 1.89e-03 | 95.0 | 11 | 2 | 3197 | 10477 | 0 | 0 | 62 | 0 |
| l3_krylov_lm | descent_unranked_unscreened | 25/62 (40.3%) | 4 | 3 | 2.05e-03 | 82.0 | 9 | 2 | 3951 | 7004 | 0 | 0 | 62 | 0 |
| l3_portfolio | contract | 35/62 (56.5%) | 0 | 0 | 2.19e-09 | 26.0 | 10 | 2 | 1000 | 15964 | 0 | 0 | 62 | 0 |
| l3_portfolio | descent_accept | 35/62 (56.5%) | 0 | 0 | 2.19e-09 | 26.0 | 10 | 2 | 1000 | 15964 | 0 | 0 | 62 | 0 |
| l3_portfolio | no_accept_test | 35/62 (56.5%) | 1 | 1 | 2.19e-09 | 23.0 | 10 | 4 | 3166 | 7800 | 1084 | 1084 | 62 | 8 |
| l3_portfolio | no_ranking | 35/62 (56.5%) | 0 | 0 | 2.19e-09 | 26.0 | 10 | 2 | 1060 | 16719 | 0 | 0 | 62 | 0 |
| l3_portfolio | no_screening | 35/62 (56.5%) | 0 | 0 | 2.19e-09 | 26.0 | 10 | 2 | 1000 | 16423 | 0 | 0 | 62 | 0 |
| l3_portfolio | descent_unranked_unscreened | 35/62 (56.5%) | 0 | 0 | 2.19e-09 | 26.0 | 10 | 2 | 1060 | 17194 | 0 | 0 | 62 | 0 |
| l3_pseudo_arclength | contract | 24/62 (38.7%) | 0 | 0 | 1.10e+00 | 394.0 | 1 | 0 | 3542 | 1602 | 0 | 0 | 1635 | 0 |
| l3_pseudo_arclength | descent_accept | 24/62 (38.7%) | 0 | 0 | 1.23e+00 | 394.0 | 1 | 0 | 3546 | 321 | 2 | 0 | 1637 | 0 |
| l3_pseudo_arclength | no_accept_test | 25/62 (40.3%) | 1 | 0 | 9.45e-01 | 394.0 | 1 | 0 | 3505 | 0 | 10 | 10 | 1643 | 0 |
| l3_pseudo_arclength | no_ranking | 24/62 (38.7%) | 0 | 0 | 1.10e+00 | 394.0 | 1 | 0 | 3542 | 1602 | 0 | 0 | 1635 | 0 |
| l3_pseudo_arclength | no_screening | 24/62 (38.7%) | 0 | 0 | 1.10e+00 | 394.0 | 1 | 0 | 3542 | 1602 | 0 | 0 | 1635 | 0 |
| l3_pseudo_arclength | descent_unranked_unscreened | 24/62 (38.7%) | 0 | 0 | 1.23e+00 | 394.0 | 1 | 0 | 3546 | 321 | 2 | 0 | 1637 | 0 |
| l3_branch_pseudo_arclength | contract | 29/62 (46.8%) | 0 | 0 | 4.23e+00 | 440.5 | 0 | 0 | 3742 | 220 | 0 | 0 | 1895 | 0 |
| l3_branch_pseudo_arclength | descent_accept | 29/62 (46.8%) | 0 | 0 | 4.23e+00 | 440.5 | 0 | 0 | 3742 | 220 | 0 | 0 | 1895 | 0 |
| l3_branch_pseudo_arclength | no_accept_test | 29/62 (46.8%) | 0 | 0 | 4.23e+00 | 443.0 | 0 | 0 | 3781 | 104 | 21 | 21 | 1914 | 2 |
| l3_branch_pseudo_arclength | no_ranking | 29/62 (46.8%) | 0 | 0 | 4.23e+00 | 440.5 | 0 | 0 | 3742 | 220 | 0 | 0 | 1895 | 0 |
| l3_branch_pseudo_arclength | no_screening | 29/62 (46.8%) | 0 | 0 | 4.23e+00 | 440.5 | 0 | 0 | 3742 | 240 | 0 | 0 | 1895 | 0 |
| l3_branch_pseudo_arclength | descent_unranked_unscreened | 29/62 (46.8%) | 0 | 0 | 4.23e+00 | 440.5 | 0 | 0 | 3742 | 240 | 0 | 0 | 1895 | 0 |
| l3_certified_box | contract | 41/62 (66.1%) | 0 | 0 | 3.27e-15 | 343.0 | 0 | 2 | 978 | 8651 | 0 | 0 | 77 | 0 |
| l3_certified_box | descent_accept | 41/62 (66.1%) | 0 | 0 | 3.27e-15 | 343.0 | 0 | 2 | 978 | 8651 | 0 | 0 | 77 | 0 |
| l3_certified_box | no_accept_test | 40/62 (64.5%) | 0 | 1 | 3.78e-15 | 337.0 | 0 | 2 | 2277 | 1020 | 672 | 672 | 78 | 11 |
| l3_certified_box | no_ranking | 40/62 (64.5%) | 0 | 1 | 3.27e-15 | 343.0 | 0 | 2 | 1010 | 8704 | 0 | 0 | 77 | 0 |
| l3_certified_box | no_screening | 41/62 (66.1%) | 0 | 0 | 3.27e-15 | 343.0 | 0 | 2 | 985 | 8807 | 0 | 0 | 77 | 0 |
| l3_certified_box | descent_unranked_unscreened | 40/62 (64.5%) | 0 | 1 | 3.27e-15 | 343.0 | 0 | 2 | 1010 | 8753 | 0 | 0 | 77 | 0 |
| l3_framework_hybrid | contract | 62/62 (100.0%) | 0 | 0 | 6.18e-19 | 157.0 | 1 | 0 | 1561 | 2862 | 0 | 0 | 156 | 0 |
| l3_framework_hybrid | descent_accept | 62/62 (100.0%) | 0 | 0 | 6.18e-19 | 157.0 | 1 | 0 | 1561 | 2862 | 0 | 0 | 156 | 0 |
| l3_framework_hybrid | no_accept_test | 59/62 (95.2%) | 0 | 3 | 3.23e-16 | 153.0 | 0 | 0 | 2424 | 123 | 623 | 623 | 242 | 17 |
| l3_framework_hybrid | no_ranking | 60/62 (96.8%) | 0 | 2 | 5.34e-18 | 157.0 | 1 | 0 | 1617 | 3305 | 0 | 0 | 163 | 0 |
| l3_framework_hybrid | no_screening | 62/62 (100.0%) | 0 | 0 | 6.18e-19 | 157.0 | 1 | 0 | 1561 | 2862 | 0 | 0 | 156 | 0 |
| l3_framework_hybrid | descent_unranked_unscreened | 60/62 (96.8%) | 0 | 2 | 5.34e-18 | 157.0 | 1 | 0 | 1619 | 3244 | 1 | 0 | 164 | 0 |

## A2. Mechanism ablation, hard exact-Jacobian cases

| Budget | Method | Mechanism | Root success | Gained | Lost | Median residual | Median budget | Traps | Diverged/escaped | Accepted steps | Rejected trials | Violating steps | Merit increases | Segments | Bound violations |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 350 | l3_portfolio | contract | 4/16 (25.0%) | 0 | 0 | 1.81e-02 | 350.0 | 1 | 2 | 364 | 5835 | 0 | 0 | 16 | 0 |
| 350 | l3_portfolio | descent_accept | 4/16 (25.0%) | 0 | 0 | 1.81e-02 | 350.0 | 1 | 2 | 364 | 5835 | 0 | 0 | 16 | 0 |
| 350 | l3_portfolio | no_accept_test | 4/16 (25.0%) | 0 | 0 | 1.76e+01 | 39.5 | 1 | 4 | 865 | 3012 | 342 | 342 | 16 | 4 |
| 350 | l3_portfolio | no_ranking | 4/16 (25.0%) | 0 | 0 | 1.81e-02 | 350.0 | 1 | 2 | 360 | 5531 | 0 | 0 | 16 | 0 |
| 350 | l3_portfolio | no_screening | 4/16 (25.0%) | 0 | 0 | 1.81e-02 | 350.0 | 1 | 2 | 364 | 5837 | 0 | 0 | 16 | 0 |
| 350 | l3_portfolio | descent_unranked_unscreened | 4/16 (25.0%) | 0 | 0 | 1.81e-02 | 350.0 | 1 | 2 | 360 | 5538 | 0 | 0 | 16 | 0 |
| 350 | l3_framework_hybrid | contract | 11/16 (68.8%) | 0 | 0 | 3.16e-15 | 302.5 | 0 | 0 | 727 | 492 | 0 | 0 | 62 | 0 |
| 350 | l3_framework_hybrid | descent_accept | 11/16 (68.8%) | 0 | 0 | 3.16e-15 | 302.5 | 0 | 0 | 727 | 492 | 0 | 0 | 62 | 0 |
| 350 | l3_framework_hybrid | no_accept_test | 10/16 (62.5%) | 1 | 2 | 2.02e-10 | 340.0 | 0 | 0 | 981 | 1 | 299 | 299 | 63 | 3 |
| 350 | l3_framework_hybrid | no_ranking | 10/16 (62.5%) | 0 | 1 | 3.16e-15 | 302.5 | 0 | 0 | 735 | 517 | 0 | 0 | 64 | 0 |
| 350 | l3_framework_hybrid | no_screening | 11/16 (68.8%) | 0 | 0 | 3.16e-15 | 302.5 | 0 | 0 | 727 | 492 | 0 | 0 | 62 | 0 |
| 350 | l3_framework_hybrid | descent_unranked_unscreened | 10/16 (62.5%) | 0 | 1 | 3.16e-15 | 302.5 | 0 | 0 | 735 | 517 | 0 | 0 | 64 | 0 |
| 500 | l3_portfolio | contract | 4/16 (25.0%) | 0 | 0 | 6.42e-03 | 479.5 | 1 | 2 | 445 | 6474 | 0 | 0 | 16 | 0 |
| 500 | l3_portfolio | descent_accept | 4/16 (25.0%) | 0 | 0 | 6.42e-03 | 479.5 | 1 | 2 | 445 | 6474 | 0 | 0 | 16 | 0 |
| 500 | l3_portfolio | no_accept_test | 4/16 (25.0%) | 0 | 0 | 2.42e+01 | 39.5 | 1 | 4 | 1077 | 2400 | 434 | 434 | 16 | 4 |
| 500 | l3_portfolio | no_ranking | 4/16 (25.0%) | 0 | 0 | 6.25e-03 | 500.0 | 1 | 2 | 473 | 6925 | 0 | 0 | 16 | 0 |
| 500 | l3_portfolio | no_screening | 4/16 (25.0%) | 0 | 0 | 6.42e-03 | 479.5 | 1 | 2 | 445 | 6480 | 0 | 0 | 16 | 0 |
| 500 | l3_portfolio | descent_unranked_unscreened | 4/16 (25.0%) | 0 | 0 | 6.25e-03 | 500.0 | 1 | 2 | 473 | 6947 | 0 | 0 | 16 | 0 |
| 500 | l3_framework_hybrid | contract | 16/16 (100.0%) | 0 | 0 | 1.81e-18 | 302.5 | 0 | 0 | 805 | 497 | 0 | 0 | 65 | 0 |
| 500 | l3_framework_hybrid | descent_accept | 16/16 (100.0%) | 0 | 0 | 1.81e-18 | 302.5 | 0 | 0 | 805 | 497 | 0 | 0 | 65 | 0 |
| 500 | l3_framework_hybrid | no_accept_test | 13/16 (81.2%) | 0 | 3 | 2.76e-15 | 379.0 | 0 | 0 | 1179 | 1 | 360 | 360 | 68 | 4 |
| 500 | l3_framework_hybrid | no_ranking | 15/16 (93.8%) | 0 | 1 | 4.23e-16 | 302.5 | 0 | 0 | 822 | 638 | 0 | 0 | 68 | 0 |
| 500 | l3_framework_hybrid | no_screening | 16/16 (100.0%) | 0 | 0 | 1.81e-18 | 302.5 | 0 | 0 | 805 | 497 | 0 | 0 | 65 | 0 |
| 500 | l3_framework_hybrid | descent_unranked_unscreened | 15/16 (93.8%) | 0 | 1 | 4.23e-16 | 302.5 | 0 | 0 | 822 | 638 | 0 | 0 | 68 | 0 |

## A3. Mechanism ablation, degraded Jacobian oracles (500 calls)

| Oracle | Method | Mechanism | Root success | Gained | Lost | Median residual | Median budget | Traps | Diverged/escaped | Accepted steps | Rejected trials | Violating steps | Merit increases | Segments | Bound violations |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fdJ | l3_portfolio | contract | 7/14 (50.0%) | 0 | 0 | 2.97e-08 | 252.5 | 1 | 0 | 356 | 4249 | 0 | 0 | 14 | 0 |
| fdJ | l3_portfolio | descent_accept | 7/14 (50.0%) | 0 | 0 | 2.97e-08 | 252.5 | 1 | 0 | 356 | 4249 | 0 | 0 | 14 | 0 |
| fdJ | l3_portfolio | no_accept_test | 5/14 (35.7%) | 0 | 2 | 5.64e+00 | 213.0 | 1 | 1 | 1033 | 1800 | 447 | 447 | 14 | 2 |
| fdJ | l3_portfolio | no_ranking | 6/14 (42.9%) | 0 | 1 | 1.28e-03 | 348.0 | 1 | 0 | 400 | 4749 | 0 | 0 | 14 | 0 |
| fdJ | l3_portfolio | no_screening | 7/14 (50.0%) | 0 | 0 | 2.97e-08 | 252.5 | 1 | 0 | 356 | 4249 | 0 | 0 | 14 | 0 |
| fdJ | l3_portfolio | descent_unranked_unscreened | 6/14 (42.9%) | 0 | 1 | 1.28e-03 | 348.0 | 1 | 0 | 400 | 4749 | 0 | 0 | 14 | 0 |
| fdJ | l3_framework_hybrid | contract | 14/14 (100.0%) | 0 | 0 | 6.61e-16 | 238.0 | 0 | 0 | 496 | 586 | 0 | 0 | 25 | 0 |
| fdJ | l3_framework_hybrid | descent_accept | 14/14 (100.0%) | 0 | 0 | 6.61e-16 | 238.0 | 0 | 0 | 496 | 586 | 0 | 0 | 25 | 0 |
| fdJ | l3_framework_hybrid | no_accept_test | 11/14 (78.6%) | 0 | 3 | 1.13e-14 | 273.0 | 0 | 0 | 883 | 0 | 342 | 342 | 28 | 2 |
| fdJ | l3_framework_hybrid | no_ranking | 14/14 (100.0%) | 0 | 0 | 1.11e-15 | 238.0 | 0 | 0 | 499 | 628 | 0 | 0 | 26 | 0 |
| fdJ | l3_framework_hybrid | no_screening | 14/14 (100.0%) | 0 | 0 | 6.61e-16 | 238.0 | 0 | 0 | 496 | 586 | 0 | 0 | 25 | 0 |
| fdJ | l3_framework_hybrid | descent_unranked_unscreened | 14/14 (100.0%) | 0 | 0 | 1.11e-15 | 238.0 | 0 | 0 | 499 | 628 | 0 | 0 | 26 | 0 |
| noisyJ | l3_portfolio | contract | 3/14 (21.4%) | 0 | 0 | 2.14e-01 | 490.5 | 0 | 0 | 440 | 5717 | 0 | 0 | 14 | 0 |
| noisyJ | l3_portfolio | descent_accept | 3/14 (21.4%) | 0 | 0 | 2.14e-01 | 490.5 | 0 | 0 | 440 | 5717 | 0 | 0 | 14 | 0 |
| noisyJ | l3_portfolio | no_accept_test | 1/14 (7.1%) | 0 | 2 | 2.67e+03 | 361.0 | 0 | 2 | 1483 | 1802 | 597 | 597 | 14 | 7 |
| noisyJ | l3_portfolio | no_ranking | 3/14 (21.4%) | 0 | 0 | 2.98e-02 | 500.0 | 0 | 0 | 562 | 7143 | 0 | 0 | 14 | 0 |
| noisyJ | l3_portfolio | no_screening | 3/14 (21.4%) | 0 | 0 | 2.14e-01 | 490.5 | 0 | 0 | 440 | 5717 | 0 | 0 | 14 | 0 |
| noisyJ | l3_portfolio | descent_unranked_unscreened | 3/14 (21.4%) | 0 | 0 | 2.98e-02 | 500.0 | 0 | 0 | 562 | 7143 | 0 | 0 | 14 | 0 |
| noisyJ | l3_framework_hybrid | contract | 13/14 (92.9%) | 0 | 0 | 1.43e-11 | 350.5 | 0 | 0 | 580 | 1007 | 0 | 0 | 27 | 0 |
| noisyJ | l3_framework_hybrid | descent_accept | 13/14 (92.9%) | 0 | 0 | 1.43e-11 | 350.5 | 0 | 0 | 580 | 1007 | 0 | 0 | 27 | 0 |
| noisyJ | l3_framework_hybrid | no_accept_test | 10/14 (71.4%) | 1 | 4 | 1.94e-09 | 382.0 | 0 | 0 | 1136 | 35 | 467 | 467 | 28 | 3 |
| noisyJ | l3_framework_hybrid | no_ranking | 12/14 (85.7%) | 0 | 1 | 1.43e-11 | 350.5 | 0 | 0 | 598 | 997 | 0 | 0 | 28 | 0 |
| noisyJ | l3_framework_hybrid | no_screening | 13/14 (92.9%) | 0 | 0 | 1.43e-11 | 350.5 | 0 | 0 | 580 | 1007 | 0 | 0 | 27 | 0 |
| noisyJ | l3_framework_hybrid | descent_unranked_unscreened | 12/14 (85.7%) | 0 | 1 | 1.43e-11 | 350.5 | 0 | 0 | 598 | 997 | 0 | 0 | 28 | 0 |

## B1. Action-collection ablation of the local portfolio (contract mechanism, 500 calls)

| Collection | Root success | Gained | Lost | Median residual | Median budget | Traps | Diverged/escaped | Certified | Plain/approx | Accepted steps | Rejected trials | Violating steps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| full | 35/62 (56.5%) | 0 | 0 | 2.19e-09 | 26.0 | 10 | 2 | 0 | 41 | 1000 | 15964 | 0 |
| no_newton_ls | 34/62 (54.8%) | 1 | 2 | 2.35e-09 | 53.0 | 19 | 2 | 0 | 40 | 1493 | 6900 | 0 |
| no_lm | 34/62 (54.8%) | 0 | 1 | 2.42e-09 | 26.0 | 10 | 2 | 0 | 40 | 1057 | 16010 | 0 |
| no_krylov | 36/62 (58.1%) | 1 | 0 | 1.92e-09 | 26.0 | 10 | 2 | 0 | 42 | 1023 | 15229 | 0 |
| no_fallback | 35/62 (56.5%) | 0 | 0 | 2.19e-09 | 26.0 | 10 | 2 | 0 | 41 | 937 | 15991 | 0 |
| newton_ls_only | 34/62 (54.8%) | 0 | 1 | 2.42e-09 | 26.0 | 10 | 2 | 0 | 40 | 524 | 7426 | 0 |
| lm_only | 33/62 (53.2%) | 1 | 3 | 1.73e-09 | 41.0 | 23 | 2 | 0 | 41 | 1293 | 3501 | 0 |
| krylov_only | 29/62 (46.8%) | 0 | 6 | 2.31e-07 | 44.0 | 19 | 2 | 0 | 35 | 2416 | 3562 | 0 |
| fallback_only | 8/62 (12.9%) | 0 | 27 | 4.33e-01 | 500.0 | 7 | 2 | 0 | 11 | 7715 | 6121 | 0 |

## B2. Action-collection ablation of the integrated controller (contract mechanism, 500 calls)

| Collection | Root success | Gained | Lost | Median residual | Median budget | Traps | Diverged/escaped | Certified | Plain/approx | Accepted steps | Rejected trials | Violating steps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| full | 62/62 (100.0%) | 0 | 0 | 6.18e-19 | 157.0 | 1 | 0 | 56 | 6 | 1561 | 2862 | 0 |
| no_radial | 58/62 (93.5%) | 0 | 4 | 2.93e-16 | 160.5 | 1 | 0 | 52 | 6 | 2003 | 2675 | 0 |
| no_restarts | 59/62 (95.2%) | 0 | 3 | 6.18e-19 | 159.0 | 0 | 0 | 55 | 4 | 1367 | 3977 | 0 |
| no_branch | 60/62 (96.8%) | 0 | 2 | 5.34e-18 | 157.0 | 1 | 0 | 54 | 6 | 1743 | 3270 | 0 |
| no_escape | 62/62 (100.0%) | 0 | 0 | 6.18e-19 | 157.0 | 1 | 0 | 56 | 6 | 1561 | 2862 | 0 |
| no_box | 62/62 (100.0%) | 0 | 0 | 6.18e-19 | 157.0 | 0 | 0 | 56 | 6 | 1561 | 2658 | 0 |
| local_only | 40/62 (64.5%) | 0 | 22 | 3.08e-15 | 100.5 | 4 | 2 | 36 | 4 | 542 | 2229 | 0 |
| local_no_newton_ls | 59/62 (95.2%) | 0 | 3 | 4.22e-18 | 156.0 | 0 | 0 | 53 | 6 | 1811 | 2796 | 0 |
| local_lm_fallback | 62/62 (100.0%) | 0 | 0 | 4.22e-18 | 156.0 | 0 | 0 | 56 | 6 | 1679 | 2517 | 0 |
| local_newton_ls_fallback | 60/62 (96.8%) | 0 | 2 | 5.34e-18 | 157.0 | 1 | 0 | 54 | 6 | 1615 | 3217 | 0 |
| local_fallback_only | 58/62 (93.5%) | 0 | 4 | 2.93e-16 | 156.0 | 1 | 0 | 44 | 14 | 2848 | 2013 | 0 |

## Case-level differences with respect to the reference

| Study | Suite | Oracle | Budget | Method | Variant | Problem | Start | Reference | Variant status | Variant residual |
|---|---|---|---:|---|---|---|---:|---|---|---:|
| mechanism | baseline | exactJ | 500 | l3_lm | no_accept_test | rosenbrock2 | 0 | budget_exhausted | root | 6.12e-10 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | no_accept_test | rosenbrock2 | 0 | budget_exhausted | root | 6.12e-10 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_accept_test | rosenbrock2 | 2 | budget_exhausted | root | 8.30e-09 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | no_accept_test | rosenbrock2 | 2 | budget_exhausted | root | 8.30e-09 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_accept_test | extended_rosenbrock40 | 0 | budget_exhausted | root | 1.83e-13 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | no_accept_test | extended_rosenbrock40 | 0 | budget_exhausted | root | 1.83e-13 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_accept_test | extended_rosenbrock40 | 1 | budget_exhausted | root | 4.48e-12 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | no_accept_test | extended_rosenbrock40 | 1 | budget_exhausted | root | 4.48e-12 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_accept_test | extended_rosenbrock40 | 2 | budget_exhausted | root | 1.22e-14 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | no_accept_test | extended_rosenbrock40 | 2 | stage_budget_stop | root | 1.22e-09 |
| mechanism | baseline | exactJ | 500 | l3_portfolio | no_accept_test | trig10 | 3 | budget_exhausted | root | 4.36e-15 |
| mechanism | baseline | exactJ | 500 | l3_framework_hybrid | no_accept_test | trig50 | 0 | certified_root | stage_budget_stop | 1.64e+01 |
| mechanism | baseline | exactJ | 500 | l3_framework_hybrid | no_accept_test | trig50 | 1 | certified_root | stage_budget_stop | 1.64e+01 |
| mechanism | baseline | exactJ | 500 | l3_framework_hybrid | no_accept_test | trig50 | 2 | certified_root | stage_budget_stop | 1.64e+01 |
| mechanism | baseline | exactJ | 500 | l3_portfolio | no_accept_test | sine_multibasin120 | 2 | root | max_iter | 1.15e+03 |
| mechanism | baseline | exactJ | 500 | l3_certified_box | no_accept_test | sine_multibasin120 | 2 | approx_root | box_exhausted | 6.12e+00 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_accept_test | abs_shift2 | 0 | budget_exhausted | root | 1.73e-09 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | no_accept_test | abs_shift2 | 0 | budget_exhausted | root | 1.73e-09 |
| mechanism | baseline | exactJ | 500 | l3_pseudo_arclength | no_accept_test | abs_shift2 | 1 | budget_exhausted | root | 0.00e+00 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_accept_test | abs_shift2 | 3 | budget_exhausted | root | 1.66e-12 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | no_accept_test | abs_shift2 | 3 | budget_exhausted | root | 1.66e-12 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_ranking | rosenbrock2 | 0 | budget_exhausted | root | 3.70e-13 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | no_ranking | rosenbrock2 | 0 | budget_exhausted | root | 3.70e-13 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_ranking | brown_almost_linear10 | 0 | root | budget_exhausted | 9.97e-01 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | no_ranking | brown_almost_linear10 | 0 | root | budget_exhausted | 9.97e-01 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_ranking | brown_almost_linear10 | 1 | root | budget_exhausted | 1.00e+00 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | no_ranking | brown_almost_linear10 | 1 | root | budget_exhausted | 1.00e+00 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_ranking | brown_almost_linear10 | 2 | root | stage_budget_stop | 1.02e+00 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | no_ranking | brown_almost_linear10 | 2 | root | stage_budget_stop | 1.02e+00 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_ranking | extended_rosenbrock40 | 1 | budget_exhausted | root | 4.53e-09 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | no_ranking | extended_rosenbrock40 | 1 | budget_exhausted | root | 4.53e-09 |
| mechanism | baseline | exactJ | 500 | l3_framework_hybrid | no_ranking | trig10 | 1 | certified_root | budget_exhausted | 2.23e-03 |
| mechanism | baseline | exactJ | 500 | l3_framework_hybrid | no_ranking | trig50 | 0 | certified_root | stage_budget_stop | 5.40e-03 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_ranking | nonlinear_bvp50 | 0 | root | stationary_nonroot | 1.47e-06 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_ranking | nonlinear_bvp50 | 1 | root | stationary_nonroot | 1.29e-06 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_ranking | nonlinear_bvp50 | 2 | root | stationary_nonroot | 1.55e-07 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_ranking | ill_scaled_sine160 | 0 | stationary_nonroot | root | 1.93e-12 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_ranking | sine_multibasin120 | 2 | root | max_iter | 1.06e+00 |
| mechanism | baseline | exactJ | 500 | l3_certified_box | no_ranking | sine_multibasin120 | 2 | approx_root | budget_exhausted | 9.71e-01 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_ranking | abs_shift2 | 0 | budget_exhausted | root | 3.24e-11 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | no_ranking | abs_shift2 | 0 | budget_exhausted | root | 3.24e-11 |
| mechanism | baseline | exactJ | 500 | l3_lm | no_ranking | abs_shift2 | 3 | budget_exhausted | root | 1.30e-09 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | no_ranking | abs_shift2 | 3 | budget_exhausted | root | 1.30e-09 |
| mechanism | baseline | exactJ | 500 | l3_lm | descent_unranked_unscreened | rosenbrock2 | 0 | budget_exhausted | root | 3.70e-13 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | descent_unranked_unscreened | rosenbrock2 | 0 | budget_exhausted | root | 3.70e-13 |
| mechanism | baseline | exactJ | 500 | l3_lm | descent_unranked_unscreened | brown_almost_linear10 | 0 | root | budget_exhausted | 9.97e-01 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | descent_unranked_unscreened | brown_almost_linear10 | 0 | root | budget_exhausted | 9.97e-01 |
| mechanism | baseline | exactJ | 500 | l3_lm | descent_unranked_unscreened | brown_almost_linear10 | 1 | root | budget_exhausted | 1.00e+00 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | descent_unranked_unscreened | brown_almost_linear10 | 1 | root | budget_exhausted | 1.00e+00 |
| mechanism | baseline | exactJ | 500 | l3_lm | descent_unranked_unscreened | brown_almost_linear10 | 2 | root | stage_budget_stop | 1.02e+00 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | descent_unranked_unscreened | brown_almost_linear10 | 2 | root | stage_budget_stop | 1.02e+00 |
| mechanism | baseline | exactJ | 500 | l3_lm | descent_unranked_unscreened | extended_rosenbrock40 | 1 | budget_exhausted | root | 4.53e-09 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | descent_unranked_unscreened | extended_rosenbrock40 | 1 | budget_exhausted | root | 4.53e-09 |
| mechanism | baseline | exactJ | 500 | l3_framework_hybrid | descent_unranked_unscreened | trig10 | 1 | certified_root | budget_exhausted | 2.23e-03 |
| mechanism | baseline | exactJ | 500 | l3_framework_hybrid | descent_unranked_unscreened | trig50 | 0 | certified_root | stage_budget_stop | 5.40e-03 |
| mechanism | baseline | exactJ | 500 | l3_lm | descent_unranked_unscreened | nonlinear_bvp50 | 0 | root | stationary_nonroot | 1.47e-06 |
| mechanism | baseline | exactJ | 500 | l3_lm | descent_unranked_unscreened | nonlinear_bvp50 | 1 | root | stationary_nonroot | 1.29e-06 |
| mechanism | baseline | exactJ | 500 | l3_lm | descent_unranked_unscreened | nonlinear_bvp50 | 2 | root | stationary_nonroot | 1.55e-07 |
| mechanism | baseline | exactJ | 500 | l3_lm | descent_unranked_unscreened | ill_scaled_sine160 | 0 | stationary_nonroot | root | 1.93e-12 |
| mechanism | baseline | exactJ | 500 | l3_lm | descent_unranked_unscreened | sine_multibasin120 | 2 | root | max_iter | 1.06e+00 |
| mechanism | baseline | exactJ | 500 | l3_certified_box | descent_unranked_unscreened | sine_multibasin120 | 2 | approx_root | budget_exhausted | 9.71e-01 |
| mechanism | baseline | exactJ | 500 | l3_lm | descent_unranked_unscreened | abs_shift2 | 0 | budget_exhausted | root | 3.24e-11 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | descent_unranked_unscreened | abs_shift2 | 0 | budget_exhausted | root | 3.24e-11 |
| mechanism | baseline | exactJ | 500 | l3_lm | descent_unranked_unscreened | abs_shift2 | 3 | budget_exhausted | root | 1.30e-09 |
| mechanism | baseline | exactJ | 500 | l3_krylov_lm | descent_unranked_unscreened | abs_shift2 | 3 | budget_exhausted | root | 1.30e-09 |
| mechanism | hard_budget | exactJ | 350 | l3_framework_hybrid | no_accept_test | trig50 | 1 | certified_root | stage_budget_stop | 3.85e+01 |
| mechanism | hard_budget | exactJ | 350 | l3_framework_hybrid | no_accept_test | trig50 | 2 | root | stage_budget_stop | 3.85e+01 |
| mechanism | hard_budget | exactJ | 350 | l3_framework_hybrid | no_accept_test | ill_scaled_sine160 | 1 | stage_budget_stop | root | 2.36e-15 |
| mechanism | hard_budget | exactJ | 500 | l3_framework_hybrid | no_accept_test | trig50 | 0 | certified_root | stage_budget_stop | 1.64e+01 |
| mechanism | hard_budget | exactJ | 500 | l3_framework_hybrid | no_accept_test | trig50 | 1 | certified_root | stage_budget_stop | 1.64e+01 |
| mechanism | hard_budget | exactJ | 500 | l3_framework_hybrid | no_accept_test | trig50 | 2 | certified_root | stage_budget_stop | 1.64e+01 |
| mechanism | hard_budget | exactJ | 350 | l3_framework_hybrid | no_ranking | trig120 | 0 | root | certificate_fail | 5.58e-03 |
| mechanism | hard_budget | exactJ | 500 | l3_framework_hybrid | no_ranking | trig50 | 0 | certified_root | stage_budget_stop | 5.40e-03 |
| mechanism | hard_budget | exactJ | 350 | l3_framework_hybrid | descent_unranked_unscreened | trig120 | 0 | root | certificate_fail | 5.58e-03 |
| mechanism | hard_budget | exactJ | 500 | l3_framework_hybrid | descent_unranked_unscreened | trig50 | 0 | certified_root | stage_budget_stop | 5.40e-03 |
| mechanism | hard_oracle | fdJ | 500 | l3_framework_hybrid | no_accept_test | trig50_fdJ | 0 | certified_root | budget_exhausted | 4.81e+00 |
| mechanism | hard_oracle | fdJ | 500 | l3_portfolio | no_accept_test | trig50_fdJ | 1 | root | budget_exhausted | 6.51e+01 |
| mechanism | hard_oracle | fdJ | 500 | l3_framework_hybrid | no_accept_test | trig50_fdJ | 1 | certified_root | budget_exhausted | 7.66e+00 |
| mechanism | hard_oracle | fdJ | 500 | l3_framework_hybrid | no_accept_test | trig50_fdJ | 2 | certified_root | budget_exhausted | 5.70e+00 |
| mechanism | hard_oracle | noisyJ | 500 | l3_framework_hybrid | no_accept_test | trig50_noisyJ | 0 | certified_root | budget_exhausted | 1.67e+01 |
| mechanism | hard_oracle | noisyJ | 500 | l3_framework_hybrid | no_accept_test | trig50_noisyJ | 1 | certified_root | budget_exhausted | 1.67e+01 |
| mechanism | hard_oracle | noisyJ | 500 | l3_framework_hybrid | no_accept_test | trig50_noisyJ | 2 | certified_root | budget_exhausted | 1.35e+01 |
| mechanism | hard_oracle | noisyJ | 500 | l3_portfolio | no_accept_test | ill_scaled_sine160_noisyJ | 0 | root | diverged | 2.75e+07 |
| mechanism | hard_oracle | noisyJ | 500 | l3_framework_hybrid | no_accept_test | ill_scaled_sine160_noisyJ | 1 | certified_root | budget_exhausted | 4.01e+00 |
| mechanism | hard_oracle | noisyJ | 500 | l3_framework_hybrid | no_accept_test | nonlinear_bvp120_noisyJ | 0 | stage_budget_stop | approx_root | 2.72e-08 |
| mechanism | hard_oracle | fdJ | 500 | l3_portfolio | no_accept_test | sine_multibasin120_fdJ | 2 | root | max_iter | 2.51e+00 |
| mechanism | hard_oracle | noisyJ | 500 | l3_portfolio | no_accept_test | sine_multibasin120_noisyJ | 1 | root | max_iter | 1.52e+06 |
| mechanism | hard_oracle | noisyJ | 500 | l3_framework_hybrid | no_ranking | nonlinear_bvp120_noisyJ | 1 | root | stage_budget_stop | 1.08e-04 |
| mechanism | hard_oracle | fdJ | 500 | l3_portfolio | no_ranking | sine_multibasin120_fdJ | 2 | root | budget_exhausted | 2.67e-01 |
| mechanism | hard_oracle | noisyJ | 500 | l3_framework_hybrid | descent_unranked_unscreened | nonlinear_bvp120_noisyJ | 1 | root | stage_budget_stop | 1.08e-04 |
| mechanism | hard_oracle | fdJ | 500 | l3_portfolio | descent_unranked_unscreened | sine_multibasin120_fdJ | 2 | root | budget_exhausted | 2.67e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | no_newton_ls | nonlinear_bvp50 | 0 | stationary_nonroot | root | 4.29e-11 |
| collection | baseline | exactJ | 500 | local_portfolio | no_newton_ls | nonlinear_bvp120 | 0 | root | stationary_nonroot | 1.08e-06 |
| collection | baseline | exactJ | 500 | local_portfolio | no_newton_ls | ill_scaled_sine160 | 0 | root | stationary_nonroot | 3.07e-08 |
| collection | baseline | exactJ | 500 | local_portfolio | no_lm | sine_multibasin120 | 2 | root | budget_exhausted | 6.28e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | no_krylov | trig10 | 0 | budget_exhausted | root | 2.92e-10 |
| collection | baseline | exactJ | 500 | local_portfolio | newton_ls_only | sine_multibasin120 | 2 | root | certificate_fail | 9.78e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | lm_only | rosenbrock2 | 0 | root | stationary_nonroot | 1.35e-08 |
| collection | baseline | exactJ | 500 | local_portfolio | lm_only | nonlinear_bvp50 | 0 | stationary_nonroot | root | 4.28e-11 |
| collection | baseline | exactJ | 500 | local_portfolio | lm_only | nonlinear_bvp120 | 0 | root | stationary_nonroot | 1.08e-06 |
| collection | baseline | exactJ | 500 | local_portfolio | lm_only | abs_shift2 | 0 | root | stationary_nonroot | 1.69e-08 |
| collection | baseline | exactJ | 500 | local_portfolio | krylov_only | rosenbrock2 | 0 | root | stationary_nonroot | 1.35e-08 |
| collection | baseline | exactJ | 500 | local_portfolio | krylov_only | nonlinear_bvp50 | 1 | root | budget_exhausted | 9.42e-02 |
| collection | baseline | exactJ | 500 | local_portfolio | krylov_only | nonlinear_bvp50 | 2 | root | budget_exhausted | 1.43e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | krylov_only | nonlinear_bvp120 | 0 | root | max_iter | 1.58e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | krylov_only | ill_scaled_sine160 | 0 | root | max_iter | 1.17e+00 |
| collection | baseline | exactJ | 500 | local_portfolio | krylov_only | abs_shift2 | 0 | root | stationary_nonroot | 1.69e-08 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | rosenbrock2 | 0 | root | budget_exhausted | 4.65e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | rosenbrock2 | 1 | root | budget_exhausted | 4.54e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | rosenbrock2 | 2 | root | budget_exhausted | 2.41e+00 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | rosenbrock2 | 3 | root | budget_exhausted | 5.63e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | freudenstein_roth2 | 0 | root | budget_exhausted | 4.99e+00 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | freudenstein_roth2 | 1 | root | budget_exhausted | 1.05e-02 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | freudenstein_roth2 | 2 | root | budget_exhausted | 1.09e+01 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | freudenstein_roth2 | 3 | root | budget_exhausted | 1.49e+00 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | brown_almost_linear10 | 0 | root | budget_exhausted | 5.77e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | brown_almost_linear10 | 1 | root | budget_exhausted | 3.25e-02 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | brown_almost_linear10 | 2 | root | budget_exhausted | 1.15e-03 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | brown_almost_linear10 | 3 | root | budget_exhausted | 8.00e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | broyden_tridiagonal20 | 0 | root | budget_exhausted | 5.17e-08 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | broyden_tridiagonal60 | 0 | root | budget_exhausted | 8.36e-08 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | broyden_tridiagonal120 | 0 | root | max_iter | 1.56e-05 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | extended_rosenbrock40 | 0 | root | budget_exhausted | 8.43e+00 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | extended_rosenbrock40 | 1 | root | budget_exhausted | 2.03e+00 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | extended_rosenbrock40 | 2 | root | budget_exhausted | 3.24e+00 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | nonlinear_bvp50 | 1 | root | budget_exhausted | 3.97e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | nonlinear_bvp50 | 2 | root | budget_exhausted | 6.21e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | nonlinear_bvp120 | 0 | root | max_iter | 6.71e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | ill_scaled_sine160 | 0 | root | max_iter | 6.83e+00 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | shifted_cubic_multibasin100 | 1 | root | stationary_nonroot | 1.04e-08 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | abs_shift2 | 0 | root | budget_exhausted | 4.54e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | abs_shift2 | 1 | root | budget_exhausted | 4.54e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | abs_shift2 | 2 | root | budget_exhausted | 4.54e-01 |
| collection | baseline | exactJ | 500 | local_portfolio | fallback_only | abs_shift2 | 3 | root | budget_exhausted | 5.39e-01 |
| collection | baseline | exactJ | 500 | hybrid | no_radial | trig50 | 0 | certified_root | budget_exhausted | 5.40e-03 |
| collection | baseline | exactJ | 500 | hybrid | no_radial | trig50 | 1 | certified_root | max_iter | 1.06e-03 |
| collection | baseline | exactJ | 500 | hybrid | no_radial | trig50 | 2 | certified_root | stage_budget_stop | 1.12e-03 |
| collection | baseline | exactJ | 500 | hybrid | no_radial | ill_scaled_sine160 | 1 | certified_root | budget_exhausted | 1.67e-01 |
| collection | baseline | exactJ | 500 | hybrid | no_restarts | broyden_tridiagonal60 | 1 | certified_root | stage_budget_stop | 1.06e+00 |
| collection | baseline | exactJ | 500 | hybrid | no_restarts | broyden_tridiagonal60 | 2 | root | max_iter | 2.15e+00 |
| collection | baseline | exactJ | 500 | hybrid | no_restarts | broyden_tridiagonal120 | 1 | root | max_iter | 2.24e+00 |
| collection | baseline | exactJ | 500 | hybrid | no_branch | zero_at_infinity_trap1 | 0 | certified_root | budget_exhausted | 6.87e-09 |
| collection | baseline | exactJ | 500 | hybrid | no_branch | zero_at_infinity_trap1 | 1 | certified_root | budget_exhausted | 6.87e-09 |
| collection | baseline | exactJ | 500 | hybrid | local_only | broyden_tridiagonal20 | 1 | certified_root | certificate_fail | 1.37e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_only | broyden_tridiagonal20 | 2 | certified_root | certificate_fail | 2.03e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_only | broyden_tridiagonal20 | 3 | certified_root | certificate_fail | 1.63e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_only | broyden_tridiagonal60 | 1 | certified_root | max_iter | 1.06e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_only | broyden_tridiagonal60 | 2 | root | max_iter | 6.40e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_only | broyden_tridiagonal120 | 1 | root | max_iter | 1.05e+01 |
| collection | baseline | exactJ | 500 | hybrid | local_only | trig10 | 0 | certified_root | max_iter | 1.58e-01 |
| collection | baseline | exactJ | 500 | hybrid | local_only | trig10 | 1 | certified_root | max_iter | 4.51e-02 |
| collection | baseline | exactJ | 500 | hybrid | local_only | trig10 | 3 | certified_root | max_iter | 2.24e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_only | trig50 | 0 | certified_root | max_iter | 2.05e-01 |
| collection | baseline | exactJ | 500 | hybrid | local_only | trig50 | 1 | certified_root | max_iter | 7.80e-02 |
| collection | baseline | exactJ | 500 | hybrid | local_only | trig50 | 2 | certified_root | max_iter | 1.91e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_only | trig120 | 0 | certified_root | max_iter | 1.10e+01 |
| collection | baseline | exactJ | 500 | hybrid | local_only | trig120 | 1 | certified_root | max_iter | 8.83e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_only | ill_scaled_sine160 | 1 | certified_root | max_iter | 3.06e-01 |
| collection | baseline | exactJ | 500 | hybrid | local_only | cubic_multibasin80 | 0 | certified_root | stationary_nonroot | 3.44e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_only | cubic_multibasin80 | 1 | certified_root | stationary_nonroot | 3.44e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_only | shifted_cubic_multibasin100 | 0 | certified_root | stationary_nonroot | 3.85e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_only | sine_multibasin120 | 0 | certified_root | stationary_nonroot | 1.10e+01 |
| collection | baseline | exactJ | 500 | hybrid | local_only | sine_multibasin120 | 2 | certified_root | max_iter | 9.78e-01 |
| collection | baseline | exactJ | 500 | hybrid | local_only | zero_at_infinity_trap1 | 0 | certified_root | escaped_to_infinity | 1.12e-03 |
| collection | baseline | exactJ | 500 | hybrid | local_only | zero_at_infinity_trap1 | 1 | certified_root | escaped_to_infinity | 1.12e-03 |
| collection | baseline | exactJ | 500 | hybrid | local_no_newton_ls | broyden_tridiagonal20 | 1 | certified_root | budget_exhausted | 1.06e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_no_newton_ls | broyden_tridiagonal20 | 2 | certified_root | budget_exhausted | 1.06e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_no_newton_ls | broyden_tridiagonal20 | 3 | certified_root | budget_exhausted | 1.27e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_newton_ls_fallback | trig10 | 1 | certified_root | budget_exhausted | 5.29e-03 |
| collection | baseline | exactJ | 500 | hybrid | local_newton_ls_fallback | trig50 | 0 | certified_root | stage_budget_stop | 5.40e-03 |
| collection | baseline | exactJ | 500 | hybrid | local_fallback_only | broyden_tridiagonal20 | 1 | certified_root | budget_exhausted | 1.06e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_fallback_only | broyden_tridiagonal20 | 2 | certified_root | budget_exhausted | 1.06e+00 |
| collection | baseline | exactJ | 500 | hybrid | local_fallback_only | broyden_tridiagonal20 | 3 | certified_root | budget_exhausted | 1.85e-01 |
| collection | baseline | exactJ | 500 | hybrid | local_fallback_only | ill_scaled_sine160 | 1 | certified_root | budget_exhausted | 1.67e-01 |

