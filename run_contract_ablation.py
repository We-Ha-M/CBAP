"""Ablation study: contract mechanism versus action collection.

The benchmark driver ``run_level3_benchmarks_logged.py`` compares solvers that
differ both in the actions they deploy and in the rule that admits a step.
This script separates the two factors.

A. Mechanism ablation.  The action generators, the stage schedule, the launch
   points and the budget rules are fixed.  The contract mechanism is replaced:

   * ``contract``          the mechanism of the paper (reference);
   * ``descent_accept``    accept on plain monotone decrease of the merit;
   * ``no_accept_test``    accept the first finite trial point;
   * ``no_ranking``        contract acceptance, but candidates are tried in a
                           fixed order (smallest damping first, families in
                           their listed order) instead of by certified net
                           exposure;
   * ``no_screening``      contract acceptance, but candidates with nonpositive
                           certified net exposure are not discarded;
   * ``descent_unranked_unscreened``  all three replacements together.

B. Action-collection ablation.  The contract mechanism is fixed.  Candidate
   families are removed from the local portfolio, and the local solves launched
   by the integrated controller are restricted to fewer families or whole
   controller stages are switched off.

Run from the directory that contains this file:

    python run_contract_ablation.py

Outputs are written to ``benchmark_results_logged/contract_ablation_*``.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Callable

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_level3_benchmarks_logged as drv  # noqa: E402
import verify_contract_conditions as audit  # noqa: E402

Solver = Callable[[drv.Problem, np.ndarray, int, drv.EvalBudget], dict]

REFERENCE_MECHANISM = "contract"
REFERENCE_COLLECTION = "full"

MECHANISMS = (
    drv.ContractMechanism(name="contract"),
    drv.ContractMechanism(name="descent_accept", accept_rule="descent"),
    drv.ContractMechanism(name="no_accept_test", accept_rule="none"),
    drv.ContractMechanism(name="no_ranking", rank_by_exposure=False),
    drv.ContractMechanism(name="no_screening", screen_by_exposure=False),
    drv.ContractMechanism(
        name="descent_unranked_unscreened",
        accept_rule="descent",
        rank_by_exposure=False,
        screen_by_exposure=False,
    ),
)

FULL_PORTFOLIO = ("newton_ls", "lm", "krylov", "fallback")

LOCAL_COLLECTIONS = (
    ("full", FULL_PORTFOLIO),
    ("no_newton_ls", ("lm", "krylov", "fallback")),
    ("no_lm", ("newton_ls", "krylov", "fallback")),
    ("no_krylov", ("newton_ls", "lm", "fallback")),
    ("no_fallback", ("newton_ls", "lm", "krylov")),
    ("newton_ls_only", ("newton_ls",)),
    ("lm_only", ("lm",)),
    ("krylov_only", ("krylov",)),
    ("fallback_only", ("fallback",)),
)

HYBRID_COLLECTIONS = (
    ("full", drv.HybridConfig()),
    ("no_radial", drv.HybridConfig(enable_radial=False)),
    ("no_restarts", drv.HybridConfig(enable_early_seeds=False, enable_restarts=False)),
    ("no_branch", drv.HybridConfig(enable_branch=False)),
    ("no_escape", drv.HybridConfig(enable_escape=False)),
    ("no_box", drv.HybridConfig(enable_box=False)),
    (
        "local_only",
        drv.HybridConfig(
            enable_fast_lm=False,
            enable_radial=False,
            enable_early_seeds=False,
            enable_escape=False,
            enable_restarts=False,
            enable_branch=False,
            enable_box=False,
        ),
    ),
    ("local_no_newton_ls", drv.HybridConfig(local_portfolio=("lm", "krylov", "fallback"))),
    ("local_lm_fallback", drv.HybridConfig(local_portfolio=("lm", "fallback"))),
    ("local_newton_ls_fallback", drv.HybridConfig(local_portfolio=("newton_ls", "fallback"))),
    ("local_fallback_only", drv.HybridConfig(local_portfolio=("fallback",))),
)

# Names used by the driver for the controller-level ablations of the baseline run.
BASELINE_HYBRID_NAMES = {
    "full": "l3_framework_hybrid",
    "no_radial": "l3_hybrid_no_radial",
    "no_restarts": "l3_hybrid_no_restarts",
    "no_branch": "l3_hybrid_no_branch",
    "no_escape": "l3_hybrid_no_escape",
    "no_box": "l3_hybrid_no_box",
    "local_only": "l3_hybrid_local_only",
}

HARD_BUDGETS = (350, 500)


def mechanism_methods() -> list[tuple[str, Solver]]:
    return [
        ("l3_lm", lambda p, x, sid, b: drv.l3_local(p, x, sid, "l3_lm", budget=b)),
        ("l3_krylov_lm", lambda p, x, sid, b: drv.l3_local(p, x, sid, "l3_krylov_lm", budget=b)),
        ("l3_portfolio", lambda p, x, sid, b: drv.l3_local(p, x, sid, "l3_portfolio", budget=b)),
        (
            "l3_pseudo_arclength",
            lambda p, x, sid, b: drv.pseudo_arclength_homotopy(
                p, x, sid, level3=True, max_path_steps=drv.HOMOTOPY_PATH_STEPS, budget=b
            ),
        ),
        (
            "l3_branch_pseudo_arclength",
            lambda p, x, sid, b: drv.branch_pseudo_arclength_homotopy(
                p, x, sid, max_states=drv.BRANCH_MAX_STATES, max_total_steps=drv.BRANCH_MAX_STEPS, budget=b
            ),
        ),
        ("l3_certified_box", lambda p, x, sid, b: drv.l3_certified_box_search(p, x, sid, budget=b)),
        (
            "l3_framework_hybrid",
            lambda p, x, sid, b: drv.l3_framework_hybrid(p, x, sid, budget=b, config=drv.HybridConfig()),
        ),
    ]


def hard_mechanism_methods() -> list[tuple[str, Solver]]:
    keep = {"l3_portfolio", "l3_framework_hybrid"}
    return [(name, fn) for name, fn in mechanism_methods() if name in keep]


def local_collection_solver(portfolio: tuple[str, ...], label: str) -> Solver:
    return lambda p, x, sid, b: drv.l3_local_portfolio(p, x, sid, portfolio, label, budget=b)


def hybrid_collection_solver(config: drv.HybridConfig) -> Solver:
    return lambda p, x, sid, b: drv.l3_framework_hybrid(p, x, sid, budget=b, config=config)


def run_case(
    rows: list[dict],
    *,
    study: str,
    suite: str,
    method_label: str,
    fn: Solver,
    problem: drv.Problem,
    x0: np.ndarray,
    sid: int,
    budget_units: int,
    mechanism: drv.ContractMechanism,
    collection: str,
    oracle_model: str,
) -> None:
    budget = drv.EvalBudget(budget_units)
    with drv.use_mechanism(mechanism):
        row = fn(problem, x0, sid, budget)
    row = drv.attach_budget_metadata(row, budget, x0)
    trace = row.pop("contract_trace", []) or []
    row.update(audit.trace_statistics(trace))
    row["has_root"] = problem.has_root
    row["tags"] = problem.tags
    row["terminal_bucket"] = drv.terminal_bucket(row)
    row.pop("final_x", None)
    row["study"] = study
    row["suite"] = suite
    row["method_label"] = method_label
    row["mechanism"] = mechanism.name
    row["collection"] = collection
    row["oracle_model"] = oracle_model
    row["budget_units"] = budget_units
    rows.append(row)


def run_all() -> list[dict]:
    rows: list[dict] = []
    base_problems = drv.build_problems()

    # A1. Mechanism ablation on the baseline suite.
    for mechanism in MECHANISMS:
        for problem in base_problems:
            for sid, x0 in enumerate(problem.starts):
                for method_label, fn in mechanism_methods():
                    run_case(
                        rows,
                        study="mechanism",
                        suite="baseline",
                        method_label=method_label,
                        fn=fn,
                        problem=problem,
                        x0=x0,
                        sid=sid,
                        budget_units=drv.EVAL_BUDGET_UNITS,
                        mechanism=mechanism,
                        collection=REFERENCE_COLLECTION,
                        oracle_model="exactJ",
                    )
        print(f"[mechanism:baseline] {mechanism.name} done", flush=True)

    # A2. Mechanism ablation on the hard exact-Jacobian cases.
    hard_problems = drv.selected_problems(base_problems, drv.HARD_BUDGET_PROBLEMS)
    for mechanism in MECHANISMS:
        for budget_units in HARD_BUDGETS:
            for problem in hard_problems:
                for sid, x0 in enumerate(problem.starts):
                    for method_label, fn in hard_mechanism_methods():
                        run_case(
                            rows,
                            study="mechanism",
                            suite="hard_budget",
                            method_label=method_label,
                            fn=fn,
                            problem=problem,
                            x0=x0,
                            sid=sid,
                            budget_units=budget_units,
                            mechanism=mechanism,
                            collection=REFERENCE_COLLECTION,
                            oracle_model="exactJ",
                        )
        print(f"[mechanism:hard_budget] {mechanism.name} done", flush=True)

    # A3. Mechanism ablation under degraded Jacobian oracles.
    for mechanism in MECHANISMS:
        for problem in drv.hard_oracle_problems(base_problems):
            oracle_model = "fdJ" if problem.name.endswith("_fdJ") else "noisyJ"
            for sid, x0 in enumerate(problem.starts):
                for method_label, fn in hard_mechanism_methods():
                    run_case(
                        rows,
                        study="mechanism",
                        suite="hard_oracle",
                        method_label=method_label,
                        fn=fn,
                        problem=problem,
                        x0=x0,
                        sid=sid,
                        budget_units=drv.EVAL_BUDGET_UNITS,
                        mechanism=mechanism,
                        collection=REFERENCE_COLLECTION,
                        oracle_model=oracle_model,
                    )
        print(f"[mechanism:hard_oracle] {mechanism.name} done", flush=True)

    # B1. Local action-collection ablation with the contract mechanism.
    for collection, portfolio in LOCAL_COLLECTIONS:
        fn = local_collection_solver(portfolio, f"l3_local[{collection}]")
        for problem in base_problems:
            for sid, x0 in enumerate(problem.starts):
                run_case(
                    rows,
                    study="collection",
                    suite="baseline",
                    method_label="local_portfolio",
                    fn=fn,
                    problem=problem,
                    x0=x0,
                    sid=sid,
                    budget_units=drv.EVAL_BUDGET_UNITS,
                    mechanism=drv.DEFAULT_MECHANISM,
                    collection=collection,
                    oracle_model="exactJ",
                )
        print(f"[collection:local] {collection} done", flush=True)

    # B2. Controller-level action-collection ablation with the contract mechanism.
    for collection, config in HYBRID_COLLECTIONS:
        fn = hybrid_collection_solver(config)
        for problem in base_problems:
            for sid, x0 in enumerate(problem.starts):
                run_case(
                    rows,
                    study="collection",
                    suite="baseline",
                    method_label="hybrid",
                    fn=fn,
                    problem=problem,
                    x0=x0,
                    sid=sid,
                    budget_units=drv.EVAL_BUDGET_UNITS,
                    mechanism=drv.DEFAULT_MECHANISM,
                    collection=collection,
                    oracle_model="exactJ",
                )
        print(f"[collection:hybrid] {collection} done", flush=True)
    return rows


GROUP_KEYS = ("study", "suite", "oracle_model", "budget_units", "method_label", "mechanism", "collection")


def case_key(row: dict) -> tuple:
    return (row["problem"], int(row["start_id"]))


def summarize(rows: list[dict]) -> list[dict]:
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        groups.setdefault(tuple(row[k] for k in GROUP_KEYS), []).append(row)

    def reference_key(key: tuple) -> tuple:
        item = dict(zip(GROUP_KEYS, key))
        if item["study"] == "mechanism":
            item["mechanism"] = REFERENCE_MECHANISM
        else:
            item["collection"] = REFERENCE_COLLECTION
        return tuple(item[k] for k in GROUP_KEYS)

    out: list[dict] = []
    for key, rs in groups.items():
        ref_rows = groups.get(reference_key(key), [])
        ref_success = {case_key(r) for r in ref_rows if r["has_root"] and r["success"]}
        root_cases = [r for r in rs if r["has_root"]]
        successes = [r for r in root_cases if r["success"]]
        own_success = {case_key(r) for r in successes}
        buckets = Counter(r["terminal_bucket"] for r in rs)
        item = dict(zip(GROUP_KEYS, key))
        item.update(
            {
                "root_successes": len(successes),
                "root_cases": len(root_cases),
                "gained_vs_reference": len(own_success - ref_success),
                "lost_vs_reference": len(ref_success - own_success),
                "median_residual_root_cases": float(np.median([r["final_residual"] for r in root_cases])),
                "median_budget_used": float(np.median([r["budget_used"] for r in rs])),
                "median_budget_used_solved": float(np.median([r["budget_used"] for r in successes]))
                if successes
                else float("nan"),
                "total_budget_used": int(sum(r["budget_used"] for r in rs)),
                "budget_exhausted_cases": int(sum(bool(r["budget_exhausted"]) for r in rs)),
                "stationary_traps": int(sum(r["status"] == "stationary_nonroot" for r in rs)),
                "diverged_or_escaped": int(buckets.get("diverged_or_escape", 0)),
                "certified_roots": int(buckets.get("certified_root", 0)),
                "plain_roots": int(buckets.get("root", 0)),
                "approx_roots": int(buckets.get("approx_root", 0)),
                "accepted_steps": int(sum(r["audit_accepted_steps"] for r in rs)),
                "rejected_trials": int(sum(r["rejected"] for r in rs)),
                "steps_violating_contract": int(sum(r["audit_contract_violations"] for r in rs)),
                "steps_increasing_merit": int(sum(r["audit_merit_increases"] for r in rs)),
                "rows_with_contract_violation": int(sum(r["audit_contract_violations"] > 0 for r in rs)),
                "single_merit_segments": int(sum(r["audit_segments"] for r in rs)),
                "segments_violating_bound": int(sum(r["audit_bound_violations"] for r in rs)),
            }
        )
        out.append(item)
    return out


def check_against_baseline(rows: list[dict], outdir: Path) -> list[str]:
    """Compare reference rows with the driver's stored baseline results."""
    path = outdir / "level3_benchmark_results.csv"
    if not path.exists():
        return ["baseline result file not found; reference rows were not cross-checked"]
    csv.field_size_limit(10**9)
    with path.open() as handle:
        baseline = {(r["method"], r["problem"], int(r["start_id"])): r for r in csv.DictReader(handle)}
    notes: list[str] = []
    compared = mismatched = 0
    for row in rows:
        if row["suite"] != "baseline":
            continue
        if row["study"] == "mechanism" and row["mechanism"] == REFERENCE_MECHANISM:
            name = row["method_label"]
        elif row["study"] == "collection" and row["method_label"] == "hybrid" and row["collection"] in BASELINE_HYBRID_NAMES:
            name = BASELINE_HYBRID_NAMES[row["collection"]]
        elif row["study"] == "collection" and row["method_label"] == "local_portfolio" and row["collection"] == "full":
            name = "l3_portfolio"
        else:
            continue
        ref = baseline.get((name, row["problem"], int(row["start_id"])))
        if ref is None:
            continue
        compared += 1
        same = (
            ref["status"] == row["status"]
            and int(ref["budget_used"]) == int(row["budget_used"])
            and float(ref["final_residual"]) == float(row["final_residual"])
        )
        if not same:
            mismatched += 1
            notes.append(
                f"mismatch: {name} {row['problem']} start {row['start_id']}: "
                f"baseline {ref['status']}/{ref['budget_used']} versus {row['status']}/{row['budget_used']}"
            )
    notes.insert(0, f"{compared} reference rows compared with the baseline run, {mismatched} mismatches")
    return notes


