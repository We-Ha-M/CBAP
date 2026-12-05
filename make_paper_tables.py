"""Print the data-driven table rows of the manuscript in LaTeX form.

Reads the result files written by ``run_level3_benchmarks_logged.py``,
``run_contract_ablation.py``, ``verify_contract_conditions.py`` and prints
the rows of the tables whose entries come from those files, so that the
numbers in ``main/main.tex`` can be regenerated and checked after a re-run.

    python make_paper_tables.py
"""

from __future__ import annotations

import ast
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "benchmark_results_logged"
csv.field_size_limit(10**9)


def tex_sci(value: float) -> str:
    if not math.isfinite(value):
        return "n/a"
    if value == 0.0:
        return "0"
    exponent = int(math.floor(math.log10(abs(value))))
    mantissa = value / 10.0**exponent
    if round(mantissa, 2) >= 10.0:
        mantissa /= 10.0
        exponent += 1
    if exponent == 0:
        return f"\\({mantissa:.2f}\\)"
    return f"\\({mantissa:.2f}{{\\times}}10^{{{exponent}}}\\)"


# Method names used in the tables of the manuscript.
PAPER_NAMES = {
    "l3_branch_pseudo_arclength": "Branch homotopy",
    "l3_certified_box": "Box/Krawczyk",
    "l3_framework_hybrid": "Hybrid",
    "l3_hybrid_local_only": "Hybrid local-only",
    "l3_hybrid_no_box": "Hybrid no box",
    "l3_hybrid_no_branch": "Hybrid no branch",
    "l3_hybrid_no_escape": "Hybrid no escape",
    "l3_hybrid_no_radial": "Hybrid no radial",
    "l3_hybrid_no_restarts": "Hybrid no restarts",
    "l3_krylov_lm": "Contract Krylov-LM",
    "l3_lm": "Contract LM",
    "l3_portfolio": "Local portfolio",
    "l3_pseudo_arclength": "Contract homotopy",
}
# Methods listed in the contract ledger table of the manuscript.
LEDGER_METHODS = (
    "l3_branch_pseudo_arclength",
    "l3_certified_box",
    "l3_framework_hybrid",
    "l3_krylov_lm",
    "l3_lm",
    "l3_portfolio",
    "l3_pseudo_arclength",
)


def load_csv(name: str) -> list[dict]:
    with (OUT / name).open() as handle:
        return list(csv.DictReader(handle))


def truthy(value: str) -> bool:
    return str(value) == "True"


def section(title: str) -> None:
    print()
    print("% " + "=" * 70)
    print("% " + title)
    print("% " + "=" * 70)


def print_ledger_rows(rows, per_method) -> None:
    print('% Table 9: trace rows, accepted steps, sum E, sum loss, sum actual, sum a')
    totals = defaultdict(lambda: [0, 0, 0.0, 0.0, 0.0, 0.0])
    fields = ('contract_E_sum', 'contract_loss_sum', 'contract_actual_sum', 'contract_weight_sum')
    for row in rows:
        accepts = int(row['certificate_accepts'] or 0)
        if accepts:
            values = totals[row['method']]
            values[0] += 1
            values[1] += accepts
            for i, field in enumerate(fields, start=2):
                values[i] += float(row[field])
    for method in LEDGER_METHODS:
        nrows, nsteps, *sums = totals[method]
        pm = per_method[method]
        assert (nrows, nsteps) == (pm['rows'], pm['steps'])
        cells = [PAPER_NAMES[method], str(nrows), str(nsteps), *(tex_sci(v) for v in sums)]
        print(' & '.join(cells) + r'\\')


