# Level-III Benchmark Summary

Root-case success excludes the deliberate no-root scalar test and is computed over cases attempted by each method.
Every method call uses the same user-level evaluation budget: `500` total `F/J` calls.  All listed starts are projected outside the far-start norm floor before benchmarking.

| Method | Root success | Median residual on root cases | Median budget used | Budget exhausted | Median nfev | Median njev | Median iter | Total rejected | Traps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| l3_framework_hybrid | 62/62 (100.0%) | 6.18e-19 | 157.0 | 5 | 25.0 | 135.0 | 11.0 | 2862 | 1 |
| l3_hybrid_no_box | 62/62 (100.0%) | 6.18e-19 | 157.0 | 6 | 25.0 | 135.0 | 11.0 | 2658 | 0 |
| l3_hybrid_no_escape | 62/62 (100.0%) | 6.18e-19 | 157.0 | 5 | 25.0 | 135.0 | 11.0 | 2862 | 1 |
| l3_hybrid_no_branch | 60/62 (96.8%) | 5.34e-18 | 157.0 | 7 | 25.0 | 135.0 | 11.0 | 3270 | 1 |
| l3_hybrid_no_restarts | 59/62 (95.2%) | 6.18e-19 | 159.0 | 4 | 33.5 | 102.0 | 11.0 | 3977 | 0 |
| l3_hybrid_no_radial | 58/62 (93.5%) | 2.93e-16 | 160.5 | 7 | 25.0 | 134.0 | 11.0 | 2675 | 1 |
| multi_lm | 44/62 (71.0%) | 8.10e-10 | 92.5 | 7 | 65.5 | 27.0 | 27.0 | 1244 | 13 |
| multi_newton_armijo | 42/62 (67.7%) | 9.43e-10 | 45.5 | 16 | 35.0 | 11.0 | 11.0 | 7267 | 4 |
| l3_certified_box | 41/62 (66.1%) | 3.27e-15 | 343.0 | 23 | 23.5 | 227.5 | 8.5 | 8651 | 0 |
| multi_krylov_lm | 41/62 (66.1%) | 3.13e-09 | 117.5 | 13 | 81.0 | 36.5 | 36.5 | 1131 | 9 |
| l3_hybrid_local_only | 40/62 (64.5%) | 3.08e-15 | 100.5 | 0 | 17.5 | 17.0 | 6.0 | 2229 | 4 |
| l3_portfolio | 35/62 (56.5%) | 2.19e-09 | 26.0 | 18 | 17.0 | 8.5 | 8.5 | 15964 | 10 |
| orig_newton_armijo | 30/62 (48.4%) | 4.42e-08 | 26.0 | 11 | 17.0 | 8.5 | 8.5 | 5898 | 13 |
| orig_lm | 29/62 (46.8%) | 2.45e-07 | 31.5 | 2 | 21.5 | 9.0 | 9.0 | 617 | 28 |
| l3_branch_pseudo_arclength | 29/62 (46.8%) | 4.23e+00 | 440.5 | 7 | 263.5 | 146.0 | 34.5 | 220 | 0 |
| orig_krylov_lm | 28/62 (45.2%) | 6.22e-07 | 38.5 | 10 | 27.0 | 11.5 | 11.5 | 630 | 22 |
| l3_lm | 27/62 (43.5%) | 5.58e-07 | 56.0 | 18 | 37.0 | 17.5 | 17.5 | 10585 | 13 |
| l3_krylov_lm | 24/62 (38.7%) | 1.89e-03 | 95.0 | 16 | 63.0 | 28.0 | 28.0 | 9787 | 10 |
| l3_pseudo_arclength | 24/62 (38.7%) | 1.10e+00 | 394.0 | 2 | 281.0 | 113.0 | 28.0 | 1602 | 1 |
| orig_pseudo_arclength | 23/62 (37.1%) | 9.45e-01 | 338.0 | 0 | 253.0 | 85.0 | 28.0 | 2 | 3 |

## Hybrid Ablation Study

