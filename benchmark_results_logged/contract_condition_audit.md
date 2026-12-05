# Contract Condition Audit

Every accepted step logged by `run_level3_benchmarks_logged.py` is re-checked against the hypotheses of Definition 1, Assumption 1 and Corollary 1 of the paper.  Inequalities between recorded merit values use a roundoff allowance of 8 machine epsilons relative to the merit value; the row without allowance uses none.  The sufficient-decrease parameter is 1e-4 for the contract solvers and 5e-5 for the LM gain-ratio stages (`lm_ratio`).

## Step-level checks

| Quantity | baseline suite | hard suite |
|---|---:|---:|
| Trace rows | 838 | 628 |
| Accepted steps | 24609 | 21679 |
| Acceptance inequality violated | 0 | 0 |
| Acceptance inequality violated, no roundoff allowance | 0 | 0 |
| Worst acceptance margin, actual - eta (E - loss) | 5.663e-19 | 1.531e-18 |
| Steps with merit increase | 0 | 0 |
| Recorded decrease inconsistent with merit values | 0 | 0 |
| Steps with nonzero linearization loss | 1 | 0 |
| Largest linearization loss | 1.365e-18 | 0.000e+00 |
| Largest loss / exposure | 6.111e-03 | 0.000e+00 |
| Sum of losses | 1.365e-18 | 0.000e+00 |
| Sum of exposures | 4.569e+08 | 2.148e+08 |
| LM-type steps (LM, LM gain ratio, Krylov LM, Cauchy, corrector Newton) | 21258 | 18898 |
| Dlin < max(E_stat, E_mu) beyond 1e-9 relative | 1 | 0 |
| Worst relative margin of Dlin - max(E_stat, E_mu) | -6.111e-03 | 6.710e-08 |
| E differs from max(Dlin, E_stat, E_mu, 0) | 0 | 0 |
| LM-type steps with E < rho chi^2 / A | 0 | 0 |
| Newton line-search steps | 3351 | 2781 |
| Newton line-search steps with E < alpha chi^2 / M^2 | 0 | 0 |
| Newton line-search steps with full step alpha = 1 | 1821 | 1055 |
| a_weight chi^2 differs from E | 0 | 0 |
| Single-merit segments | 4784 | 1649 |
| Segments violating the a posteriori bound | 0 | 0 |

## Accepted steps by candidate

- baseline suite: fallback: 2539, krylov: 2073, lm: 969, lm_ratio: 8338, newton: 7339, newton_ls: 3351
- hard suite: fallback: 35, krylov: 155, lm: 141, lm_ratio: 17265, newton: 1302, newton_ls: 2781

## Realized contract constants on accepted steps

| Run | Quantity | Count | min | q25 | median | q75 | max |
|---|---|---:|---:|---:|---:|---:|---:|
| baseline suite | Krylov retained fraction rho | 2073 | 0.999999999999998 | 1.000000000000000 | 1.000000000000000 | 1.000000000000000 | 1.000000000000000 |
| baseline suite | Newton line-search step length alpha | 3351 | 4.88e-04 | 3.12e-02 | 1.00e+00 | 1.00e+00 | 1.00e+00 |
| baseline suite | damping mu (LM-type steps) | 21258 | 0.00e+00 | 0.00e+00 | 9.77e-09 | 3.20e-02 | 1.05e+03 |
| baseline suite | envelope A = M^2 + mu (LM-type steps) | 21258 | 1.02e-10 | 1.06e+01 | 6.01e+01 | 4.56e+02 | 1.46e+08 |
| baseline suite | weight a = E / chi^2 (all steps) | 24609 | 6.87e-09 | 5.01e-03 | 1.25e-01 | 9.77e-01 | 2.80e+31 |
| baseline suite | realized ratio actual / (E - loss) | 24609 | 2.76e-04 | 3.48e-01 | 4.99e-01 | 5.00e-01 | 1.39e+02 |
| hard suite | Krylov retained fraction rho | 155 | 0.999999999999999 | 1.000000000000000 | 1.000000000000000 | 1.000000000000000 | 1.000000000000000 |
| hard suite | Newton line-search step length alpha | 2781 | 4.88e-04 | 1.56e-02 | 1.25e-01 | 1.00e+00 | 1.00e+00 |
| hard suite | damping mu (LM-type steps) | 18898 | 0.00e+00 | 2.50e-04 | 6.40e-02 | 2.56e-01 | 2.81e+11 |
| hard suite | envelope A = M^2 + mu (LM-type steps) | 18898 | 1.02e-10 | 1.58e+00 | 1.27e+01 | 7.59e+01 | 2.81e+11 |
| hard suite | weight a = E / chi^2 (all steps) | 21679 | 7.43e-12 | 1.11e-01 | 4.52e-01 | 9.48e+00 | 2.80e+31 |
| hard suite | realized ratio actual / (E - loss) | 21679 | 1.23e-04 | 1.92e-01 | 3.54e-01 | 4.63e-01 | 2.25e+03 |

