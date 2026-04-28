# Experiment Package

This directory contains the instrumented experiment code used for
the manuscript.

## Files

- `run_level3_benchmarks_logged.py`: benchmark driver with per-step contract
  logging.
- `benchmark_results_logged/`: logged numerical results, aggregate summaries,
  and accepted-contract traces.
- `contract_logging_experiment.md`: description of logged contract fields and
  experiment results.
- `benchmark_interpretation.md`: interpretation of the benchmark outcomes.
- `submission_plan.md`: manuscript/submission planning notes.

## Re-run

From this directory, run:

```bash
python run_level3_benchmarks_logged.py
```

The script writes outputs under `benchmark_results_logged/`.