| Method | Root success | Median residual | Median budget | Certified | Approx/plain | Budget/iter fail | Stationary/cert fail | Diverged/escape |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| l3_framework_hybrid | 62/62 (100.0%) | 6.18e-19 | 157.0 | 56 | 6 | 3 | 1 | 0 |
| l3_hybrid_no_box | 62/62 (100.0%) | 6.18e-19 | 157.0 | 56 | 6 | 4 | 0 | 0 |
| l3_hybrid_no_escape | 62/62 (100.0%) | 6.18e-19 | 157.0 | 56 | 6 | 3 | 1 | 0 |
| l3_hybrid_no_branch | 60/62 (96.8%) | 5.34e-18 | 157.0 | 54 | 6 | 5 | 1 | 0 |
| l3_hybrid_no_restarts | 59/62 (95.2%) | 6.18e-19 | 159.0 | 55 | 4 | 7 | 0 | 0 |
| l3_hybrid_no_radial | 58/62 (93.5%) | 2.93e-16 | 160.5 | 52 | 6 | 7 | 1 | 0 |
| l3_hybrid_local_only | 40/62 (64.5%) | 3.08e-15 | 100.5 | 36 | 4 | 13 | 11 | 2 |

## Terminal Declaration / Failure Taxonomy

| Method | Certified | Root | Approx | Budget/iter | Stationary/cert | Diverged/escape | Box/exclusion | Branch exhausted | Other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| l3_framework_hybrid | 56 | 6 | 0 | 3 | 1 | 0 | 0 | 0 | 0 |
| l3_hybrid_no_box | 56 | 6 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| l3_hybrid_no_escape | 56 | 6 | 0 | 3 | 1 | 0 | 0 | 0 | 0 |
| l3_hybrid_no_branch | 54 | 6 | 0 | 5 | 1 | 0 | 0 | 0 | 0 |
| l3_hybrid_no_restarts | 55 | 4 | 0 | 7 | 0 | 0 | 0 | 0 | 0 |
| l3_hybrid_no_radial | 52 | 6 | 0 | 7 | 1 | 0 | 0 | 0 | 0 |
| multi_lm | 0 | 44 | 9 | 7 | 4 | 2 | 0 | 0 | 0 |
| multi_newton_armijo | 0 | 42 | 5 | 17 | 0 | 2 | 0 | 0 | 0 |
| l3_certified_box | 34 | 0 | 7 | 18 | 0 | 2 | 5 | 0 | 0 |
| multi_krylov_lm | 0 | 41 | 4 | 14 | 5 | 2 | 0 | 0 | 0 |
| l3_hybrid_local_only | 36 | 4 | 0 | 13 | 11 | 2 | 0 | 0 | 0 |
| l3_portfolio | 0 | 35 | 6 | 18 | 5 | 2 | 0 | 0 | 0 |
| orig_newton_armijo | 0 | 30 | 10 | 11 | 4 | 2 | 0 | 0 | 9 |
| l3_branch_pseudo_arclength | 25 | 0 | 5 | 3 | 0 | 0 | 0 | 33 | 0 |
| orig_lm | 0 | 29 | 6 | 2 | 22 | 2 | 0 | 0 | 5 |
| orig_krylov_lm | 0 | 28 | 5 | 11 | 17 | 2 | 0 | 0 | 3 |
| l3_lm | 0 | 27 | 6 | 20 | 11 | 2 | 0 | 0 | 0 |
| l3_krylov_lm | 0 | 24 | 4 | 25 | 11 | 2 | 0 | 0 | 0 |
| l3_pseudo_arclength | 0 | 24 | 1 | 2 | 0 | 0 | 0 | 0 | 39 |
| orig_pseudo_arclength | 0 | 23 | 1 | 0 | 2 | 0 | 0 | 0 | 40 |

## Per-Problem Median Residual

