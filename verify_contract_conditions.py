"""Audit of the logged contract traces against the hypotheses used in the paper.

The script re-checks, on every accepted step recorded by
``run_level3_benchmarks_logged.py``, the conditions that the convergence
statements of the manuscript assume:

* Definition 1(1): the computed acceptance inequality
  ``phi(x_k) - phi(x_k + s_k) >= eta * (E_k - ell_k)``;
* Definition 1(2): one-sided soundness, here the consistency between the
  recorded decrease and the recorded merit values (residual evaluations are
  exact, so the soundness error is zero up to roundoff);
* Definition 1(3): the defect lower bound ``E_k >= rho_k chi_k^2 / A_k`` for
  LM-type candidates, ``E_k >= alpha_k chi_k^2 / M_k^2`` for Newton line-search
  candidates, and the identity ``E_k = a_k chi_k^2`` used by the a posteriori
  bound;
* Assumption 1: the size of the linearization loss ``ell_k``;
* Corollary 1: the a posteriori stationarity bound on every maximal
  single-merit segment of every trace.

It also stress-tests Lemma 1 on implemented candidates (zero linearization
loss) on random dense instances by calling the candidate constructor of the
driver itself.

Run from the directory that contains this file, after the driver has written
its traces:

    python verify_contract_conditions.py

Outputs: ``benchmark_results_logged/contract_condition_audit.md`` and
``benchmark_results_logged/contract_condition_audit.json``.
"""

from __future__ import annotations

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_level3_benchmarks_logged as drv  # noqa: E402

ETA = 1.0e-4
EPS = float(np.finfo(float).eps)
LM_TYPE = {"lm", "krylov", "fallback", "newton", "lm_ratio"}
SINGLE_MERIT_METHODS = ("l3_lm", "l3_krylov_lm", "l3_portfolio")
REL = 1.0e-9