- baseline suite: realized ratio below 1e-2 in 92 of 24609 steps
- hard suite: realized ratio below 1e-2 in 250 of 21679 steps

## Conservatism of the a posteriori bound on single-merit segments

Ratio of the bound of Corollary 1 to the smallest recorded stationarity measure.

| Run | Count | min | q25 | median | q75 | max |
|---|---:|---:|---:|---:|---:|---:|
| baseline suite | 4784 | 5.36e+01 | 2.93e+04 | 2.07e+05 | 4.49e+06 | 4.89e+11 |
| hard suite | 1649 | 1.53e+01 | 1.27e+04 | 3.71e+05 | 1.05e+07 | 6.57e+12 |

## Per-method summary

### baseline suite

| Method | Trace rows | Accepted steps | Acceptance violations | Nonzero-loss steps | Largest loss | Segments | Segment bound violations | Rows with one merit sequence | Row bound violations | Median row bound | Median min chi | Median bound / min chi |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| l3_branch_pseudo_arclength | 66 | 3742 | 0 | 0 | 0.000e+00 | 1895 | 0 | 0 | 0 | n/a | n/a | n/a |
| l3_certified_box | 62 | 978 | 0 | 0 | 0.000e+00 | 77 | 0 | 0 | 0 | n/a | n/a | n/a |
| l3_framework_hybrid | 66 | 1561 | 0 | 0 | 0.000e+00 | 156 | 0 | 0 | 0 | n/a | n/a | n/a |
| l3_hybrid_local_only | 62 | 542 | 0 | 0 | 0.000e+00 | 68 | 0 | 0 | 0 | n/a | n/a | n/a |
| l3_hybrid_no_box | 66 | 1561 | 0 | 0 | 0.000e+00 | 158 | 0 | 0 | 0 | n/a | n/a | n/a |
| l3_hybrid_no_branch | 66 | 1743 | 0 | 0 | 0.000e+00 | 152 | 0 | 0 | 0 | n/a | n/a | n/a |
| l3_hybrid_no_escape | 66 | 1561 | 0 | 0 | 0.000e+00 | 156 | 0 | 0 | 0 | n/a | n/a | n/a |
| l3_hybrid_no_radial | 66 | 2003 | 0 | 0 | 0.000e+00 | 162 | 0 | 0 | 0 | n/a | n/a | n/a |
| l3_hybrid_no_restarts | 66 | 1367 | 0 | 0 | 0.000e+00 | 139 | 0 | 0 | 0 | n/a | n/a | n/a |
| l3_krylov_lm | 62 | 2943 | 0 | 1 | 1.365e-18 | 62 | 0 | 62 | 0 | 5.772e+02 | 4.041e-06 | 3.977e+07 |
| l3_lm | 62 | 2066 | 0 | 0 | 0.000e+00 | 62 | 0 | 62 | 0 | 5.844e+02 | 1.682e-06 | 1.802e+07 |
| l3_portfolio | 62 | 1000 | 0 | 0 | 0.000e+00 | 62 | 0 | 62 | 0 | 6.926e+02 | 2.922e-04 | 1.631e+06 |
| l3_pseudo_arclength | 66 | 3542 | 0 | 0 | 0.000e+00 | 1635 | 0 | 0 | 0 | n/a | n/a | n/a |