| Problem | l3_branch_pseudo_arclength | l3_certified_box | l3_framework_hybrid | l3_hybrid_local_only | l3_hybrid_no_box | l3_hybrid_no_branch | l3_hybrid_no_escape | l3_hybrid_no_radial | l3_hybrid_no_restarts | l3_krylov_lm | l3_lm | l3_portfolio | l3_pseudo_arclength | multi_krylov_lm | multi_lm | multi_newton_armijo | orig_krylov_lm | orig_lm | orig_newton_armijo | orig_pseudo_arclength |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| abs_shift2 | 1.0e+01 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 2.7e-01 | 2.7e-01 | 0.0e+00 | 5.8e-01 | 2.0e-11 | 2.0e-11 | 0.0e+00 | 2.0e-11 | 2.0e-11 | 0.0e+00 | 2.8e-10 |
| brown_almost_linear10 | 2.1e-14 | 3.1e-15 | 4.0e-15 | 3.1e-15 | 4.0e-15 | 4.0e-15 | 4.0e-15 | 6.9e-15 | 4.0e-15 | 1.0e-11 | 1.0e-11 | 3.3e-13 | 1.1e+00 | 1.5e-10 | 5.6e-12 | 2.5e-10 | 5.0e-01 | 5.0e-01 | 5.4e-08 | 1.1e+00 |
| broyden_tridiagonal120 | 1.3e+01 | 2.1e+00 | 1.1e-14 | 5.3e+00 | 1.1e-14 | 1.1e-14 | 1.1e-14 | 1.1e-14 | 1.1e+00 | 1.1e+00 | 1.8e+00 | 1.9e+00 | 5.5e+00 | 1.0e+00 | 1.0e+00 | 6.6e-01 | 1.0e+00 | 1.0e+00 | 4.6e+00 | 5.5e+00 |
| broyden_tridiagonal20 | 1.8e-15 | 1.2e+00 | 1.7e-15 | 1.5e+00 | 1.7e-15 | 1.7e-15 | 1.7e-15 | 2.3e-15 | 1.7e-15 | 1.2e+00 | 1.2e+00 | 1.3e+00 | 4.2e-10 | 1.2e+00 | 6.2e-10 | 2.4e+00 | 1.2e+00 | 1.2e+00 | 2.4e+00 | 2.0e-09 |
| broyden_tridiagonal60 | 3.7e-15 | 1.1e+00 | 3.0e-15 | 1.1e+00 | 3.0e-15 | 3.0e-15 | 3.0e-15 | 3.0e-15 | 1.1e+00 | 1.1e+00 | 1.1e+00 | 1.1e+00 | 2.6e+00 | 7.8e-09 | 1.2e-09 | 1.1e-09 | 1.1e+00 | 1.1e+00 | 4.2e+00 | 2.6e+00 |
| coupled_sine60 | 1.4e+01 | 2.2e-16 | 2.8e-16 | 2.2e-16 | 2.8e-16 | 2.8e-16 | 2.8e-16 | 2.8e-16 | 2.8e-16 | 1.3e-12 | 4.8e-13 | 2.0e-09 | 6.8e+00 | 3.8e-09 | 3.8e-09 | 2.0e-09 | 3.8e-09 | 3.8e-09 | 2.0e-09 | 6.8e+00 |
| cubic_multibasin80 | 0.0e+00 | 3.4e+00 | 0.0e+00 | 3.4e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 3.4e+00 | 3.4e+00 | 3.4e+00 | 1.5e-11 | 3.4e-12 | 3.4e-12 | 3.3e-12 | 3.4e+00 | 3.4e+00 | 3.4e+00 | 2.4e-10 |
| extended_rosenbrock40 | 9.0e+01 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 3.3e+00 | 3.6e+00 | 0.0e+00 | 4.4e+02 | 9.0e-11 | 5.3e-10 | 0.0e+00 | 9.0e-11 | 5.3e-10 | 0.0e+00 | 4.4e+02 |
| freudenstein_roth2 | 3.4e-15 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 8.6e-10 | 8.6e-10 | 1.2e-13 | 2.9e-11 | 3.2e-11 | 3.2e-11 | 1.2e-13 | 3.2e-11 | 3.2e-11 | 1.2e-13 | 2.7e-09 |
| ill_scaled_sine160 | 1.7e+02 | 7.3e-02 | 1.4e-15 | 1.5e-01 | 1.4e-15 | 1.4e-15 | 1.4e-15 | 8.3e-02 | 1.4e-15 | 1.8e+00 | 1.2e-01 | 7.3e-02 | 3.3e+01 | 1.6e+00 | 1.8e-01 | 7.3e-02 | 1.6e+00 | 1.8e-01 | 7.3e-02 | 3.3e+01 |
| no_root_scalar | 1.8e+01 | 1.0e+00 | 1.0e+00 | 1.0e+00 | 1.0e+00 | 1.0e+00 | 1.0e+00 | 1.0e+00 | 1.0e+00 | 1.0e+00 | 1.0e+00 | 1.0e+00 | 4.7e+01 | 1.0e+00 | 1.0e+00 | 1.0e+00 | 1.0e+00 | 1.0e+00 | 1.0e+00 | 4.7e+01 |
| nonlinear_bvp120 | 5.0e+00 | 2.6e-08 | 1.8e-18 | 1.2e-17 | 1.8e-18 | 1.8e-18 | 1.8e-18 | 1.8e-18 | 1.8e-18 | 1.9e-01 | 5.6e-07 | 2.7e-08 | 5.0e-01 | 1.7e-01 | 9.8e-08 | 1.4e-09 | 1.7e-01 | 8.5e-06 | 2.7e-08 | 5.0e-01 |
| nonlinear_bvp50 | 3.1e-08 | 2.9e-17 | 1.8e-19 | 1.8e-19 | 1.8e-19 | 1.8e-19 | 1.8e-19 | 1.8e-19 | 1.8e-19 | 9.9e-02 | 1.6e-10 | 4.1e-09 | 3.1e-08 | 9.9e-02 | 1.0e-08 | 1.8e-10 | 9.9e-02 | 2.2e-06 | 4.1e-09 | 1.9e-06 |
| powell_singular4 | 3.5e+01 | 4.7e-07 | 4.9e-09 | 4.9e-09 | 4.9e-09 | 4.9e-09 | 4.9e-09 | 4.9e-09 | 4.9e-09 | 5.6e-07 | 5.6e-07 | 6.2e-07 | 2.5e+02 | 4.8e-07 | 4.8e-07 | 4.8e-07 | 6.2e-07 | 6.2e-07 | 6.2e-07 | 2.5e+02 |
| rosenbrock2 | 1.4e+01 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 3.1e-01 | 3.1e-01 | 0.0e+00 | 6.0e+02 | 1.6e-09 | 1.6e-09 | 0.0e+00 | 1.6e-09 | 1.6e-09 | 0.0e+00 | 6.0e+02 |
| shifted_cubic_multibasin100 | 1.0e-15 | 1.4e-15 | 4.2e-16 | 1.4e-15 | 4.2e-16 | 4.2e-16 | 4.2e-16 | 4.2e-16 | 4.2e-16 | 1.0e-10 | 9.0e-11 | 1.5e-12 | 2.1e-15 | 7.8e-11 | 7.8e-11 | 1.3e-11 | 6.5e-10 | 5.1e-09 | 8.5e-09 | 2.3e-12 |
| sine_multibasin120 | 5.0e-35 | 1.5e-10 | 6.7e-15 | 9.8e-01 | 6.7e-15 | 6.7e-15 | 6.7e-15 | 6.7e-15 | 4.4e-15 | 6.7e-09 | 1.6e-12 | 1.5e-10 | 3.5e-19 | 1.6e-09 | 1.2e-10 | 6.7e-15 | 5.0e-09 | 5.0e-09 | 9.8e-01 | 2.4e-10 |
| trig10 | 2.3e+01 | 8.4e-02 | 6.1e-25 | 1.0e-01 | 6.1e-25 | 6.1e-25 | 6.1e-25 | 5.1e-18 | 6.1e-25 | 5.4e-03 | 7.0e-03 | 6.0e-03 | 5.0e+01 | 7.9e-09 | 8.1e-10 | 9.8e-01 | 5.9e-03 | 5.9e-03 | 1.1e+00 | 5.0e+01 |
| trig120 | 1.1e+03 | 2.1e-01 | 3.9e-25 | 9.9e+00 | 3.9e-25 | 3.9e-25 | 3.9e-25 | 2.7e-15 | 3.9e-25 | 2.6e-02 | 7.4e-03 | 7.4e-02 | 8.7e+02 | 7.0e-10 | 4.0e-10 | 6.5e+00 | 1.7e-02 | 1.0e-02 | 6.5e+00 | 8.7e+02 |
| trig50 | 2.4e+02 | 3.1e-02 | 2.4e-25 | 2.0e-01 | 2.4e-25 | 2.4e-25 | 2.4e-25 | 1.1e-03 | 2.4e-25 | 1.9e-03 | 3.9e-03 | 6.7e-03 | 2.8e+02 | 2.3e-03 | 1.1e-03 | 1.1e+00 | 9.9e-03 | 8.9e-03 | 1.1e+00 | 2.8e+02 |
| zero_at_infinity_trap1 | 0.0e+00 | 1.1e-03 | 0.0e+00 | 1.1e-03 | 0.0e+00 | 6.9e-09 | 0.0e+00 | 0.0e+00 | 0.0e+00 | 1.8e-03 | 1.8e-03 | 1.1e-03 | 1.0e-10 | 1.8e-03 | 1.8e-03 | 1.1e-03 | 1.8e-03 | 1.8e-03 | 1.1e-03 | 4.9e-12 |