def contract_logging_tables() -> None:
    rows = load_csv("level3_benchmark_results.csv")
    traces = [json.loads(line) for line in (OUT / "level3_contract_traces.jsonl").open()]
    section(f"Contract logging: {len(traces)} trace rows, {sum(len(t['trace']) for t in traces)} accepted steps")

    accepted: Counter[str] = Counter()
    tried: Counter[str] = Counter()
    for row in rows:
        if row["contract_accept_counts"]:
            accepted.update(ast.literal_eval(row["contract_accept_counts"]))
        if row["contract_tried_counts"]:
            tried.update(ast.literal_eval(row["contract_tried_counts"]))
    print("% accepted contracts and trial evaluations by candidate")
    for cand in sorted(set(accepted) | set(tried)):
        name = cand.replace("_", "\\_")
        print(f"\\code{{{name}}} & {accepted.get(cand, 0)} & {tried.get(cand, 0)}\\\\")

    print("% Supplementary trace coverage by method: trace rows, accepted steps")
    coverage: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for item in traces:
        coverage[item["method"]][0] += 1
        coverage[item["method"]][1] += len(item["trace"])
    for method, (n_rows, n_steps) in sorted(coverage.items()):
        print(f"{PAPER_NAMES.get(method, method)} & {n_rows} & {n_steps}\\\\")

    audit = json.loads((OUT / "contract_condition_audit.json").read_text())
    per_method = audit["audits"][0]["per_method"]
    print_ledger_rows(rows, per_method)

    print("% Contract ledger table note: median of finite post-run bounds in the baseline CSV")
    for method in ("l3_krylov_lm", "l3_lm", "l3_portfolio"):
        bounds = [float(r["postrun_chi_bound"]) for r in rows
                  if r["method"] == method and r["postrun_chi_bound"]]
        finite_bounds = [value for value in bounds if math.isfinite(value)]
        print(f"% {PAPER_NAMES[method]}: {len(finite_bounds)} finite runs, median {np.median(finite_bounds):.1f}")

    hybrid = [r for r in rows if r["method"] == "l3_framework_hybrid"]
    stages: Counter[str] = Counter()
    for row in hybrid:
        if truthy(row["has_root"]) and truthy(row["success"]):
            stage = row["hybrid_stage"]
            for prefix in ("radial", "early_seed", "seed", "escape"):
                if stage.startswith(prefix):
                    stage = prefix
                    break
            stages[stage] += 1
    print("% terminal stage of the successful hybrid runs:", dict(stages))
    sources: Counter[str] = Counter()
    for item in traces:
        if item["method"] != "l3_framework_hybrid":
            continue
        for step in item["trace"]:
            sources[step["candidate"]] += 1
    print("% accepted steps of the hybrid by candidate:", dict(sources))
    print("% hybrid declarations:", dict(Counter(r["status"] for r in hybrid)))
    for method in ("l3_lm", "l3_krylov_lm", "l3_portfolio"):
        fails = sum(1 for r in rows if r["method"] == method and r["status"] == "certificate_fail")
        print(f"% {method}: certificate_fail in {fails} of {sum(1 for r in rows if r['method'] == method)} runs")


def audit_numbers() -> None:
    audit = json.loads((OUT / "contract_condition_audit.json").read_text())
    section("Audit of the hypotheses")
    keys = (
        "trace_rows",
        "accepted_steps",
        "acceptance_violations",
        "acceptance_violations_without_roundoff_allowance",
        "monotone_violations",
        "loss_nonzero_steps",
        "loss_max",
        "loss_sum",
        "exposure_sum",
        "lm_type_steps",
        "dominance_violations",
        "defect_bound_violations",
        "newton_ls_steps",
        "newton_ls_bound_violations",
        "newton_ls_full_steps",
        "single_merit_segments",
        "segment_bound_violations",
        "realized_ratio_count",
        "realized_ratio_below_1e-2",
    )
    for item in audit["audits"]:
        print(f"% --- {item['label']} ---")
        for key in keys:
            print(f"%   {key}: {item[key]}")
        for key in ("krylov_rho", "newton_ls_alpha", "damping_mu", "envelope_A", "weight_a", "realized_ratio", "segment_bound_over_min_chi"):
            q = item[key]
            if q.get("count", 0):
                print(f"%   {key}: n={q['count']} min={q['min']:.3e} median={q['median']:.3e} max={q['max']:.3e}")
        print(f"%   accepted by candidate: {item['accepted_by_candidate']}")
        print(f"%   per oracle: {item['per_oracle']}")