### hard suite

| Method | Trace rows | Accepted steps | Acceptance violations | Nonzero-loss steps | Largest loss | Segments | Segment bound violations | Rows with one merit sequence | Row bound violations | Median row bound | Median min chi | Median bound / min chi |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| hard_default | 16 | 727 | 0 | 0 | 0.000e+00 | 62 | 0 | 0 | 0 | n/a | n/a | n/a |
| hard_no_radial | 16 | 844 | 0 | 0 | 0.000e+00 | 63 | 0 | 0 | 0 | n/a | n/a | n/a |
| hard_no_restarts | 16 | 617 | 0 | 0 | 0.000e+00 | 61 | 0 | 0 | 0 | n/a | n/a | n/a |
| hard_radial_cap140 | 16 | 727 | 0 | 0 | 0.000e+00 | 62 | 0 | 0 | 0 | n/a | n/a | n/a |
| hard_radial_cap40 | 16 | 723 | 0 | 0 | 0.000e+00 | 63 | 0 | 0 | 0 | n/a | n/a | n/a |
| hard_reserve_high | 16 | 645 | 0 | 0 | 0.000e+00 | 65 | 0 | 0 | 0 | n/a | n/a | n/a |
| hard_reserve_low | 16 | 747 | 0 | 0 | 0.000e+00 | 61 | 0 | 0 | 0 | n/a | n/a | n/a |
| hard_restart_large | 16 | 727 | 0 | 0 | 0.000e+00 | 62 | 0 | 0 | 0 | n/a | n/a | n/a |
| hard_restart_small | 16 | 724 | 0 | 0 | 0.000e+00 | 62 | 0 | 0 | 0 | n/a | n/a | n/a |
| l3_framework_hybrid | 108 | 3549 | 0 | 0 | 0.000e+00 | 281 | 0 | 0 | 0 | n/a | n/a | n/a |
| l3_hybrid_no_branch | 80 | 2743 | 0 | 0 | 0.000e+00 | 187 | 0 | 0 | 0 | n/a | n/a | n/a |
| l3_hybrid_no_radial | 108 | 4567 | 0 | 0 | 0.000e+00 | 295 | 0 | 0 | 0 | n/a | n/a | n/a |
| l3_hybrid_no_restarts | 80 | 2173 | 0 | 0 | 0.000e+00 | 217 | 0 | 0 | 0 | n/a | n/a | n/a |
| l3_portfolio | 108 | 2166 | 0 | 0 | 0.000e+00 | 108 | 0 | 108 | 0 | 1.371e+03 | 3.998e-03 | 1.953e+05 |

## Accepted steps by Jacobian oracle

- baseline suite: exactJ: {'steps': 24609}
- hard suite: exactJ: {'steps': 18108}; fdJ: {'steps': 1601}; noisyJ: {'steps': 1970}

## Lemma 1 stress test

4000 random dense instances (dimension 1-40, condition number up to 1e8, damping 1e-12 to 1e6); candidates are built by `make_l3_contract_candidate`.  Margins are relative to the largest of the three exposures; a value at the level of machine precision means that the inequality holds up to roundoff.

| Candidate | Instances | Worst margin of Dlin - max(E_stat, E_mu) | Worst margin of Dlin - E_stat - E_mu | Worst margin of E - rho chi^2/A | Largest loss / exposure | Smallest rho |
|---|---:|---:|---:|---:|---:|---:|
| newton | 3021 | -2.325e-16 | -2.325e-16 | 0.000e+00 | 2.325e-16 | 1.000000000000000 |
| lm | 4000 | 2.774e-16 | -2.858e-03 | 2.774e-16 | 0.000e+00 | 1.000000000000000 |
| krylov | 4000 | 2.774e-16 | -2.858e-03 | 2.774e-16 | 0.000e+00 | 0.999999999999998 |
| fallback | 4000 | 2.037e-16 | -2.858e-03 | 2.037e-16 | 0.000e+00 | 1.000000000000000 |

