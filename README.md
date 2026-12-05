# CBAP: Contract-Based Action Portfolios for Nonlinear Equation Solvers

Code, run logs and result files for the revised manuscript *Contract-Based Action Portfolios for Nonlinear Equation Solvers* (Haoming Wen and Haochong Huang, Journal of Scientific Computing, manuscript JOMP-D-26-00695). Every number of the revised manuscript can be regenerated from this folder.

## Contents

| Path | Content |
|---|---|
| `run_level3_benchmarks_logged.py` | Solvers (local action portfolio, pseudo-arclength continuation, box and Krawczyk tests, integrated controller `l3_framework_hybrid`), the 21 benchmark problems, the baseline and hard-suite experiments, per-step contract logging |
| `verify_contract_conditions.py` | Replays every logged accepted step and checks the acceptance inequality, the defect bound and the a posteriori bound |
| `run_contract_ablation.py` | Paired ablations of the contract mechanism (acceptance test, candidate ranking, exposure screen) and of the action collection |
| `make_paper_tables.py` | Prints the data-driven table rows of the manuscript in LaTeX form |
| `benchmark_results_logged/` | Result files written by the scripts above: CSV records, Markdown summaries, JSONL step traces |
| `logs/` | Console logs of the final run and of the evaluation-counting checks, `environment.txt` |
| `checks/` | Small scripts that reproduce the checks quoted in the reply to the referees |
| `checksums.sha256` | SHA-256 of every file in this folder except itself |

## Requirements

Python and NumPy; SciPy is not needed. The shipped results were produced with Python 3.14.4 and NumPy 2.4.4 (see `logs/environment.txt`).

```bash
pip install -r requirements.txt
```

## Reproducing the results

Run the steps in this order, because the audit and the ablation read files written by the driver. The scripts can be started from any directory; they write to `benchmark_results_logged/` next to the scripts and overwrite the shipped files.

```bash
python run_level3_benchmarks_logged.py   # baseline suite and hard suites
python verify_contract_conditions.py     # audit of every logged accepted step
python run_contract_ablation.py          # mechanism and action-collection ablations
python make_paper_tables.py              # table rows of the manuscript
```

The first three steps take about 30 minutes together on our machine. Starting points and restart points are generated deterministically; only the wall-clock columns depend on the machine.

## Evaluation counting rule

Every evaluation of F and J is charged to the single budget of a method run (500 calls in the baseline suite; the hard suites vary the budget). `EvalContext.measures` returns the residual norm, the stationarity measure and the merit at a point. Values already computed at that point are reused; every other evaluation is charged. Once the budget is spent, a quantity that was never computed is reported as inf; it is never evaluated outside the counter.

For the integrated controller on all 66 baseline starts, the charged count equals an independent raw count of calls to F and J and equals nfev + njev, with a maximum of 500 (`checks/check_eval_counting_hybrid.py`, `logs/check_eval_counting_hybrid.log`). The same check for 10 methods is in `checks/check_eval_counting_all_methods.py` (about 30 minutes). In the baseline table, the recorded nfev + njev is at most 500 for all 20 methods.

## Main results

Baseline suite: 21 problems, 66 starts, of which 62 belong to systems with a root; budget 500 F/J calls. A root case counts as solved when the returned finite point has norm(F) <= 1e-6.

| Method | Root cases solved |
|---|---|
| Hybrid (`l3_framework_hybrid`) | 62 / 62 |
| Multistart LM | 44 / 62 |
| Multistart Newton | 42 / 62 |
| Multistart Krylov-LM | 41 / 62 |
| Box/Krawczyk | 41 / 62 |
| Local action portfolio | 35 / 62 |

On the 62 root cases the Hybrid returns norm(F) <= 1e-8 every time: 56 runs end with status `certified_root` and 6 with status `root`. The status `certified_root` means norm(F) <= 1e-8 together with a passed sampled Krawczyk test. The Krawczyk and exclusion tests use sampled derivatives, so they are recorded as evidence and not as interval proofs.

Hard suites: on 16 hard exact-J cases the Hybrid solves 11 / 16 with 350 calls and 16 / 16 with 500 calls; with 500 calls it solves 14 / 14 cases with a finite-difference Jacobian and 13 / 14 with a perturbed Jacobian.

Audit (`benchmark_results_logged/contract_condition_audit.md`): 46,288 logged accepted steps (24,609 baseline, 21,679 hard) show no violation of the acceptance or defect inequality, with a small roundoff allowance for comparisons of merit values. 6,433 single-merit segments show no violation of the a posteriori bound. The largest recorded loss is 1.37e-18.

Ablation (`benchmark_results_logged/contract_ablation_summary.md`): 4,812 runs, of which 3,492 vary the contract mechanism and 1,320 the action collection. Over the 126 paired Hybrid runs, plain descent gives the same outcome and the same call count as the contract test in every run. Accepting the first finite trial recovers 59 / 62 baseline root cases and violates the sufficient-decrease inequality on 2,091 of 6,603 accepted steps. A fixed candidate order recovers 60 / 62 baseline root cases, and over the 122 paired root cases ranking by exposure gives 116 root successes against 111.

## Result files

- `level3_benchmark_results.csv` and `level3_benchmark_summary.md`: per-run records and summary of the baseline suite.
- `hard_benchmark_results.csv` and `hard_benchmark_summary.md`: budget sweep, Jacobian oracle stress and policy sensitivity.
- `level3_contract_traces.jsonl` and `hard_contract_traces.jsonl`: one trace item per accepted contract step.
- `contract_condition_audit.md` and `.json`: output of `verify_contract_conditions.py`.
- `contract_ablation_results.csv` and `contract_ablation_summary.*`: output of `run_contract_ablation.py`.

The per-run JSON dumps `level3_benchmark_results.json` and `hard_benchmark_results.json` (56 MB together) are written by the driver and are not shipped, to keep the repository small.

## Checks

- `checks/check_eval_counting_hybrid.py` and `checks/check_eval_counting_all_methods.py`: the counting rule above.
- `checks/check_r2_lm_example.py`: the Levenberg-Marquardt sequence for F(x) = x with damping 2^(k+1); every step satisfies the contract inequalities, and the stationarity measure converges to 0.4194 instead of 0 (this is why the manuscript adds a uniform-strength hypothesis).
- `checks/check_r2_box_examples.py`: the two one-dimensional examples on [-1, 1] for which the sampled exclusion bound and the sampled Krawczyk test pass although they should not (this is why the sampled tests are typed as evidence).
- `checks/hybrid_stage_summary.py`: terminal status and stage counts of the Hybrid on the 62 root cases.

Run the checks from the repository root, for example `python checks/check_r2_box_examples.py`.

## Notes

- The results were regenerated under the evaluation counting rule above. Root-success counts of all baseline methods are unchanged by the rule.
- The paired root-hit experiment of the first revision (`run_paired_ablation.py` and its CSV files) is not part of this release. It was run before the counting rule and is not used in the revised manuscript.

## Contact

Haochong Huang (corresponding author), hhcistaurus@sina.com