## High-Dimensional Multibasin / Multistationary Slice

| Method | Root success | Median residual | Median budget used | Median nfev | Traps |
|---|---:|---:|---:|---:|---:|
| l3_branch_pseudo_arclength | 9/9 (100.0%) | 4.97e-35 | 390.0 | 179.0 | 0 |
| l3_certified_box | 5/9 (55.6%) | 1.49e-10 | 344.0 | 16.0 | 0 |
| l3_framework_hybrid | 9/9 (100.0%) | 4.20e-16 | 156.0 | 19.0 | 0 |
| l3_hybrid_local_only | 4/9 (44.4%) | 9.78e-01 | 66.0 | 13.0 | 4 |
| l3_hybrid_no_box | 9/9 (100.0%) | 4.20e-16 | 156.0 | 19.0 | 0 |
| l3_hybrid_no_branch | 9/9 (100.0%) | 4.20e-16 | 156.0 | 19.0 | 0 |
| l3_hybrid_no_escape | 9/9 (100.0%) | 4.20e-16 | 156.0 | 19.0 | 0 |
| l3_hybrid_no_radial | 9/9 (100.0%) | 4.20e-16 | 156.0 | 19.0 | 0 |
| l3_hybrid_no_restarts | 9/9 (100.0%) | 4.20e-16 | 165.0 | 24.0 | 0 |
| l3_krylov_lm | 5/9 (55.6%) | 6.75e-09 | 17.0 | 11.0 | 4 |
| l3_lm | 5/9 (55.6%) | 8.96e-11 | 17.0 | 11.0 | 4 |
| l3_portfolio | 5/9 (55.6%) | 1.49e-10 | 15.0 | 10.0 | 4 |
| l3_pseudo_arclength | 8/9 (88.9%) | 2.39e-13 | 293.0 | 208.0 | 0 |
| multi_krylov_lm | 9/9 (100.0%) | 5.91e-11 | 26.0 | 17.0 | 0 |
| multi_lm | 9/9 (100.0%) | 5.91e-11 | 23.0 | 16.0 | 0 |
| multi_newton_armijo | 9/9 (100.0%) | 3.27e-12 | 28.0 | 18.0 | 0 |
| orig_krylov_lm | 5/9 (55.6%) | 5.03e-09 | 15.0 | 10.0 | 4 |
| orig_lm | 5/9 (55.6%) | 5.08e-09 | 15.0 | 10.0 | 4 |
| orig_newton_armijo | 4/9 (44.4%) | 9.77e-01 | 15.0 | 10.0 | 4 |
| orig_pseudo_arclength | 8/9 (88.9%) | 2.17e-10 | 253.0 | 188.0 | 0 |