def pct(successes: int, cases: int) -> str:
    return f"{successes}/{cases} ({100.0 * successes / max(cases, 1):.1f}%)"


def sci(value: float) -> str:
    return "n/a" if not math.isfinite(value) else f"{value:.2e}"


def write_outputs(rows: list[dict], outdir: Path) -> None:
    outdir.mkdir(exist_ok=True)
    summary = summarize(rows)
    notes = check_against_baseline(rows, outdir)

    fieldnames = sorted({k for row in rows for k in row.keys()})
    with (outdir / "contract_ablation_results.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    with (outdir / "contract_ablation_summary.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0].keys()))
        writer.writeheader()
        writer.writerows(summary)
    with (outdir / "contract_ablation_summary.json").open("w") as handle:
        json.dump({"summary": summary, "baseline_check": notes}, handle, indent=2, allow_nan=True)

    mech_order = {m.name: i for i, m in enumerate(MECHANISMS)}
    local_order = {name: i for i, (name, _) in enumerate(LOCAL_COLLECTIONS)}
    hybrid_order = {name: i for i, (name, _) in enumerate(HYBRID_COLLECTIONS)}

    def select(**conditions) -> list[dict]:
        return [s for s in summary if all(s[k] == v for k, v in conditions.items())]

    lines: list[str] = ["# Contract Ablation Summary", ""]
    lines.append(
        "Mechanism ablation: actions, stage schedule and budgets are fixed and the contract mechanism is replaced.  "
        "Action-collection ablation: the contract mechanism is fixed and actions are removed.  "
        "`Gained`/`Lost` count root cases solved by the variant but not by the reference, and conversely.  "
        "`Violating steps` are accepted steps that fail the contract inequality `actual >= eta (E - loss)`; "
        "`Bound violations` are single-merit segments on which the a posteriori bound of Corollary 1 is false."
    )
    lines.append("")
    lines.append("Cross-check: " + notes[0] + ".")
    for note in notes[1:]:
        lines.append("- " + note)
    lines.append("")

    mech_header = (
        "| Method | Mechanism | Root success | Gained | Lost | Median residual | Median budget | Traps "
        "| Diverged/escaped | Accepted steps | Rejected trials | Violating steps | Merit increases | Segments | Bound violations |"
    )
    mech_rule = "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"

    def mech_line(s: dict) -> str:
        return (
            f"| {s['method_label']} | {s['mechanism']} | {pct(s['root_successes'], s['root_cases'])} "
            f"| {s['gained_vs_reference']} | {s['lost_vs_reference']} | {sci(s['median_residual_root_cases'])} "
            f"| {s['median_budget_used']:.1f} | {s['stationary_traps']} | {s['diverged_or_escaped']} "
            f"| {s['accepted_steps']} | {s['rejected_trials']} | {s['steps_violating_contract']} "
            f"| {s['steps_increasing_merit']} | {s['single_merit_segments']} | {s['segments_violating_bound']} |"
        )

    lines.append("## A1. Mechanism ablation, baseline suite (500 calls)")
    lines.append("")
    lines.append(mech_header)
    lines.append(mech_rule)
    for method_label, _ in mechanism_methods():
        for s in sorted(select(study="mechanism", suite="baseline", method_label=method_label), key=lambda s: mech_order[s["mechanism"]]):
            lines.append(mech_line(s))
    lines.append("")

    lines.append("## A2. Mechanism ablation, hard exact-Jacobian cases")
    lines.append("")
    lines.append("| Budget " + mech_header)
    lines.append("|---:" + mech_rule)
    for budget_units in HARD_BUDGETS:
        for method_label, _ in hard_mechanism_methods():
            for s in sorted(
                select(study="mechanism", suite="hard_budget", method_label=method_label, budget_units=budget_units),
                key=lambda s: mech_order[s["mechanism"]],
            ):
                lines.append(f"| {budget_units} " + mech_line(s))
    lines.append("")

    lines.append("## A3. Mechanism ablation, degraded Jacobian oracles (500 calls)")
    lines.append("")
    lines.append("| Oracle " + mech_header)
    lines.append("|---" + mech_rule)
    for oracle_model in ("fdJ", "noisyJ"):
        for method_label, _ in hard_mechanism_methods():
            for s in sorted(
                select(study="mechanism", suite="hard_oracle", method_label=method_label, oracle_model=oracle_model),
                key=lambda s: mech_order[s["mechanism"]],
            ):
                lines.append(f"| {oracle_model} " + mech_line(s))
    lines.append("")

    coll_header = (
        "| Collection | Root success | Gained | Lost | Median residual | Median budget | Traps | Diverged/escaped "
        "| Certified | Plain/approx | Accepted steps | Rejected trials | Violating steps |"
    )
    coll_rule = "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"

    def coll_line(s: dict) -> str:
        return (
            f"| {s['collection']} | {pct(s['root_successes'], s['root_cases'])} | {s['gained_vs_reference']} "
            f"| {s['lost_vs_reference']} | {sci(s['median_residual_root_cases'])} | {s['median_budget_used']:.1f} "
            f"| {s['stationary_traps']} | {s['diverged_or_escaped']} | {s['certified_roots']} "
            f"| {s['plain_roots'] + s['approx_roots']} | {s['accepted_steps']} | {s['rejected_trials']} "
            f"| {s['steps_violating_contract']} |"
        )

    lines.append("## B1. Action-collection ablation of the local portfolio (contract mechanism, 500 calls)")
    lines.append("")
    lines.append(coll_header)
    lines.append(coll_rule)
    for s in sorted(select(study="collection", method_label="local_portfolio"), key=lambda s: local_order[s["collection"]]):
        lines.append(coll_line(s))
    lines.append("")

    lines.append("## B2. Action-collection ablation of the integrated controller (contract mechanism, 500 calls)")
    lines.append("")
    lines.append(coll_header)
    lines.append(coll_rule)
    for s in sorted(select(study="collection", method_label="hybrid"), key=lambda s: hybrid_order[s["collection"]]):
        lines.append(coll_line(s))
    lines.append("")

    # Case-level differences with respect to the reference.
    lines.append("## Case-level differences with respect to the reference")
    lines.append("")
    lines.append("| Study | Suite | Oracle | Budget | Method | Variant | Problem | Start | Reference | Variant status | Variant residual |")
    lines.append("|---|---|---|---:|---|---|---|---:|---|---|---:|")
    index: dict[tuple, dict] = {}
    for row in rows:
        index[tuple(row[k] for k in GROUP_KEYS) + case_key(row)] = row
    for row in rows:
        if not row["has_root"]:
            continue
        item = {k: row[k] for k in GROUP_KEYS}
        if row["study"] == "mechanism":
            if row["mechanism"] == REFERENCE_MECHANISM:
                continue
            variant = row["mechanism"]
            item["mechanism"] = REFERENCE_MECHANISM
        else:
            if row["collection"] == REFERENCE_COLLECTION:
                continue
            variant = row["collection"]
            item["collection"] = REFERENCE_COLLECTION
        ref = index.get(tuple(item[k] for k in GROUP_KEYS) + case_key(row))
        if ref is None or bool(ref["success"]) == bool(row["success"]):
            continue
        lines.append(
            f"| {row['study']} | {row['suite']} | {row['oracle_model']} | {row['budget_units']} | {row['method_label']} "
            f"| {variant} | {row['problem']} | {row['start_id']} | {ref['status']} | {row['status']} "
            f"| {float(row['final_residual']):.2e} |"
        )
    lines.append("")
    (outdir / "contract_ablation_summary.md").write_text("\n".join(lines) + "\n")


def main() -> None:
    rows = run_all()
    write_outputs(rows, HERE / "benchmark_results_logged")


if __name__ == "__main__":
    main()
