# Hard Level-III Benchmark Summary

This file extends the baseline benchmark with deliberately harder tests: low-budget sweeps, finite-difference/noisy Jacobian oracles, and hybrid policy sensitivity.

## Budget Sensitivity

| Budget | Method | Root success | Median residual | Median budget used | Budget exhausted |
|---:|---|---:|---:|---:|---:|
| 80 | l3_framework_hybrid | 5/16 (31.2%) | 8.04e-02 | 73.0 | 7 |
| 80 | l3_hybrid_no_branch | 5/16 (31.2%) | 8.04e-02 | 73.0 | 7 |
| 80 | l3_hybrid_no_radial | 5/16 (31.2%) | 8.04e-02 | 73.0 | 7 |
| 80 | l3_hybrid_no_restarts | 5/16 (31.2%) | 8.04e-02 | 49.0 | 7 |
| 80 | l3_portfolio | 4/16 (25.0%) | 2.06e-01 | 80.0 | 9 |
| 80 | multi_lm | 3/16 (18.8%) | 8.29e-03 | 80.0 | 11 |
| 80 | orig_lm | 3/16 (18.8%) | 8.29e-03 | 80.0 | 9 |
| 120 | l3_framework_hybrid | 5/16 (31.2%) | 9.58e-03 | 109.5 | 7 |
| 120 | l3_hybrid_no_branch | 5/16 (31.2%) | 9.58e-03 | 109.5 | 7 |
| 120 | l3_hybrid_no_radial | 5/16 (31.2%) | 9.58e-03 | 109.5 | 7 |
| 120 | l3_hybrid_no_restarts | 5/16 (31.2%) | 9.58e-03 | 72.0 | 7 |
| 120 | l3_portfolio | 4/16 (25.0%) | 1.88e-01 | 120.0 | 8 |
| 120 | multi_lm | 3/16 (18.8%) | 8.19e-03 | 120.0 | 6 |
| 120 | orig_lm | 3/16 (18.8%) | 8.19e-03 | 119.5 | 1 |
| 200 | l3_framework_hybrid | 7/16 (43.8%) | 1.80e-03 | 190.0 | 6 |
| 200 | l3_hybrid_no_branch | 7/16 (43.8%) | 6.87e-09 | 190.0 | 6 |
| 200 | l3_hybrid_no_radial | 7/16 (43.8%) | 1.80e-03 | 190.0 | 6 |
| 200 | l3_hybrid_no_restarts | 5/16 (31.2%) | 8.19e-03 | 147.0 | 2 |
| 200 | l3_portfolio | 4/16 (25.0%) | 7.31e-02 | 200.0 | 8 |
| 200 | multi_lm | 4/16 (25.0%) | 3.69e-03 | 200.0 | 4 |
| 200 | orig_lm | 3/16 (18.8%) | 5.69e-03 | 123.5 | 1 |
| 350 | l3_framework_hybrid | 11/16 (68.8%) | 3.16e-15 | 302.5 | 2 |
| 350 | l3_hybrid_no_restarts | 11/16 (68.8%) | 3.16e-15 | 246.5 | 2 |
| 350 | l3_hybrid_no_branch | 9/16 (56.2%) | 1.41e-13 | 339.5 | 4 |
| 350 | l3_hybrid_no_radial | 9/16 (56.2%) | 2.02e-10 | 319.0 | 1 |
| 350 | multi_lm | 6/16 (37.5%) | 9.01e-04 | 308.0 | 5 |
| 350 | l3_portfolio | 4/16 (25.0%) | 1.81e-02 | 350.0 | 9 |
| 350 | orig_lm | 3/16 (18.8%) | 5.49e-03 | 123.5 | 1 |
| 500 | l3_framework_hybrid | 16/16 (100.0%) | 1.81e-18 | 302.5 | 2 |
| 500 | l3_hybrid_no_branch | 14/16 (87.5%) | 1.38e-15 | 400.5 | 4 |
| 500 | l3_hybrid_no_restarts | 13/16 (81.2%) | 1.81e-18 | 302.5 | 0 |
| 500 | l3_hybrid_no_radial | 12/16 (75.0%) | 2.90e-15 | 363.0 | 4 |
| 500 | multi_lm | 6/16 (37.5%) | 5.28e-04 | 308.0 | 6 |
| 500 | l3_portfolio | 4/16 (25.0%) | 6.42e-03 | 479.5 | 8 |
| 500 | orig_lm | 3/16 (18.8%) | 5.49e-03 | 123.5 | 2 |

## Oracle Stress