def paired_ablation_table() -> None:
    if not (OUT / 'paired_ablation_stages_runs.csv').exists():
        print('% Table 3 (paired root-hit table of the first revision): not part of this release')
        return
    stages = load_csv('paired_ablation_stages_runs.csv')
    rules = load_csv('paired_ablation_runs.csv') + load_csv('paired_ablation_scaled_runs.csv')
    suites = ('baseline', 'scaled_power')

    def index(rows, field, arm):
        selected = [r for r in rows if r['suite'] in suites and r['controller'] == 'hybrid'
                    and r['budget'] == '500' and r[field] == arm]
        result = {(r['suite'], r['problem'], int(r['start_id'])): r for r in selected}
        assert len(result) == len(selected) == 186
        return result

    reference = index(stages, 'collection', 'full')
    repeated = index(rules, 'rule', 'contract_ranked')
    assert reference.keys() == repeated.keys()
    assert all(reference[k][f] == repeated[k][f] for k in reference for f in ('status', 'hit', 'calls'))
    roots = {k for k, row in reference.items() if truthy(row['has_root'])}
    assert [sum(k[0] == suite for k in roots) for suite in suites] == [62, 120]
    full_hits = {k for k in roots if truthy(reference[k]['hit'])}

    def emit(label, variant, is_reference=False):
        assert variant.keys() == reference.keys()
        assert all(variant[k]['has_root'] == reference[k]['has_root'] for k in variant)
        hits = {k for k in roots if truthy(variant[k]['hit'])}
        counts = [sum(k[0] == suite for k in hits) for suite in suites] + [len(hits)]
        cells = [label, *map(str, counts)]
        if is_reference:
            cells = [r'\textbf{' + v + '}' for v in cells]
        cells.append('--' if is_reference else str(len(full_hits - hits)))
        print(' & '.join(cells) + r'\\')

    print('% Table 3: Full Hybrid reference at 500 physical F/J calls')
    emit('Full Hybrid', reference, is_reference=True)
    print('% Replace the indicated decision rules in Full Hybrid')
    for name, label in [('descent_ranked','Plain descent'), ('contract_fixed','Fixed order'),
                        ('descent_fixed','Plain descent and fixed order'), ('finite_ranked','First finite trial')]:
        emit(label, index(rules, 'rule', name))
    print('% Change the indicated stages in Full Hybrid')
    for name, label in [('no_radial','No radial probes'), ('no_restarts','No atlas restarts'),
                        ('no_branch','No branch continuation'), ('no_escape','No escape probes'),
                        ('no_box','No box search'), ('local_only','Local-only Hybrid')]:
        emit(label, index(stages, 'collection', name))


