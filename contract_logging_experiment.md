# Per-Step Contract Logging Experiment

This note documents the logged benchmark driver
`JSC/run_level3_benchmarks_logged.py` and the numerical run stored in
`JSC/benchmark_results_logged/`.

The original `run_level3_benchmarks.py` was left unchanged.  The logged driver
is a copy with instrumentation added to the Level-III action-contract layers.

## What Is Logged

The local solver `l3_solve_context` now records one trace record for every
accepted contract step.  The trace includes:

- accepted candidate family: `newton_ls`, `lm`, `krylov`, or `fallback`;
- iteration and backtracking index;
- certified exposure `E`;
- model/linearization loss `lin_loss`;
- actual merit decrease;
- acceptance threshold;
- merit, residual, and stationarity before and after the step;
- `a_weight = E / chi_before^2`, used as the computable denominator in the
  post-run stationarity ledger for a single local merit sequence;
- LM damping `mu`, envelope `A`, Krylov retained fraction `rho`, linear-model
  decrease `Dlin`, stationarity exposure `E_stat`, damping exposure `E_mu`,
  step norm, net exposure, and empirical efficiency;
- number of trial residual evaluations spent in that accepted iteration;
- candidate names tried before acceptance.

The pseudo-arclength corrector `l3_corrector_state` now uses the same
`ContractCandidate` machinery and logs accepted `newton`, `lm`, and `fallback`
corrector steps.  Its records carry a path or branch stage label.

Composite methods aggregate internal traces:

- `l3_certified_box` absorbs traces from local solves launched inside boxes;
- `l3_pseudo_arclength` absorbs path-corrector and endpoint local traces;
- `l3_branch_pseudo_arclength` absorbs branch-corrector and endpoint traces;
- `l3_framework_hybrid` absorbs traces from internal local, branch, box, and
  escape stages.

For nested aggregation, `stage` records the inner solver stage when present,
and `outer_stage` records the outer hybrid/box/branch layer that absorbed it.

## Output Files

The experiment writes:

- `level3_benchmark_results.csv`: row-level results without full trace payloads;
- `level3_benchmark_results.json`: row-level results with full traces;
- `level3_contract_traces.jsonl`: one JSON object per top-level row that has
  accepted contract steps;
- `level3_benchmark_summary.md`: summary tables and notes;
- `level3_benchmark_summary_by_method.csv`;
- `level3_benchmark_summary_by_problem.csv`.

The JSONL trace file has 399 top-level rows and 14,438 accepted contract steps.

## Aggregate Contract Counts

| Candidate | Accepted contracts | Trial evaluations |
|---|---:|---:|
| fallback | 2535 | 8097 |
| krylov | 2041 | 12650 |
| lm | 902 | 12304 |
| newton | 7055 | 7693 |
| newton_ls | 1905 | 21933 |

The high `newton` count comes from Level-III homotopy correctors.  The
`newton_ls` count comes from local nonlinear-equation solves.

## Trace Coverage By Method

| Method | Trace rows | Accepted contract steps |
|---|---:|---:|
| `l3_branch_pseudo_arclength` | 66 | 3742 |
| `l3_certified_box` | 62 | 978 |
| `l3_framework_hybrid` | 19 | 167 |
| `l3_krylov_lm` | 62 | 2943 |
| `l3_lm` | 62 | 2066 |
| `l3_portfolio` | 62 | 1000 |
| `l3_pseudo_arclength` | 66 | 3542 |

The hybrid method has only 19 rows with trace records because many of its
successful runs terminate in the initial classical LM sprint or seed LM
stages, which are deliberately left as classical baselines without
contract-level instrumentation.

## Numerical Outcome

The logged instrumentation does not change the main success counts.  Under the
same 500-call budget:

| Method | Root success | Median residual on root cases | Median budget used | Traps |
|---|---:|---:|---:|---:|
| `l3_framework_hybrid` | 58/62 (93.5%) | 2.93e-16 | 160.5 | 1 |
| `multi_lm` | 44/62 (71.0%) | 8.10e-10 | 92.5 | 13 |
| `multi_newton_armijo` | 42/62 (67.7%) | 9.43e-10 | 45.5 | 4 |
| `multi_krylov_lm` | 41/62 (66.1%) | 3.13e-09 | 117.5 | 9 |
| `l3_certified_box` | 41/62 (66.1%) | 3.27e-15 | 343.0 | 0 |
| `l3_portfolio` | 35/62 (56.5%) | 2.19e-09 | 26.0 | 10 |
| `orig_newton_armijo` | 30/62 (48.4%) | 4.42e-08 | 26.0 | 13 |
| `orig_lm` | 29/62 (46.8%) | 2.45e-07 | 31.5 | 28 |
| `l3_branch_pseudo_arclength` | 29/62 (46.8%) | 4.23e+00 | 440.5 | 0 |
| `orig_krylov_lm` | 28/62 (45.2%) | 6.22e-07 | 38.5 | 22 |
| `l3_lm` | 27/62 (43.5%) | 5.58e-07 | 56.0 | 13 |
| `l3_krylov_lm` | 24/62 (38.7%) | 1.89e-03 | 95.0 | 10 |
| `l3_pseudo_arclength` | 24/62 (38.7%) | 1.10e+00 | 394.0 | 1 |
| `orig_pseudo_arclength` | 23/62 (37.1%) | 9.45e-01 | 338.0 | 3 |

## Interpretation For The Paper

The trace data supports the paper's strongest defensible framing: the method
is not merely an LM/Krylov/fallback selector.  It is an action-contract
interface.  A local correction, a homotopy corrector step, a branch endpoint
polish, or a box-launched local solve can enter the same ledger when it returns
a computable acceptance certificate.

The local rows also provide the cleanest theorem-to-data bridge.  For
`l3_lm`, `l3_krylov_lm`, and `l3_portfolio`, the logged sequence has one merit
function and one stationarity measure, so the post-run stationarity ledger is
meaningful as a local diagnostic.  For composite rows, the logs merge multiple
contexts and sometimes augmented homotopy residuals; therefore the summary
marks the post-run chi bound as `n/a` rather than presenting a misleading
single scalar.

## Caveats

The experiments still use dense Jacobians and dense spectral envelopes.  They
are robustness experiments, not matrix-free scalability experiments.

Krawczyk and box modules use sampled/local enclosure logic because the
benchmark problems do not provide symbolic interval extensions.  They should
be described as interval-style numerical certification, not as a formal proof
assistant.

The next numerical step for a JSC submission should be ablation, not more raw
success tables: remove certificate screening, restarts, escape probes,
branch/box actions, and budget reservation one at a time.