## Non-Globalization Divergence Trap Slice

| Method | Root success | Escaped/diverged | Median residual | Median x-norm | Median budget used |
|---|---:|---:|---:|---:|---:|
| l3_branch_pseudo_arclength | 2/2 (100.0%) | 0/2 | 0.00e+00 | 0.00e+00 | 238.0 |
| l3_certified_box | 0/2 (0.0%) | 2/2 | 1.12e-03 | 8.90e+02 | 50.0 |
| l3_framework_hybrid | 2/2 (100.0%) | 0/2 | 0.00e+00 | 0.00e+00 | 282.0 |
| l3_hybrid_local_only | 0/2 (0.0%) | 2/2 | 1.12e-03 | 8.90e+02 | 26.0 |
| l3_hybrid_no_box | 2/2 (100.0%) | 0/2 | 0.00e+00 | 0.00e+00 | 282.0 |
| l3_hybrid_no_branch | 0/2 (0.0%) | 0/2 | 6.87e-09 | 1.45e+08 | 500.0 |
| l3_hybrid_no_escape | 2/2 (100.0%) | 0/2 | 0.00e+00 | 0.00e+00 | 282.0 |
| l3_hybrid_no_radial | 2/2 (100.0%) | 0/2 | 0.00e+00 | 0.00e+00 | 282.0 |
| l3_hybrid_no_restarts | 2/2 (100.0%) | 0/2 | 0.00e+00 | 0.00e+00 | 282.0 |
| l3_krylov_lm | 0/2 (0.0%) | 2/2 | 1.83e-03 | 5.46e+02 | 95.0 |
| l3_lm | 0/2 (0.0%) | 2/2 | 1.83e-03 | 5.46e+02 | 95.0 |
| l3_portfolio | 0/2 (0.0%) | 2/2 | 1.12e-03 | 8.90e+02 | 26.0 |
| l3_pseudo_arclength | 2/2 (100.0%) | 0/2 | 1.03e-10 | 1.03e-10 | 250.0 |
| multi_krylov_lm | 0/2 (0.0%) | 2/2 | 1.80e-03 | 5.55e+02 | 308.0 |
| multi_lm | 0/2 (0.0%) | 2/2 | 1.80e-03 | 5.55e+02 | 308.0 |
| multi_newton_armijo | 0/2 (0.0%) | 2/2 | 1.12e-03 | 8.90e+02 | 177.5 |
| orig_krylov_lm | 0/2 (0.0%) | 2/2 | 1.80e-03 | 5.55e+02 | 44.0 |
| orig_lm | 0/2 (0.0%) | 2/2 | 1.80e-03 | 5.55e+02 | 44.0 |
| orig_newton_armijo | 0/2 (0.0%) | 2/2 | 1.12e-03 | 8.90e+02 | 26.0 |
| orig_pseudo_arclength | 2/2 (100.0%) | 0/2 | 4.89e-12 | 4.89e-12 | 221.0 |