| Oracle | Method | Root success | Median residual | Median budget used | Budget exhausted |
|---|---|---:|---:|---:|---:|
| fdJ | l3_framework_hybrid | 14/14 (100.0%) | 6.61e-16 | 238.0 | 1 |
| fdJ | l3_hybrid_no_radial | 10/14 (71.4%) | 1.63e-13 | 238.5 | 4 |
| fdJ | l3_portfolio | 7/14 (50.0%) | 2.97e-08 | 252.5 | 6 |
| fdJ | multi_lm | 7/14 (50.0%) | 5.16e-08 | 195.5 | 4 |
| fdJ | orig_lm | 5/14 (35.7%) | 2.70e-03 | 82.5 | 1 |
| noisyJ | l3_framework_hybrid | 13/14 (92.9%) | 1.43e-11 | 350.5 | 2 |
| noisyJ | l3_hybrid_no_radial | 8/14 (57.1%) | 1.20e-09 | 435.0 | 5 |
| noisyJ | multi_lm | 8/14 (57.1%) | 9.63e-09 | 345.0 | 5 |
| noisyJ | orig_lm | 6/14 (42.9%) | 5.62e-03 | 118.5 | 0 |
| noisyJ | l3_portfolio | 3/14 (21.4%) | 2.14e-01 | 490.5 | 6 |

## Hybrid Policy Sensitivity

| Policy | Root success | Median residual | Median budget used | Certified | Plain/approx | Budget/iter fail |
|---|---:|---:|---:|---:|---:|---:|
| hard_reserve_high | 15/16 (93.8%) | 2.14e-15 | 298.0 | 10 | 5 | 1 |
| hard_radial_cap40 | 12/16 (75.0%) | 2.66e-15 | 302.5 | 9 | 3 | 3 |
| hard_reserve_low | 12/16 (75.0%) | 3.16e-15 | 302.5 | 9 | 3 | 4 |
| hard_default | 11/16 (68.8%) | 3.16e-15 | 302.5 | 9 | 2 | 4 |
| hard_no_restarts | 11/16 (68.8%) | 3.16e-15 | 246.5 | 9 | 2 | 4 |
| hard_radial_cap140 | 11/16 (68.8%) | 3.16e-15 | 302.5 | 9 | 2 | 4 |
| hard_restart_large | 11/16 (68.8%) | 3.16e-15 | 302.5 | 9 | 2 | 4 |
| hard_restart_small | 11/16 (68.8%) | 3.16e-15 | 302.5 | 9 | 2 | 4 |
| hard_no_radial | 9/16 (56.2%) | 2.02e-10 | 319.0 | 8 | 1 | 5 |

## Radial Probe Usage

| Suite | Method | Rows using radial | Successes | Median radial runs | Median budget used |
|---|---|---:|---:|---:|---:|
| budget_sweep | l3_framework_hybrid | 11 | 10 | 1.0 | 350.0 |
| oracle_stress | l3_framework_hybrid | 14 | 13 | 1.0 | 389.0 |
| policy_sensitivity | hard_default | 5 | 4 | 1.0 | 347.0 |
| policy_sensitivity | hard_no_restarts | 5 | 4 | 1.0 | 327.0 |
| policy_sensitivity | hard_radial_cap140 | 5 | 4 | 1.0 | 347.0 |
| policy_sensitivity | hard_radial_cap40 | 5 | 5 | 1.0 | 350.0 |
| policy_sensitivity | hard_reserve_high | 6 | 6 | 1.0 | 327.0 |
| policy_sensitivity | hard_reserve_low | 5 | 4 | 1.0 | 350.0 |
| policy_sensitivity | hard_restart_large | 5 | 4 | 1.0 | 347.0 |
| policy_sensitivity | hard_restart_small | 5 | 4 | 1.0 | 341.0 |

## Worst Unresolved Root Cases

