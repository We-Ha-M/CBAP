# CBAP: Contract-Based Action Portfolios for Nonlinear Equation Solvers

CBAP solves nonlinear systems `F(x) = 0` by combining local least-squares steps with restarts, continuation and box search. The benchmarks compare solvers by their final residual and the number of function and Jacobian evaluations they use.

## Check the saved results

Open the [baseline summary](benchmark_results_logged/level3_benchmark_summary.md) to compare methods. To check the hybrid solver directly from the [per-run CSV](benchmark_results_logged/level3_benchmark_results.csv), you only need Python:

```sh
git clone https://github.com/We-Ha-M/CBAP.git
cd CBAP
python checks/hybrid_stage_summary.py
```

Look for `root rows 62 success 62` and `max calls 500`: the hybrid solver reached a residual norm of `1e-6` or less on all 62 root cases. No start used more than 500 function and Jacobian evaluations combined. The other four starts use a problem with no root.

## Rerun the benchmarks

Run these commands from the repository root. The benchmark, audit and ablation scripts **overwrite** their outputs in `benchmark_results_logged/`; use a separate clone to keep the bundled results for comparison.

```sh
python -m pip install -r requirements.txt
python run_level3_benchmarks_logged.py   # Run the baseline and hard cases
python verify_contract_conditions.py     # Check the decrease inequalities on logged steps
python run_contract_ablation.py          # Compare action sets and step-acceptance rules
python make_paper_tables.py              # Print LaTeX table rows
```

If you only need the table rows, install the requirements and run `python make_paper_tables.py` on its own. For a breakdown of the results, see the [hard cases](benchmark_results_logged/hard_benchmark_summary.md), [step checks](benchmark_results_logged/contract_condition_audit.md) and [ablation results](benchmark_results_logged/contract_ablation_summary.md). The [recorded environment](logs/environment.txt) used Python 3.14.4 and NumPy 2.4.4.