def ablation_tables() -> None:
    rows = load_csv("contract_ablation_results.csv")
    summary = load_csv("contract_ablation_summary.csv")
    check = json.loads((OUT / "contract_ablation_summary.json").read_text())["baseline_check"]
    section("Ablation study; " + check[0])

    def pick(**conditions) -> dict:
        found = [s for s in summary if all(s[k] == str(v) for k, v in conditions.items())]
        assert len(found) == 1, (conditions, len(found))
        return found[0]

    def bucket_count(bucket: str, **conditions) -> int:
        return sum(
            1
            for r in rows
            if all(r[k] == str(v) for k, v in conditions.items()) and r["terminal_bucket"] == bucket
        )

    mechanisms = (
        ("contract", "Contract test (reference)"),
        ("descent_accept", "Plain descent"),
        ("no_accept_test", "No acceptance test"),
        ("no_ranking", "Fixed order"),
        ("no_screening", "No screening"),
        ("descent_unranked_unscreened", "All three replaced"),
    )
    base_methods = (
        "l3_lm",
        "l3_krylov_lm",
        "l3_portfolio",
        "l3_pseudo_arclength",
        "l3_branch_pseudo_arclength",
        "l3_certified_box",
        "l3_framework_hybrid",
    )

    def hard_cells(method: str, mech: str) -> list[str]:
        cells = []
        for budget in (350, 500):
            s = pick(study="mechanism", suite="hard_budget", method_label=method, mechanism=mech, budget_units=budget)
            cells.append(f"{s['root_successes']}/{s['root_cases']}")
        for oracle in ("fdJ", "noisyJ"):
            s = pick(study="mechanism", suite="hard_oracle", method_label=method, mechanism=mech, oracle_model=oracle)
            cells.append(f"{s['root_successes']}/{s['root_cases']}")
        return cells

    print("% Supplementary archive: Hybrid terminal root successes and step/segment audits")
    for mech, label in mechanisms:
        method = "l3_framework_hybrid"
        base = pick(study="mechanism", suite="baseline", method_label=method, mechanism=mech)
        cases = [r for r in rows if r["study"] == "mechanism" and r["method_label"] == method
                 and r["mechanism"] == mech]
        cells = [f"{base['root_successes']}/{base['root_cases']}", *hard_cells(method, mech)]
        for violations, audited in (("audit_contract_violations", "audit_accepted_steps"),
                                   ("audit_bound_violations", "audit_segments")):
            cells.append(f"{sum(int(r[violations]) for r in cases)}/{sum(int(r[audited]) for r in cases)}")
        print(f"{label} & " + " & ".join(cells) + r"\\")

    print("% mechanism ablation: baseline root successes of 62 for")
    print("% " + ", ".join(base_methods))
    print("% followed by the hybrid under harder conditions: 350, 500, fdJ, noisyJ")
    for mech, label in mechanisms:
        cells = [
            pick(study="mechanism", suite="baseline", method_label=m, mechanism=mech)["root_successes"]
            for m in base_methods
        ]
        cells += hard_cells("l3_framework_hybrid", mech)
        print(f"{label} & " + " & ".join(cells) + "\\\\")

    print("% mechanism ablation, local portfolio under harder conditions: 350, 500, fdJ, noisyJ")
    for mech, label in mechanisms:
        print(f"%   {label}: " + ", ".join(hard_cells("l3_portfolio", mech)))

    print("% certificate content, baseline suite: portfolio (steps, violating, false bounds/segments, rejected) | hybrid (same)")
    for mech, label in mechanisms:
        cells = []
        for method in ("l3_portfolio", "l3_framework_hybrid"):
            s = pick(study="mechanism", suite="baseline", method_label=method, mechanism=mech)
            cells += [
                s["accepted_steps"],
                s["steps_violating_contract"],
                f"{s['segments_violating_bound']}/{s['single_merit_segments']}",
                s["rejected_trials"],
            ]
        print(f"{label} & " + " & ".join(cells) + "\\\\")

    print("% certificate content pooled over all runs of the mechanism study")
    for mech, label in mechanisms:
        sel = [s for s in summary if s["study"] == "mechanism" and s["mechanism"] == mech]
        steps = sum(int(s["accepted_steps"]) for s in sel)
        viol = sum(int(s["steps_violating_contract"]) for s in sel)
        inc = sum(int(s["steps_increasing_merit"]) for s in sel)
        seg = sum(int(s["single_merit_segments"]) for s in sel)
        bad = sum(int(s["segments_violating_bound"]) for s in sel)
        print(f"%   {label}: steps {steps}, violating {viol}, merit increases {inc}, false bounds {bad}/{seg}")

    # Row-level identity with the reference.
    fields = ("status", "budget_used", "final_residual", "nfev", "njev", "accepted", "rejected", "iters")
    keys = ("study", "suite", "oracle_model", "budget_units", "method_label", "collection", "problem", "start_id")
    index = {tuple(r[k] for k in keys) + (r["mechanism"],): r for r in rows if r["study"] == "mechanism"}
    identical: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for key, row in index.items():
        if key[-1] == "contract":
            continue
        ref = index[key[:-1] + ("contract",)]
        identical[key[-1]][0] += 1
        identical[key[-1]][1] += int(all(row[f] == ref[f] for f in fields))
    print("% rows identical to the reference run:", {k: f"{v[1]}/{v[0]}" for k, v in identical.items()})

    local = (
        ("full", "Newton LS, LM, Krylov LM, Cauchy (full)"),
        ("no_newton_ls", "without Newton LS"),
        ("no_lm", "without LM"),
        ("no_krylov", "without Krylov LM"),
        ("no_fallback", "without Cauchy"),
        ("newton_ls_only", "Newton LS only"),
        ("lm_only", "LM only"),
        ("krylov_only", "Krylov LM only"),
        ("fallback_only", "Cauchy only"),
    )
    print("% local action-collection ablation: success, median residual, median budget, traps, exhausted, accepted, rejected")
    for name, label in local:
        s = pick(study="collection", method_label="local_portfolio", collection=name)
        print(
            f"{label} & {s['root_successes']}/{s['root_cases']} & {tex_sci(float(s['median_residual_root_cases']))} "
            f"& {float(s['median_budget_used']):.1f} & {s['stationary_traps']} & {s['budget_exhausted_cases']} "
            f"& {s['accepted_steps']} & {s['rejected_trials']}\\\\"
        )
    for method, label in (("l3_lm", "LM and Cauchy"), ("l3_krylov_lm", "Krylov LM and Cauchy")):
        s = pick(study="mechanism", suite="baseline", method_label=method, mechanism="contract")
        print(
            f"{label} & {s['root_successes']}/{s['root_cases']} & {tex_sci(float(s['median_residual_root_cases']))} "
            f"& {float(s['median_budget_used']):.1f} & {s['stationary_traps']} & {s['budget_exhausted_cases']} "
            f"& {s['accepted_steps']} & {s['rejected_trials']}\\\\"
        )

    hybrid = (
        ("full", "Full hybrid"),
        ("no_box", "No box"),
        ("no_escape", "No escape"),
        ("no_branch", "No branch"),
        ("no_restarts", "No restarts"),
        ("no_radial", "No radial probes"),
        ("local_only", "Local-only hybrid"),
        ("local_lm_fallback", "Local solves: LM and Cauchy"),
        ("local_newton_ls_fallback", "Local solves: Newton LS and Cauchy"),
        ("local_no_newton_ls", "Local solves: no Newton LS"),
        ("local_fallback_only", "Local solves: Cauchy only"),
    )
    print("% controller action-collection ablation: success, median residual, median budget, certified, uncertified, budget/iter fail")
    for name, label in hybrid:
        s = pick(study="collection", method_label="hybrid", collection=name)
        fails = bucket_count("budget_or_iteration", study="collection", method_label="hybrid", collection=name)
        pct = 100.0 * int(s["root_successes"]) / int(s["root_cases"])
        print(
            f"{label} & {s['root_successes']}/{s['root_cases']} ({pct:.1f}\\%) & {tex_sci(float(s['median_residual_root_cases']))} "
            f"& {float(s['median_budget_used']):.1f} & {s['certified_roots']} "
            f"& {int(s['plain_roots']) + int(s['approx_roots'])} & {fails}\\\\"
        )


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--ablation-only', action='store_true', help='Print the paired root-hit table (Table 3).')
    group.add_argument('--ledger-only', action='store_true', help='Print the trace and ledger table (Table 9).')
    args = parser.parse_args()
    if args.ablation_only:
        paired_ablation_table()
        return
    if args.ledger_only:
        audit = json.loads((OUT / 'contract_condition_audit.json').read_text())
        print_ledger_rows(load_csv('level3_benchmark_results.csv'), audit['audits'][0]['per_method'])
        return
    contract_logging_tables()
    audit_numbers()
    paired_ablation_table()
    ablation_tables()


if __name__ == "__main__":
    main()