| Suite | Budget | Oracle | Method | Problem | Start | Status | Residual | Budget used |
|---|---:|---|---|---|---:|---|---:|---:|
| budget_sweep | 80 | exactJ | l3_framework_hybrid | zero_at_infinity_trap1 | 0 | budget_exhausted | 1.80e-03 | 80 |
| budget_sweep | 80 | exactJ | l3_framework_hybrid | zero_at_infinity_trap1 | 1 | budget_exhausted | 1.80e-03 | 80 |
| budget_sweep | 120 | exactJ | l3_framework_hybrid | zero_at_infinity_trap1 | 0 | budget_exhausted | 1.80e-03 | 120 |
| budget_sweep | 120 | exactJ | l3_framework_hybrid | zero_at_infinity_trap1 | 1 | budget_exhausted | 1.80e-03 | 120 |
| budget_sweep | 200 | exactJ | l3_framework_hybrid | zero_at_infinity_trap1 | 0 | budget_exhausted | 1.80e-03 | 200 |
| budget_sweep | 200 | exactJ | l3_framework_hybrid | zero_at_infinity_trap1 | 1 | budget_exhausted | 1.80e-03 | 200 |
| budget_sweep | 350 | exactJ | l3_framework_hybrid | trig50 | 0 | certificate_fail | 5.72e-03 | 349 |
| budget_sweep | 200 | exactJ | l3_framework_hybrid | trig50 | 0 | budget_exhausted | 7.52e-03 | 200 |
| budget_sweep | 120 | exactJ | l3_framework_hybrid | trig50 | 0 | stage_budget_stop | 7.58e-03 | 105 |
| budget_sweep | 200 | exactJ | l3_framework_hybrid | trig50 | 2 | budget_exhausted | 8.87e-03 | 200 |
| budget_sweep | 120 | exactJ | l3_framework_hybrid | trig50 | 2 | stage_budget_stop | 1.16e-02 | 106 |
| budget_sweep | 200 | exactJ | l3_framework_hybrid | trig50 | 1 | stage_budget_stop | 1.56e-02 | 190 |
| budget_sweep | 120 | exactJ | l3_framework_hybrid | trig50 | 1 | stage_budget_stop | 1.69e-02 | 103 |
| budget_sweep | 120 | exactJ | l3_framework_hybrid | trig120 | 0 | stage_budget_stop | 1.72e-02 | 101 |
| budget_sweep | 120 | exactJ | l3_framework_hybrid | trig120 | 1 | stage_budget_stop | 3.09e-02 | 101 |
| budget_sweep | 350 | exactJ | l3_framework_hybrid | broyden_tridiagonal60 | 1 | stage_budget_stop | 4.39e-02 | 340 |
| budget_sweep | 80 | exactJ | l3_framework_hybrid | trig50 | 1 | stage_budget_stop | 7.76e-02 | 70 |
| budget_sweep | 80 | exactJ | l3_framework_hybrid | trig50 | 0 | stage_budget_stop | 8.32e-02 | 71 |
| budget_sweep | 80 | exactJ | l3_framework_hybrid | trig120 | 0 | stage_budget_stop | 1.18e-01 | 73 |
| budget_sweep | 80 | exactJ | l3_framework_hybrid | trig50 | 2 | stage_budget_stop | 1.34e-01 | 70 |
| budget_sweep | 350 | exactJ | l3_framework_hybrid | ill_scaled_sine160 | 1 | stage_budget_stop | 1.36e-01 | 347 |
| budget_sweep | 80 | exactJ | l3_framework_hybrid | trig120 | 1 | stage_budget_stop | 3.20e-01 | 73 |
| budget_sweep | 200 | exactJ | l3_framework_hybrid | ill_scaled_sine160 | 1 | stage_budget_stop | 3.69e-01 | 188 |
| budget_sweep | 120 | exactJ | l3_framework_hybrid | ill_scaled_sine160 | 1 | stage_budget_stop | 3.93e-01 | 101 |
| budget_sweep | 80 | exactJ | l3_framework_hybrid | ill_scaled_sine160 | 1 | stage_budget_stop | 4.18e-01 | 73 |
| budget_sweep | 200 | exactJ | l3_framework_hybrid | broyden_tridiagonal60 | 1 | stage_budget_stop | 1.06e+00 | 190 |
| budget_sweep | 120 | exactJ | l3_framework_hybrid | broyden_tridiagonal60 | 1 | stage_budget_stop | 1.06e+00 | 113 |
| budget_sweep | 80 | exactJ | l3_framework_hybrid | broyden_tridiagonal60 | 1 | stage_budget_stop | 1.06e+00 | 70 |
| budget_sweep | 350 | exactJ | l3_framework_hybrid | broyden_tridiagonal60 | 2 | stage_budget_stop | 1.27e+00 | 342 |
| budget_sweep | 350 | exactJ | l3_framework_hybrid | broyden_tridiagonal120 | 1 | stage_budget_stop | 1.27e+00 | 339 |
| budget_sweep | 200 | exactJ | l3_framework_hybrid | broyden_tridiagonal60 | 2 | stage_budget_stop | 1.27e+00 | 191 |
| budget_sweep | 200 | exactJ | l3_framework_hybrid | broyden_tridiagonal120 | 1 | stage_budget_stop | 1.27e+00 | 188 |
| budget_sweep | 120 | exactJ | l3_framework_hybrid | broyden_tridiagonal60 | 2 | stage_budget_stop | 2.52e+00 | 105 |
| budget_sweep | 80 | exactJ | l3_framework_hybrid | broyden_tridiagonal60 | 2 | stage_budget_stop | 2.52e+00 | 73 |
| budget_sweep | 120 | exactJ | l3_framework_hybrid | broyden_tridiagonal120 | 1 | stage_budget_stop | 3.01e+00 | 100 |
| budget_sweep | 80 | exactJ | l3_framework_hybrid | broyden_tridiagonal120 | 1 | stage_budget_stop | 3.01e+00 | 73 |
| budget_sweep | 200 | exactJ | l3_hybrid_no_branch | zero_at_infinity_trap1 | 0 | budget_exhausted | 6.87e-09 | 200 |
| budget_sweep | 200 | exactJ | l3_hybrid_no_branch | zero_at_infinity_trap1 | 1 | budget_exhausted | 6.87e-09 | 200 |
| budget_sweep | 350 | exactJ | l3_hybrid_no_branch | zero_at_infinity_trap1 | 0 | budget_exhausted | 6.87e-09 | 350 |
| budget_sweep | 350 | exactJ | l3_hybrid_no_branch | zero_at_infinity_trap1 | 1 | budget_exhausted | 6.87e-09 | 350 |
| budget_sweep | 500 | exactJ | l3_hybrid_no_branch | zero_at_infinity_trap1 | 0 | budget_exhausted | 6.87e-09 | 500 |
| budget_sweep | 500 | exactJ | l3_hybrid_no_branch | zero_at_infinity_trap1 | 1 | budget_exhausted | 6.87e-09 | 500 |
| budget_sweep | 120 | exactJ | l3_hybrid_no_branch | zero_at_infinity_trap1 | 0 | budget_exhausted | 3.52e-06 | 120 |
| budget_sweep | 120 | exactJ | l3_hybrid_no_branch | zero_at_infinity_trap1 | 1 | budget_exhausted | 3.52e-06 | 120 |
| budget_sweep | 80 | exactJ | l3_hybrid_no_branch | zero_at_infinity_trap1 | 0 | budget_exhausted | 1.80e-03 | 80 |
| budget_sweep | 80 | exactJ | l3_hybrid_no_branch | zero_at_infinity_trap1 | 1 | budget_exhausted | 1.80e-03 | 80 |
| budget_sweep | 350 | exactJ | l3_hybrid_no_branch | trig50 | 0 | certificate_fail | 5.72e-03 | 349 |
| budget_sweep | 200 | exactJ | l3_hybrid_no_branch | trig50 | 0 | budget_exhausted | 7.52e-03 | 200 |
| budget_sweep | 120 | exactJ | l3_hybrid_no_branch | trig50 | 0 | stage_budget_stop | 7.58e-03 | 105 |
| budget_sweep | 200 | exactJ | l3_hybrid_no_branch | trig50 | 2 | budget_exhausted | 8.87e-03 | 200 |
| budget_sweep | 120 | exactJ | l3_hybrid_no_branch | trig50 | 2 | stage_budget_stop | 1.16e-02 | 106 |
| budget_sweep | 200 | exactJ | l3_hybrid_no_branch | trig50 | 1 | stage_budget_stop | 1.56e-02 | 190 |
| budget_sweep | 120 | exactJ | l3_hybrid_no_branch | trig50 | 1 | stage_budget_stop | 1.69e-02 | 103 |
| budget_sweep | 120 | exactJ | l3_hybrid_no_branch | trig120 | 0 | stage_budget_stop | 1.72e-02 | 101 |
| budget_sweep | 120 | exactJ | l3_hybrid_no_branch | trig120 | 1 | stage_budget_stop | 3.09e-02 | 101 |
| budget_sweep | 350 | exactJ | l3_hybrid_no_branch | broyden_tridiagonal60 | 1 | stage_budget_stop | 4.39e-02 | 340 |
| budget_sweep | 80 | exactJ | l3_hybrid_no_branch | trig50 | 1 | stage_budget_stop | 7.76e-02 | 70 |
| budget_sweep | 80 | exactJ | l3_hybrid_no_branch | trig50 | 0 | stage_budget_stop | 8.32e-02 | 71 |
| budget_sweep | 80 | exactJ | l3_hybrid_no_branch | trig120 | 0 | stage_budget_stop | 1.18e-01 | 73 |
| budget_sweep | 80 | exactJ | l3_hybrid_no_branch | trig50 | 2 | stage_budget_stop | 1.34e-01 | 70 |

## Notes

- Budget sweeps use the hardest exact-J root cases from the baseline suite and budgets 80, 120, 200, 350, and 500.
- Oracle stress keeps the residual function exact but replaces the Jacobian by either a forward finite-difference Jacobian or a deterministic dense perturbation of the analytic Jacobian.
- Policy sensitivity keeps the hard exact-J cases at budget 350 and varies radial stage caps, restart atlas size, and budget reservation scale.
- The finite-difference Jacobian is counted as one charged Jacobian call, matching the black-box oracle accounting used by the rest of the benchmark; the table is therefore an algorithmic robustness stress, not a wall-clock finite-difference cost model.