def fnum(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("nan")


def load_traces(path: Path) -> list[dict]:
    rows = []
    with path.open() as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def item_eta(item: dict) -> float:
    """Sufficient-decrease parameter of the family that produced the step."""
    eta = fnum(item.get("eta", ETA))
    return eta if math.isfinite(eta) and eta > 0.0 else ETA


def step_tolerance(item: dict) -> float:
    """Roundoff allowance for inequalities between recorded merit values."""
    scale = max(abs(fnum(item.get("phi_before"))), abs(fnum(item.get("phi_after"))), 1.0e-300)
    return 8.0 * EPS * scale


def acceptance_margin(item: dict) -> float:
    """actual - eta (E - loss); nonnegative when the contract test holds."""
    E = fnum(item.get("E"))
    loss = fnum(item.get("lin_loss"))
    return fnum(item.get("actual_decrease")) - item_eta(item) * (E - loss)


def violates_contract(item: dict) -> bool:
    margin = acceptance_margin(item)
    return (not math.isfinite(margin)) or margin < -step_tolerance(item)


def increases_merit(item: dict) -> bool:
    actual = fnum(item.get("actual_decrease"))
    return (not math.isfinite(actual)) or actual < -step_tolerance(item)


def split_segments(trace: list[dict]) -> list[list[dict]]:
    """Split a trace into maximal single-merit segments.

    Composite methods concatenate the traces of several local solves and
    corrector solves.  Inside one solve the merit after an accepted step is the
    merit before the next accepted step, so a segment ends when the stage label
    changes or when this continuity is broken.
    """
    segments: list[list[dict]] = []
    current: list[dict] = []
    for item in trace:
        if current:
            prev = current[-1]
            same_stage = (
                prev.get("stage") == item.get("stage")
                and prev.get("outer_stage") == item.get("outer_stage")
                and prev.get("source_method") == item.get("source_method")
            )
            pa = fnum(prev.get("phi_after"))
            pb = fnum(item.get("phi_before"))
            continuous = (
                math.isfinite(pa)
                and math.isfinite(pb)
                and abs(pa - pb) <= 8.0 * EPS * max(abs(pa), abs(pb), 1.0e-300)
            )
            if not (same_stage and continuous):
                segments.append(current)
                current = []
        current.append(item)
    if current:
        segments.append(current)
    return segments


def posteriori_bound(segment: list[dict]) -> tuple[float, float] | None:
    """Bound of Corollary 1 and the smallest recorded stationarity measure.

    Returns ``None`` when the segment carries no positive weight.
    """
    W = sum(drv.accepted_contract_weight(it) for it in segment)
    chis = [fnum(it.get("chi_before")) for it in segment]
    chis = [c for c in chis if math.isfinite(c)]
    if not (W > 0.0 and math.isfinite(W)) or not chis:
        return None
    eta = min(item_eta(it) for it in segment)
    loss = sum(max(fnum(it.get("lin_loss")), 0.0) for it in segment)
    phi0 = fnum(segment[0].get("phi_before"))
    phiN = fnum(segment[-1].get("phi_after"))
    bound = math.sqrt(max(phi0 - phiN + loss, 0.0) / (eta * W))
    return bound, min(chis)


def bound_is_violated(bound: float, min_chi: float) -> bool:
    return bound < min_chi * (1.0 - REL)


def trace_statistics(trace: list[dict]) -> dict:
    """Per-row counts used by the mechanism ablation."""
    segments = split_segments(trace)
    checked = violated = 0
    for segment in segments:
        result = posteriori_bound(segment)
        if result is None:
            continue
        checked += 1
        if bound_is_violated(*result):
            violated += 1
    return {
        "audit_accepted_steps": len(trace),
        "audit_contract_violations": sum(1 for it in trace if violates_contract(it)),
        "audit_merit_increases": sum(1 for it in trace if increases_merit(it)),
        "audit_segments": checked,
        "audit_bound_violations": violated,
    }


def quantiles(values: list[float]) -> dict:
    if not values:
        return {"count": 0}
    arr = np.asarray(values, dtype=float)
    return {
        "count": int(arr.size),
        "min": float(np.min(arr)),
        "q25": float(np.quantile(arr, 0.25)),
        "median": float(np.median(arr)),
        "q75": float(np.quantile(arr, 0.75)),
        "max": float(np.max(arr)),
    }


def audit_rows(rows: list[dict], label: str) -> dict:
    steps_total = 0
    by_candidate: Counter[str] = Counter()
    accept_violations = 0
    accept_violations_strict = 0
    worst_accept_margin = float("inf")
    monotone_violations = 0
    decrease_mismatch = 0
    loss_nonzero = 0
    loss_max = 0.0
    loss_ratio_max = 0.0
    loss_sum = 0.0
    exposure_sum = 0.0
    lm_type_steps = 0
    dominance_violations = 0
    worst_dominance = float("inf")
    exposure_identity_violations = 0
    defect_bound_violations = 0
    weight_identity_violations = 0
    newton_steps = 0
    newton_bound_checked = 0
    newton_bound_violations = 0
    krylov_rho: list[float] = []
    alphas: list[float] = []
    mus: list[float] = []
    envelopes: list[float] = []
    weights: list[float] = []
    ratios: list[float] = []
    segment_count = 0
    segment_bound_violations = 0
    segment_ratios: list[float] = []
    per_oracle: dict[str, Counter[str]] = defaultdict(Counter)
    per_method: dict[str, dict] = {}

    for row in rows:
        trace = row.get("trace", []) or []
        oracle = str(row.get("oracle_model", "exactJ") or "exactJ")
        method = str(row.get("method", ""))
        pm = per_method.setdefault(
            method,
            {
                "rows": 0,
                "steps": 0,
                "acceptance_violations": 0,
                "loss_nonzero_steps": 0,
                "loss_max": 0.0,
                "segments": 0,
                "segment_bound_violations": 0,
                "row_bounds": [],
                "row_min_chi": [],
                "row_ratios": [],
                "row_bound_violations": 0,
            },
        )
        pm["rows"] += 1
        for item in trace:
            steps_total += 1
            pm["steps"] += 1
            cand = str(item.get("candidate", ""))
            by_candidate[cand] += 1
            per_oracle[oracle]["steps"] += 1
            E = fnum(item.get("E"))
            loss = fnum(item.get("lin_loss"))
            actual = fnum(item.get("actual_decrease"))
            phi_b = fnum(item.get("phi_before"))
            phi_a = fnum(item.get("phi_after"))
            chi = fnum(item.get("chi_before"))
            tol = step_tolerance(item)

            # Definition 1(1): computed acceptance inequality.
            margin = acceptance_margin(item)
            worst_accept_margin = min(worst_accept_margin, margin)
            if margin < 0.0:
                accept_violations_strict += 1
            if violates_contract(item):
                accept_violations += 1
                pm["acceptance_violations"] += 1
                per_oracle[oracle]["acceptance_violations"] += 1

            # Definition 1(2): the recorded decrease is the merit decrease.
            if abs((phi_b - phi_a) - actual) > tol:
                decrease_mismatch += 1
            if increases_merit(item):
                monotone_violations += 1

            # Assumption 1: linearization loss.
            exposure_sum += max(E, 0.0)
            loss_sum += max(loss, 0.0)
            if loss != 0.0:
                loss_nonzero += 1
                pm["loss_nonzero_steps"] += 1
                loss_max = max(loss_max, loss)
                pm["loss_max"] = max(pm["loss_max"], loss)
                if E > 0.0:
                    loss_ratio_max = max(loss_ratio_max, loss / E)

            # Realized ratio of actual decrease to certified net exposure.
            if math.isfinite(E) and math.isfinite(loss) and E - loss > 0.0 and math.isfinite(actual):
                ratios.append(actual / (E - loss))

            # Identity used by the a posteriori bound: E_k = a_k chi_k^2.
            weight = fnum(item.get("a_weight"))
            if E > 0.0 and chi > 0.0 and math.isfinite(weight):
                if abs(weight * chi * chi - E) > REL * max(E, 1.0e-300):
                    weight_identity_violations += 1
                if weight > 0.0:
                    weights.append(weight)

            if cand in LM_TYPE:
                Dlin = fnum(item.get("Dlin"))
                E_stat = fnum(item.get("E_stat"))
                E_mu = fnum(item.get("E_mu"))
                A = fnum(item.get("A"))
                rho = fnum(item.get("rho"))
                mu = fnum(item.get("mu"))
                if all(math.isfinite(v) for v in (Dlin, E_stat, E_mu, A, rho)):
                    lm_type_steps += 1
                    envelopes.append(A)
                    if math.isfinite(mu):
                        mus.append(mu)
                    scale = max(abs(Dlin), abs(E_stat), abs(E_mu), 1.0e-300)
                    dom = (Dlin - max(E_stat, E_mu)) / scale
                    worst_dominance = min(worst_dominance, dom)
                    # Lemma: Dlin dominates both auxiliary exposures.
                    if dom < -REL:
                        dominance_violations += 1
                    if abs(E - max(Dlin, E_stat, E_mu, 0.0)) > 1.0e-12 * max(E, 1.0e-300):
                        exposure_identity_violations += 1
                    # Definition 1(3): E_k >= rho_k chi_k^2 / A_k.
                    lower = rho * chi * chi / A if A > 0.0 else float("nan")
                    if math.isfinite(lower) and E < lower * (1.0 - REL) - 1.0e-300:
                        defect_bound_violations += 1
                if cand == "krylov" and math.isfinite(rho):
                    krylov_rho.append(rho)
            elif cand == "newton_ls":
                newton_steps += 1
                alpha = fnum(item.get("alpha"))
                M_hat = fnum(item.get("M_hat"))
                if math.isfinite(alpha):
                    alphas.append(alpha)
                # Definition 1(3): E_k >= alpha_k chi_k^2 / M_k^2.
                if math.isfinite(alpha) and math.isfinite(M_hat) and M_hat > 0.0 and math.isfinite(chi):
                    newton_bound_checked += 1
                    lower = alpha * chi * chi / (M_hat * M_hat)
                    if E < lower * (1.0 - REL) - 1.0e-300:
                        newton_bound_violations += 1

        # Corollary 1 on every maximal single-merit segment.
        for segment in split_segments(trace):
            result = posteriori_bound(segment)
            if result is None:
                continue
            bound, min_chi = result
            segment_count += 1
            pm["segments"] += 1
            if bound_is_violated(bound, min_chi):
                segment_bound_violations += 1
                pm["segment_bound_violations"] += 1
                per_oracle[oracle]["segment_bound_violations"] += 1
            if min_chi > 0.0:
                segment_ratios.append(bound / min_chi)

        # Whole-row bound for local methods with one merit sequence.
        if method in SINGLE_MERIT_METHODS and trace:
            result = posteriori_bound(trace)
            if result is not None:
                bound, min_chi = result
                pm["row_bounds"].append(bound)
                pm["row_min_chi"].append(min_chi)
                if bound_is_violated(bound, min_chi):
                    pm["row_bound_violations"] += 1
                if min_chi > 0.0:
                    pm["row_ratios"].append(bound / min_chi)

    method_summary = {}
    for method, pm in sorted(per_method.items()):
        method_summary[method] = {
            "rows": pm["rows"],
            "steps": pm["steps"],
            "acceptance_violations": pm["acceptance_violations"],
            "loss_nonzero_steps": pm["loss_nonzero_steps"],
            "loss_max": pm["loss_max"],
            "segments": pm["segments"],
            "segment_bound_violations": pm["segment_bound_violations"],
            "row_bound_count": len(pm["row_bounds"]),
            "row_bound_violations": pm["row_bound_violations"],
            "median_row_bound": float(np.median(pm["row_bounds"])) if pm["row_bounds"] else float("nan"),
            "median_row_min_chi": float(np.median(pm["row_min_chi"])) if pm["row_min_chi"] else float("nan"),
            "row_bound_over_min_chi": quantiles(pm["row_ratios"]),
        }

    return {
        "label": label,
        "trace_rows": len(rows),
        "accepted_steps": steps_total,
        "accepted_by_candidate": dict(sorted(by_candidate.items())),
        "acceptance_violations": accept_violations,
        "acceptance_violations_without_roundoff_allowance": accept_violations_strict,
        "worst_acceptance_margin": worst_accept_margin,
        "monotone_violations": monotone_violations,
        "decrease_record_mismatches": decrease_mismatch,
        "loss_nonzero_steps": loss_nonzero,
        "loss_max": loss_max,
        "loss_over_exposure_max": loss_ratio_max,
        "loss_sum": loss_sum,
        "exposure_sum": exposure_sum,
        "lm_type_steps": lm_type_steps,
        "dominance_violations": dominance_violations,
        "worst_relative_dominance_margin": worst_dominance,
        "exposure_identity_violations": exposure_identity_violations,
        "defect_bound_violations": defect_bound_violations,
        "newton_ls_steps": newton_steps,
        "newton_ls_bound_checked": newton_bound_checked,
        "newton_ls_bound_violations": newton_bound_violations,
        "weight_identity_violations": weight_identity_violations,
        "krylov_rho": quantiles(krylov_rho),
        "newton_ls_alpha": quantiles(alphas),
        "newton_ls_full_steps": int(sum(1 for a in alphas if a == 1.0)),
        "damping_mu": quantiles(mus),
        "envelope_A": quantiles(envelopes),
        "weight_a": quantiles(weights),
        "realized_ratio": quantiles(ratios),
        "realized_ratio_below_1e-2": int(sum(1 for v in ratios if v < 1.0e-2)),
        "realized_ratio_count": len(ratios),
        "single_merit_segments": segment_count,
        "segment_bound_violations": segment_bound_violations,
        "segment_bound_over_min_chi": quantiles(segment_ratios),
        "per_oracle": {k: dict(v) for k, v in sorted(per_oracle.items())},
        "per_method": method_summary,
    }


def lemma_self_test(trials: int = 4000, seed: int = 20261203) -> dict:
    """Stress-test Lemma 1 with the candidate constructor of the driver."""
    rng = np.random.default_rng(seed)
    modes = ("newton", "lm", "krylov", "fallback")
    worst = {mode: float("inf") for mode in modes}
    worst_sum = dict(worst)
    worst_bound = dict(worst)
    max_loss_ratio = {mode: 0.0 for mode in modes}
    min_rho = {mode: float("inf") for mode in modes}
    counted: Counter[str] = Counter()
    skipped: Counter[str] = Counter()
    for _ in range(trials):
        n = int(rng.integers(1, 41))
        cond_exp = float(rng.uniform(0.0, 8.0))
        U, _ = np.linalg.qr(rng.standard_normal((n, n)))
        V, _ = np.linalg.qr(rng.standard_normal((n, n)))
        sing = np.logspace(0.0, -cond_exp, n) * float(10.0 ** rng.uniform(-3.0, 3.0))
        J = (U * sing) @ V.T
        F = rng.standard_normal(n) * float(10.0 ** rng.uniform(-6.0, 3.0))
        g = J.T @ F
        chi = drv.norm2(g)
        mu = float(10.0 ** rng.uniform(-12.0, 6.0))
        for mode in modes:
            mode_mu = 0.0 if mode == "newton" else mu
            if mode == "newton" and cond_exp > 6.0:
                # The Newton candidate of the lemma is an exact linear solve;
                # skip nearly singular systems where the computed solve is not.
                skipped[mode] += 1
                continue
            c = drv.make_l3_contract_candidate(F, J, g, mode_mu, mode, cJ=float("inf"))
            if not np.all(np.isfinite(c.s)):
                skipped[mode] += 1
                continue
            counted[mode] += 1
            scale = max(abs(c.Dlin), abs(c.E_stat), abs(c.E_mu), 1.0e-300)
            worst[mode] = min(worst[mode], (c.Dlin - max(c.E_stat, c.E_mu)) / scale)
            worst_sum[mode] = min(worst_sum[mode], (c.Dlin - c.E_stat - c.E_mu) / scale)
            lower = c.rho * chi * chi / c.A
            worst_bound[mode] = min(worst_bound[mode], (c.E - lower) / max(abs(c.E), abs(lower), 1.0e-300))
            min_rho[mode] = min(min_rho[mode], c.rho)
            if c.E > 0.0:
                max_loss_ratio[mode] = max(max_loss_ratio[mode], c.lin_loss / c.E)
    return {
        "trials": trials,
        "seed": seed,
        "instances": dict(counted),
        "skipped": dict(skipped),
        "worst_relative_dominance_margin": worst,
        "worst_relative_sum_margin": worst_sum,
        "worst_relative_defect_bound_margin": worst_bound,
        "max_loss_over_exposure": max_loss_ratio,
        "min_rho": min_rho,
    }


def fmt(value) -> str:
    if isinstance(value, float):
        if not math.isfinite(value):
            return "n/a"
        return f"{value:.3e}"
    return str(value)


def quantile_row(q: dict, digits: str = ".2e") -> str:
    if not q.get("count", 0):
        return "0 | n/a | n/a | n/a | n/a | n/a"
    return (
        f"{q['count']} | {q['min']:{digits}} | {q['q25']:{digits}} | {q['median']:{digits}} "
        f"| {q['q75']:{digits}} | {q['max']:{digits}}"
    )


def write_markdown(audits: list[dict], lemma: dict, path: Path) -> None:
    lines = ["# Contract Condition Audit", ""]
    lines.append(
        "Every accepted step logged by `run_level3_benchmarks_logged.py` is re-checked against the "
        "hypotheses of Definition 1, Assumption 1 and Corollary 1 of the paper.  Inequalities between recorded "
        "merit values use a roundoff allowance of 8 machine epsilons relative to the merit value; the "
        "row without allowance uses none.  The sufficient-decrease parameter is 1e-4 for the contract "
        "solvers and 5e-5 for the LM gain-ratio stages (`lm_ratio`)."
    )
    lines.append("")
    lines.append("## Step-level checks")
    lines.append("")
    lines.append("| Quantity | " + " | ".join(a["label"] for a in audits) + " |")
    lines.append("|---|" + "|".join(["---:"] * len(audits)) + "|")
    spec = [
        ("Trace rows", "trace_rows"),
        ("Accepted steps", "accepted_steps"),
        ("Acceptance inequality violated", "acceptance_violations"),
        ("Acceptance inequality violated, no roundoff allowance", "acceptance_violations_without_roundoff_allowance"),
        ("Worst acceptance margin, actual - eta (E - loss)", "worst_acceptance_margin"),
        ("Steps with merit increase", "monotone_violations"),
        ("Recorded decrease inconsistent with merit values", "decrease_record_mismatches"),
        ("Steps with nonzero linearization loss", "loss_nonzero_steps"),
        ("Largest linearization loss", "loss_max"),
        ("Largest loss / exposure", "loss_over_exposure_max"),
        ("Sum of losses", "loss_sum"),
        ("Sum of exposures", "exposure_sum"),
        ("LM-type steps (LM, LM gain ratio, Krylov LM, Cauchy, corrector Newton)", "lm_type_steps"),
        ("Dlin < max(E_stat, E_mu) beyond 1e-9 relative", "dominance_violations"),
        ("Worst relative margin of Dlin - max(E_stat, E_mu)", "worst_relative_dominance_margin"),
        ("E differs from max(Dlin, E_stat, E_mu, 0)", "exposure_identity_violations"),
        ("LM-type steps with E < rho chi^2 / A", "defect_bound_violations"),
        ("Newton line-search steps", "newton_ls_steps"),
        ("Newton line-search steps with E < alpha chi^2 / M^2", "newton_ls_bound_violations"),
        ("Newton line-search steps with full step alpha = 1", "newton_ls_full_steps"),
        ("a_weight chi^2 differs from E", "weight_identity_violations"),
        ("Single-merit segments", "single_merit_segments"),
        ("Segments violating the a posteriori bound", "segment_bound_violations"),
    ]
    for title, key in spec:
        lines.append("| " + title + " | " + " | ".join(fmt(a[key]) for a in audits) + " |")
    lines.append("")
    lines.append("## Accepted steps by candidate")
    lines.append("")
    for a in audits:
        lines.append(f"- {a['label']}: " + ", ".join(f"{k}: {v}" for k, v in a["accepted_by_candidate"].items()))
    lines.append("")
    lines.append("## Realized contract constants on accepted steps")
    lines.append("")
    lines.append("| Run | Quantity | Count | min | q25 | median | q75 | max |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for a in audits:
        lines.append(f"| {a['label']} | Krylov retained fraction rho | " + quantile_row(a["krylov_rho"], ".15f") + " |")
        lines.append(f"| {a['label']} | Newton line-search step length alpha | " + quantile_row(a["newton_ls_alpha"]) + " |")
        lines.append(f"| {a['label']} | damping mu (LM-type steps) | " + quantile_row(a["damping_mu"]) + " |")
        lines.append(f"| {a['label']} | envelope A = M^2 + mu (LM-type steps) | " + quantile_row(a["envelope_A"]) + " |")
        lines.append(f"| {a['label']} | weight a = E / chi^2 (all steps) | " + quantile_row(a["weight_a"]) + " |")
        lines.append(f"| {a['label']} | realized ratio actual / (E - loss) | " + quantile_row(a["realized_ratio"]) + " |")
    lines.append("")
    for a in audits:
        lines.append(
            f"- {a['label']}: realized ratio below 1e-2 in {a['realized_ratio_below_1e-2']} of {a['realized_ratio_count']} steps"
        )
    lines.append("")
    lines.append("## Conservatism of the a posteriori bound on single-merit segments")
    lines.append("")
    lines.append("Ratio of the bound of Corollary 1 to the smallest recorded stationarity measure.")
    lines.append("")
    lines.append("| Run | Count | min | q25 | median | q75 | max |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for a in audits:
        lines.append(f"| {a['label']} | " + quantile_row(a["segment_bound_over_min_chi"]) + " |")
    lines.append("")
    lines.append("## Per-method summary")
    lines.append("")
    for a in audits:
        lines.append(f"### {a['label']}")
        lines.append("")
        lines.append(
            "| Method | Trace rows | Accepted steps | Acceptance violations | Nonzero-loss steps | Largest loss "
            "| Segments | Segment bound violations | Rows with one merit sequence | Row bound violations "
            "| Median row bound | Median min chi | Median bound / min chi |"
        )
        lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for method, s in a["per_method"].items():
            ratio = s["row_bound_over_min_chi"]
            lines.append(
                f"| {method} | {s['rows']} | {s['steps']} | {s['acceptance_violations']} | {s['loss_nonzero_steps']} "
                f"| {fmt(float(s['loss_max']))} | {s['segments']} | {s['segment_bound_violations']} "
                f"| {s['row_bound_count']} | {s['row_bound_violations']} | {fmt(s['median_row_bound'])} "
                f"| {fmt(s['median_row_min_chi'])} | {fmt(ratio['median']) if ratio.get('count', 0) else 'n/a'} |"
            )
        lines.append("")
    lines.append("## Accepted steps by Jacobian oracle")
    lines.append("")
    for a in audits:
        lines.append(f"- {a['label']}: " + "; ".join(f"{k}: {dict(v)}" for k, v in a["per_oracle"].items()))
    lines.append("")
    lines.append("## Lemma 1 stress test")
    lines.append("")
    lines.append(
        f"{lemma['trials']} random dense instances (dimension 1-40, condition number up to 1e8, damping 1e-12 to 1e6); "
        "candidates are built by `make_l3_contract_candidate`.  Margins are relative to the largest of the three "
        "exposures; a value at the level of machine precision means that the inequality holds up to roundoff."
    )
    lines.append("")
    lines.append(
        "| Candidate | Instances | Worst margin of Dlin - max(E_stat, E_mu) | Worst margin of Dlin - E_stat - E_mu "
        "| Worst margin of E - rho chi^2/A | Largest loss / exposure | Smallest rho |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for mode in ("newton", "lm", "krylov", "fallback"):
        lines.append(
            f"| {mode} | {lemma['instances'].get(mode, 0)} | {lemma['worst_relative_dominance_margin'][mode]:.3e} "
            f"| {lemma['worst_relative_sum_margin'][mode]:.3e} "
            f"| {lemma['worst_relative_defect_bound_margin'][mode]:.3e} | {lemma['max_loss_over_exposure'][mode]:.3e} "
            f"| {lemma['min_rho'][mode]:.15f} |"
        )
    lines.append("")
    path.write_text("\n".join(lines) + "\n")


def main() -> None:
    outdir = HERE / "benchmark_results_logged"
    targets = [
        (outdir / "level3_contract_traces.jsonl", "baseline suite"),
        (outdir / "hard_contract_traces.jsonl", "hard suite"),
    ]
    audits = []
    for path, label in targets:
        if not path.exists():
            continue
        audit = audit_rows(load_traces(path), label)
        audit["file"] = path.name
        audits.append(audit)
    lemma = lemma_self_test()
    with (outdir / "contract_condition_audit.json").open("w") as handle:
        json.dump({"audits": audits, "lemma_self_test": lemma}, handle, indent=2, allow_nan=True)
    write_markdown(audits, lemma, outdir / "contract_condition_audit.md")
    print((outdir / "contract_condition_audit.md").read_text())


if __name__ == "__main__":
    main()