## Notes

## Contract Logging Summary

| Candidate | Accepted contracts | Trial evaluations |
|---|---:|---:|
| fallback | 2539 | 8622 |
| krylov | 2073 | 13473 |
| lm | 969 | 13836 |
| lm_ratio | 8338 | 10800 |
| newton | 7339 | 7977 |
| newton_ls | 3351 | 36913 |

| Method | Contract accepts | Sum E | Sum loss | Sum actual decrease | Sum weight | Median post-run chi bound |
|---|---:|---:|---:|---:|---:|---:|
| l3_branch_pseudo_arclength | 3742 | 9.72e+00 | 0.00e+00 | 4.71e+00 | 4.02e+04 | n/a |
| l3_certified_box | 978 | 6.16e+06 | 0.00e+00 | 3.32e+06 | 8.35e+10 | n/a |
| l3_framework_hybrid | 1561 | 6.43e+06 | 0.00e+00 | 3.07e+06 | 4.16e+10 | n/a |
| l3_hybrid_local_only | 542 | 3.77e+06 | 0.00e+00 | 2.20e+06 | 8.35e+10 | n/a |
| l3_hybrid_no_box | 1561 | 6.42e+06 | 0.00e+00 | 3.06e+06 | 4.16e+10 | n/a |
| l3_hybrid_no_branch | 1743 | 6.43e+06 | 0.00e+00 | 3.07e+06 | 2.00e+32 | n/a |
| l3_hybrid_no_escape | 1561 | 6.43e+06 | 0.00e+00 | 3.07e+06 | 4.16e+10 | n/a |
| l3_hybrid_no_radial | 2003 | 4.04e+08 | 0.00e+00 | 1.92e+08 | 4.16e+10 | n/a |
| l3_hybrid_no_restarts | 1367 | 4.57e+06 | 0.00e+00 | 2.21e+06 | 4.16e+10 | n/a |
| l3_krylov_lm | 2943 | 4.70e+06 | 1.37e-18 | 2.20e+06 | 6.15e+10 | 5.77e+02 |
| l3_lm | 2066 | 4.70e+06 | 0.00e+00 | 2.20e+06 | 6.15e+10 | 5.84e+02 |
| l3_portfolio | 1000 | 3.77e+06 | 0.00e+00 | 2.20e+06 | 8.35e+10 | 6.93e+02 |
| l3_pseudo_arclength | 3542 | 9.11e+00 | 0.00e+00 | 4.42e+00 | 4.06e+04 | n/a |

- Level-III variants use exact dense spectral envelopes in these experiments; evaluation errors are zero.
- `Median post-run chi bound` is reported only for local solves with a single merit sequence; composite rows that merge homotopy, box, restart, or hybrid subcontexts are marked `n/a`.
- Final residual and stationarity reports are direct diagnostic evaluations at the returned point, separate from the solver's charged `F/J` budget.  This prevents budget sentinels from being reported as mathematical residuals.
- All original starts are deterministically projected outside `max(2.5, 0.45 sqrt(n))` in Euclidean norm; generic restart atlases no longer include the exact zero vector.
- `multi_*` methods are classical solvers restarted from the same far-start deterministic atlas used by the framework; they expose how much improvement comes from restarts alone under the common budget.
- `l3_framework_hybrid` is the integrated Level-III controller: it uses stage-reserved budgets for a cheap LM sprint, contracted radial probes, early far-seed LM probes, a short Level-III local portfolio, adaptive stationary-point escape, ranked deterministic far seeds, pseudo-arclength branch tracking, and finally box exclusion/Krawczyk certification under one residual/certificate ledger.
- Contracted radial probes never insert the exact zero vector.  They screen and residual-rank small nonzero contractions of the original start or current incumbent, cap each radial local solve's stage budget, and are reported through the `radial_runs` and component-status fields.  The ablation row `l3_hybrid_no_radial` measures their contribution.
- For high-dimensional cases (`n >= 30`), the framework reserves budget for later global layers, probes and ranks seed candidates before launching solves, prioritizes Krylov/LM candidates, and skips low-dimensional branch/box layers unless their assumptions are appropriate.
- Pseudo-arclength methods now participate in every problem, including `n >= 100`, but their path and branch queues are capped and charged against the same `F/J` budget.
- `zero_at_infinity_trap1` is a deliberate globalization counterexample: `F(x)=x/(1+x^2)` has the unique finite zero `x=0`, while the residual also tends to zero as `|x|` grows.  Residual-only stopping is therefore not accepted unless the returned point stays inside the finite search envelope.
- The high-dimensional suite includes extended Rosenbrock-40, Broyden tridiagonal-60/120, Trig-50/120, nonlinear BVP-50/120, coupled sine chain-60, ill-scaled sine chain-160, coupled cubic multibasin-80, shifted coupled cubic multibasin-100, and coupled sine multibasin-120.
- The multibasin stress tests place starts at exact or near nonzero least-squares stationary traps: constant `+/-1/sqrt(3)` for cubic double wells, shifted `0.37 +/- 1/sqrt(3)` for the shifted double well, and `pi/6` for the sine system.
- The adaptive escape layer is only available to `l3_framework_hybrid`: after a nonzero stationary/certificate failure, it uses local near-null Jacobian directions and radial contraction probes to spend a few budget units on root-seeking escape channels.
- `l3_certified_box` adds local box exclusion and sampled Krawczyk inclusion.  The benchmark functions do not provide symbolic interval extensions, so this is an interval-style enclosure with safety inflation rather than a proof assistant.
- `l3_branch_pseudo_arclength` tracks the anchor homotopy `H_a(x,lambda)=lambda F(x)+(1-lambda)(x-a)` with a path-state queue and Krawczyk endpoint checks.
- `excluded_no_root` means no root was certified in the searched local box, not in the whole mathematical domain unless that box is externally supplied as the full domain.
- The no-root scalar case is included to expose stationary non-root traps; only the box layer attempts no-root exclusion.
