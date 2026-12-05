from __future__ import annotations

import csv
import json
import math
import time
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np


ROOT_TOL = 1.0e-8
APPROX_ROOT_TOL = 1.0e-6
CHI_TOL = 1.0e-8
MAX_NORM = 1.0e8
EVAL_BUDGET_UNITS = 500
BUDGET_SENTINEL = 1.0e100
HOMOTOPY_PATH_STEPS = 28
BRANCH_MAX_STATES = 5
BRANCH_MAX_STEPS = 36
FAR_START_BASE_NORM = 2.5
SUCCESS_STATUSES = {"root", "certified_root", "approx_root"}
STATUS_RANK = {
    "certified_root": 50,
    "root": 40,
    "approx_root": 35,
    "excluded_no_root": 20,
    "box_exhausted": 10,
    "branch_exhausted": 10,
    "certificate_fail": 10,
    "stationary_nonroot": 10,
    "escaped_to_infinity": 10,
    "diverged": 10,
    "max_iter": 10,
    "stage_budget_stop": 10,
}


@dataclass
class Problem:
    name: str
    n: int
    f: Callable[[np.ndarray], np.ndarray]
    j: Callable[[np.ndarray], np.ndarray]
    starts: list[np.ndarray]
    has_root: bool = True
    tags: str = ""


@dataclass
class EvalBudget:
    max_units: int = EVAL_BUDGET_UNITS
    used: int = 0
    exhausted: bool = False

    def consume(self) -> bool:
        if self.used >= self.max_units:
            self.exhausted = True
            return False
        self.used += 1
        return True

    def remaining(self) -> int:
        return max(self.max_units - self.used, 0)


@dataclass
class ContractCandidate:
    s: np.ndarray
    E: float
    lin_loss: float
    name: str
    linear_solves: int
    mu: float
    A: float
    rho: float
    Dlin: float
    E_stat: float
    E_mu: float
    step_norm: float
    hard_ok: bool

    @property
    def net(self) -> float:
        return self.E - self.lin_loss


class EvalContext:
    def __init__(self, problem: Problem, budget: EvalBudget | None = None):
        self.problem = problem
        self.budget = budget
        self.nfev = 0
        self.njev = 0
        self._cached_F: dict[bytes, np.ndarray] = {}
        self._cached_J: dict[bytes, np.ndarray] = {}

    def _sentinel_vector(self) -> np.ndarray:
        return np.full(self.problem.n, BUDGET_SENTINEL, dtype=float)

    def _sentinel_jacobian(self) -> np.ndarray:
        return BUDGET_SENTINEL ** 0.5 * np.eye(self.problem.n, dtype=float)

    def F(self, x: np.ndarray) -> np.ndarray:
        arr = np.asarray(x, dtype=float)
        if self.budget is not None and not self.budget.consume():
            return self._sentinel_vector()
        self.nfev += 1
        value = np.asarray(self.problem.f(arr), dtype=float)
        self._cached_F[arr.tobytes()] = value.copy()  # bounded by the charged-call budget
        return value

    def J(self, x: np.ndarray) -> np.ndarray:
        arr = np.asarray(x, dtype=float)
        if self.budget is not None and not self.budget.consume():
            return self._sentinel_jacobian()
        self.njev += 1
        value = np.asarray(self.problem.j(arr), dtype=float)
        self._remember(self._cached_J, arr, value, 4)
        return value

    @staticmethod
    def _remember(store: dict, x: np.ndarray, value: np.ndarray, keep: int) -> None:
        store[x.tobytes()] = value.copy()
        while len(store) > keep:
            store.pop(next(iter(store)))

    def measures(self, x: np.ndarray) -> tuple[float, float, float]:
        """Residual norm, stationarity measure and merit at x.

        Values already computed at x in this context are reused; every other
        evaluation is charged to the shared F/J budget.  Once the budget is
        spent, a quantity that was never computed is reported as infinite; it
        is not evaluated outside the counter.
        """
        arr = np.asarray(x, dtype=float)
        key = arr.tobytes()
        inf = float("inf")
        try:
            F = self._cached_F.get(key)
            if F is None:
                if self.budget is not None and self.budget.remaining() <= 0:
                    return inf, inf, inf
                F = self.F(arr)
            J = self._cached_J.get(key)
            if J is None:
                if self.budget is not None and self.budget.remaining() <= 0:
                    return norm2(F), inf, phi_from_residual(F)
                J = self.J(arr)
            return norm2(F), norm2(J.T @ F), phi_from_residual(F)
        except Exception:
            return inf, inf, inf


class ResidualContext:
    def __init__(
        self,
        n: int,
        f: Callable[[np.ndarray], np.ndarray],
        j: Callable[[np.ndarray], np.ndarray],
        base: EvalContext | None = None,
    ):
        self.problem = type("ResidualProblem", (), {"n": n, "name": "augmented"})()
        self._f = f
        self._j = j
        self.base = base
        self.nfev = 0
        self.njev = 0

    def F(self, x: np.ndarray) -> np.ndarray:
        self.nfev += 1
        return np.asarray(self._f(np.asarray(x, dtype=float)), dtype=float)

    def J(self, x: np.ndarray) -> np.ndarray:
        self.njev += 1
        return np.asarray(self._j(np.asarray(x, dtype=float)), dtype=float)

    def total_nfev(self) -> int:
        return self.nfev + (0 if self.base is None else self.base.nfev)

    def total_njev(self) -> int:
        return self.njev + (0 if self.base is None else self.base.njev)


def norm2(v: np.ndarray) -> float:
    return float(np.linalg.norm(v))


def phi_from_residual(F: np.ndarray) -> float:
    return 0.5 * float(np.dot(F, F))


def is_finite_iterate(x: np.ndarray) -> bool:
    arr = np.asarray(x, dtype=float)
    return bool(np.all(np.isfinite(arr)) and norm2(arr) <= MAX_NORM)


def is_root_candidate(residual: float, x: np.ndarray, tol: float = ROOT_TOL) -> bool:
    return bool(np.isfinite(residual) and residual <= tol and is_finite_iterate(x))


def is_approx_root_candidate(residual: float, x: np.ndarray, tol: float = APPROX_ROOT_TOL) -> bool:
    return bool(np.isfinite(residual) and residual <= tol and is_finite_iterate(x))


def is_asymptotic_escape(x: np.ndarray, residual: float, chi: float | None = None) -> bool:
    arr = np.asarray(x, dtype=float)
    if not np.all(np.isfinite(arr)):
        return True
    if norm2(arr) > MAX_NORM:
        return True
    escape_floor = 100.0 * far_start_floor(arr.size)
    if norm2(arr) < escape_floor or residual > 1.0e-2:
        return False
    return chi is None or chi <= max(1.0e-6, 100.0 * CHI_TOL)


def guarded_status(status: str, x: np.ndarray, residual: float, chi: float) -> str:
    if status in SUCCESS_STATUSES and not is_approx_root_candidate(residual, x):
        return "escaped_to_infinity" if np.isfinite(residual) and residual <= APPROX_ROOT_TOL else "diverged"
    if status in {"stationary_nonroot", "certificate_fail", "line_search_fail", "lm_fail", "max_iter", "box_exhausted", "box_unresolved"}:
        if is_asymptotic_escape(x, residual, chi):
            return "escaped_to_infinity"
    return status


def row_has_usable_root(row: dict, tol: float = APPROX_ROOT_TOL) -> bool:
    return bool(row.get("success", False)) or is_approx_root_candidate(
        float(row["final_residual"]),
        np.asarray(row["final_x"], dtype=float),
        tol,
    )


def safe_solve(A: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, bool]:
    try:
        return np.linalg.solve(A, b), True
    except np.linalg.LinAlgError:
        return np.linalg.lstsq(A, b, rcond=None)[0], False


def spectral_norm(J: np.ndarray) -> float:
    if J.size == 0:
        return 0.0
    return float(np.linalg.norm(J, 2))


def krylov_basis(H: np.ndarray, g: np.ndarray, r: int) -> np.ndarray:
    n = g.size
    ng = norm2(g)
    if ng == 0.0:
        return np.zeros((n, 0))
    cols = [g / ng]
    for _ in range(1, min(r, n)):
        w = H @ cols[-1]
        for v in cols:
            w = w - float(np.dot(v, w)) * v
        nw = norm2(w)
        if nw < 1.0e-12:
            break
        cols.append(w / nw)
    return np.column_stack(cols)


def base_result(
    *,
    method: str,
    problem: str,
    start_id: int,
    status: str,
    x: np.ndarray,
    residual: float,
    chi: float,
    phi: float,
    iters: int,
    accepted: int,
    rejected: int,
    nfev: int,
    njev: int,
    linear_solves: int,
    elapsed: float,
    extra: dict | None = None,
) -> dict:
    status = guarded_status(status, x, residual, chi)
    out = {
        "method": method,
        "problem": problem,
        "start_id": start_id,
        "status": status,
        "success": status in SUCCESS_STATUSES and is_approx_root_candidate(residual, x),
        "final_residual": residual,
        "final_chi": chi,
        "final_phi": phi,
        "iters": iters,
        "accepted": accepted,
        "rejected": rejected,
        "nfev": nfev,
        "njev": njev,
        "linear_solves": linear_solves,
        "time_sec": elapsed,
        "x_norm": norm2(x),
        "final_x": np.asarray(x, dtype=float).tolist(),
    }
    if extra:
        out.update(extra)
    return out


def final_measures(ctx: EvalContext | ResidualContext, x: np.ndarray) -> tuple[float, float, float]:
    try:
        F = ctx.F(x)
        J = ctx.J(x)
        residual = norm2(F)
        chi = norm2(J.T @ F)
        return residual, chi, phi_from_residual(F)
    except Exception:
        return float("inf"), float("inf"), float("inf")


def problem_measures(problem: Problem, x: np.ndarray) -> tuple[float, float, float]:
    try:
        arr = np.asarray(x, dtype=float)
        F = np.asarray(problem.f(arr), dtype=float)
        J = np.asarray(problem.j(arr), dtype=float)
        residual = norm2(F)
        chi = norm2(J.T @ F)
        return residual, chi, phi_from_residual(F)
    except Exception:
        return float("inf"), float("inf"), float("inf")


def reported_measures(ctx: EvalContext | ResidualContext, x: np.ndarray) -> tuple[float, float, float]:
    if isinstance(ctx, EvalContext):
        return ctx.measures(x)
    return final_measures(ctx, x)


def contract_step_weight(E: float, chi_before: float) -> float:
    if not np.isfinite(E) or E <= 0.0:
        return 0.0
    if not np.isfinite(chi_before) or chi_before <= 0.0:
        return 0.0
    return float(E / max(chi_before * chi_before, 1.0e-300))


def accepted_contract_weight(item: dict) -> float:
    raw = item.get("a_weight")
    try:
        weight = float(raw)
    except (TypeError, ValueError):
        weight = float("nan")
    if np.isfinite(weight) and weight > 0.0:
        return weight
    try:
        return contract_step_weight(float(item.get("E", 0.0)), float(item.get("chi_before", float("nan"))))
    except (TypeError, ValueError):
        return 0.0


def contract_log_extra(
    trace: list[dict],
    accept_counts: Counter[str] | None = None,
    tried_counts: Counter[str] | None = None,
) -> dict:
    if accept_counts is None:
        accept_counts = Counter(str(item.get("candidate", "")) for item in trace if item.get("candidate"))
    if tried_counts is None:
        tried_counts = Counter()

    contract_E_sum = float(sum(float(item.get("E", 0.0) or 0.0) for item in trace))
    contract_loss_sum = float(sum(float(item.get("lin_loss", 0.0) or 0.0) for item in trace))
    contract_net_sum = float(sum(float(item.get("net", 0.0) or 0.0) for item in trace))
    contract_actual_sum = float(sum(float(item.get("actual_decrease", 0.0) or 0.0) for item in trace))
    contract_weight_sum = float(sum(accepted_contract_weight(item) for item in trace))

    return {
        "certificate_accepts": int(sum(accept_counts.values())),
        "contract_trace": trace,
        "contract_accept_counts": dict(accept_counts),
        "contract_tried_counts": dict(tried_counts),
        "contract_E_sum": contract_E_sum,
        "contract_loss_sum": contract_loss_sum,
        "contract_net_sum": contract_net_sum,
        "contract_actual_sum": contract_actual_sum,
        "contract_weight_sum": contract_weight_sum,
    }


def absorb_contract_log(
    row: dict,
    trace: list[dict],
    accept_counts: Counter[str],
    tried_counts: Counter[str],
    stage: str,
) -> None:
    row_trace = row.get("contract_trace", []) or []
    for entry in row_trace:
        item = dict(entry)
        item.setdefault("source_method", row.get("method", ""))
        if "stage" in item:
            item.setdefault("outer_stage", stage)
        else:
            item["stage"] = stage
        item["aggregate_accepted_index"] = len(trace) + 1
        item["a_weight"] = accepted_contract_weight(item)
        trace.append(item)

    row_accept_counts = row.get("contract_accept_counts", {}) or {}
    if row_accept_counts:
        accept_counts.update({str(k): int(v) for k, v in row_accept_counts.items()})
    elif row_trace:
        accept_counts.update(str(item.get("candidate", "")) for item in row_trace if item.get("candidate"))

    row_tried_counts = row.get("contract_tried_counts", {}) or {}
    if row_tried_counts:
        tried_counts.update({str(k): int(v) for k, v in row_tried_counts.items()})


@dataclass
class SearchBox:
    center: np.ndarray
    radius: np.ndarray
    depth: int = 0


@dataclass
class KrawczykReport:
    success: bool
    margin: float
    y: np.ndarray
    radius_image: np.ndarray


@dataclass(frozen=True)
class HybridConfig:
    method_name: str = "l3_framework_hybrid"
    enable_fast_lm: bool = True
    enable_radial: bool = True
    enable_early_seeds: bool = True
    enable_local: bool = True
    enable_escape: bool = True
    enable_restarts: bool = True
    enable_branch: bool = True
    enable_box: bool = True
    budget_reserve_scale: float = 1.0
    budget_reserve_cap_fraction: float = 0.45
    radial_stage_cap_low: int = 45
    radial_stage_cap_high: int = 75
    radial_stage_cap_very_high: int = 90
    radial_max_selected_low: int = 3
    radial_max_selected_high: int = 4
    early_seed_max_low: int = 3
    early_seed_max_high: int = 2
    restart_atlas_max_low: int = 6
    restart_atlas_max_high: int = 10
    restart_screen_selected_high: int = 4
    restart_screen_selected_very_high: int = 3
    # Candidate collection of the local contract solves launched by the
    # controller.  ``None`` keeps the default four-family portfolio.
    local_portfolio: tuple[str, ...] | None = None


@dataclass(frozen=True)
class ContractMechanism:
    """Acceptance and selection rules of the contract layer.

    The default instance is the mechanism described in the paper.  The other
    instances are used only by the mechanism ablation in
    ``run_contract_ablation.py``: they keep the action generators, the stage
    schedule, and the budget rules fixed and replace the contract tests.
    """

    name: str = "contract"
    # "contract": sufficient decrease against the certified exposure;
    # "descent": plain monotone decrease of the merit function;
    # "none": no acceptance test.
    accept_rule: str = "contract"
    # Rank LM-type candidates by certified net exposure per step-size proxy.
    rank_by_exposure: bool = True
    # Discard candidates with nonpositive certified net exposure before any
    # trial residual is evaluated.
    screen_by_exposure: bool = True


DEFAULT_MECHANISM = ContractMechanism()
_ACTIVE_MECHANISM = DEFAULT_MECHANISM


def active_mechanism() -> ContractMechanism:
    return _ACTIVE_MECHANISM


@contextmanager
def use_mechanism(mechanism: ContractMechanism):
    """Run the enclosed solver calls with an ablated contract mechanism."""
    global _ACTIVE_MECHANISM
    previous = _ACTIVE_MECHANISM
    _ACTIVE_MECHANISM = mechanism
    try:
        yield mechanism
    finally:
        _ACTIVE_MECHANISM = previous


def trial_was_charged(ctx) -> bool:
    """False when the last trial evaluation returned a budget sentinel."""
    base = ctx.base if isinstance(ctx, ResidualContext) else ctx
    budget = getattr(base, "budget", None)
    return budget is None or not budget.exhausted


def ablated_accept(mechanism: ContractMechanism, ctx, phin: float, actual: float) -> bool:
    """Acceptance rules that replace the contract test in the mechanism ablation."""
    if mechanism.accept_rule == "descent":
        return bool(np.isfinite(phin) and actual > 0.0)
    if mechanism.accept_rule == "none":
        return bool(np.isfinite(phin) and trial_was_charged(ctx))
    raise ValueError(f"unknown acceptance rule: {mechanism.accept_rule}")


def contract_quantities(
    F: np.ndarray,
    J: np.ndarray,
    g: np.ndarray,
    s: np.ndarray,
    mu: float,
    rho: float = 1.0,
) -> dict:
    """Contract data of a given step, computed as in ``make_l3_contract_candidate``."""
    M = max(spectral_norm(J), 1.0e-12)
    A = M * M + max(mu, 0.0)
    chi = norm2(g)
    lin = F + J @ s
    Dlin = float(np.dot(F, F) - np.dot(lin, lin))
    E_stat = rho * chi * chi / A
    E_mu = mu * float(np.dot(s, s))
    E = max(Dlin, E_stat, E_mu, 0.0)
    lin_loss = max(E_stat - Dlin, 0.0) + max(E_mu - Dlin, 0.0)
    return {
        "E": float(E),
        "lin_loss": float(lin_loss),
        "A": float(A),
        "rho": float(rho),
        "Dlin": float(Dlin),
        "E_stat": float(E_stat),
        "E_mu": float(E_mu),
        "step_norm": norm2(s),
    }


def box_sample_points(center: np.ndarray, radius: np.ndarray, max_points: int = 256) -> list[np.ndarray]:
    n = center.size
    points = [center.copy()]
    if n <= 8 and 2**n <= max_points:
        for mask in range(2**n):
            signs = np.array([1.0 if (mask >> i) & 1 else -1.0 for i in range(n)])
            points.append(center + signs * radius)
    else:
        axis_budget = max(1, min(n, (max_points - 1) // 2))
        if axis_budget >= n:
            axis_indices = range(n)
        else:
            axis_indices = np.unique(np.linspace(0, n - 1, axis_budget, dtype=int))
        for i in axis_indices:
            e = np.zeros(n)
            e[i] = 1.0
            points.append(center + radius * e)
            points.append(center - radius * e)
        rng = np.random.default_rng(12345 + n)
        for _ in range(max(0, min(max_points, 4 * n) - len(points))):
            points.append(center + rng.uniform(-1.0, 1.0, size=n) * radius)
    return points


def sampled_jacobian_bounds(
    ctx: EvalContext,
    box: SearchBox,
    max_points: int = 128,
) -> tuple[np.ndarray, float]:
    points = box_sample_points(box.center, box.radius, max_points=max_points)
    J_abs = None
    L = 0.0
    for p in points:
        Jp = ctx.J(p)
        J_abs = np.abs(Jp) if J_abs is None else np.maximum(J_abs, np.abs(Jp))
        L = max(L, spectral_norm(Jp))
    # Safety inflation because this script does not have symbolic interval
    # extensions for arbitrary benchmark functions.
    return 1.25 * J_abs, 1.25 * L


def box_exclusion_bound(ctx: EvalContext, box: SearchBox) -> float:
    Fc = ctx.F(box.center)
    _, L = sampled_jacobian_bounds(ctx, box, max_points=64)
    return max(norm2(Fc) - L * norm2(box.radius), 0.0)


def krawczyk_inclusion(ctx: EvalContext, box: SearchBox) -> KrawczykReport:
    n = box.center.size
    Fc = ctx.F(box.center)
    Jc = ctx.J(box.center)
    if Jc.shape != (n, n):
        return KrawczykReport(False, -float("inf"), box.center.copy(), np.full(n, float("inf")))
    C, ok = safe_solve(Jc, np.eye(n))
    if not ok or not np.all(np.isfinite(C)):
        return KrawczykReport(False, -float("inf"), box.center.copy(), np.full(n, float("inf")))
    y = box.center - C @ Fc
    points = box_sample_points(box.center, box.radius, max_points=128)
    R_abs = np.zeros((n, n))
    for p in points[1:]:
        Jp = ctx.J(p)
        R_abs = np.maximum(R_abs, np.abs(np.eye(n) - C @ Jp))
    R_abs *= 1.25
    radius_image = np.abs(y - box.center) + R_abs @ box.radius
    slack = box.radius - radius_image
    margin = float(np.min(slack / np.maximum(box.radius, 1.0e-300)))
    return KrawczykReport(bool(np.all(slack > 1.0e-12)), margin, y, radius_image)


def verified_krawczyk_candidate(
    ctx: EvalContext,
    report: KrawczykReport,
) -> tuple[bool, np.ndarray, float, float, float]:
    y = np.asarray(report.y, dtype=float)
    residual, chi, ph = final_measures(ctx, y)
    return bool(report.success and is_root_candidate(residual, y)), y, residual, chi, ph


def split_box(box: SearchBox) -> tuple[SearchBox, SearchBox]:
    idx = int(np.argmax(box.radius))
    new_radius = box.radius.copy()
    new_radius[idx] *= 0.5
    c1 = box.center.copy()
    c2 = box.center.copy()
    c1[idx] -= new_radius[idx]
    c2[idx] += new_radius[idx]
    return SearchBox(c1, new_radius, box.depth + 1), SearchBox(c2, new_radius, box.depth + 1)


def small_inclusion_box(x: np.ndarray) -> SearchBox:
    radius = np.maximum(1.0e-6, 1.0e-5 * np.maximum(1.0, np.abs(x)))
    return SearchBox(np.asarray(x, dtype=float).copy(), radius, 0)


def far_start_floor(n: int) -> float:
    return max(FAR_START_BASE_NORM, 0.45 * math.sqrt(max(n, 1)))


def deterministic_direction(n: int, salt: int) -> np.ndarray:
    if n == 1:
        return np.array([1.0 if salt % 2 == 0 else -1.0])
    idx = np.arange(1, n + 1, dtype=float)
    v = np.sin((salt + 1.0) * 1.371 * idx) + 0.37 * np.cos((salt + 2.0) * 0.731 * idx)
    nv = norm2(v)
    if nv <= 1.0e-14:
        v = np.ones(n)
        nv = norm2(v)
    return v / nv


def ensure_far_from_origin(x: np.ndarray, salt: int, min_norm: float | None = None) -> np.ndarray:
    arr = np.asarray(x, dtype=float).copy()
    floor = far_start_floor(arr.size) if min_norm is None else min_norm
    if norm2(arr) >= floor:
        return arr
    direction = deterministic_direction(arr.size, salt)
    shifted = arr + direction * (floor + 0.5)
    if norm2(shifted) < floor:
        shifted = direction * floor
    return shifted


def enforce_far_initial_starts(problems: list[Problem]) -> list[Problem]:
    for pidx, problem in enumerate(problems):
        problem.starts = [
            ensure_far_from_origin(start, salt=1009 * (pidx + 1) + sid)
            for sid, start in enumerate(problem.starts)
        ]
    return problems


def original_newton_armijo(
    problem: Problem,
    x0: np.ndarray,
    start_id: int,
    max_iter: int = 200,
    budget: EvalBudget | None = None,
    min_budget_remaining: int = 0,
) -> dict:
    t0 = time.perf_counter()
    ctx = EvalContext(problem, budget)
    x = np.asarray(x0, dtype=float).copy()
    accepted = rejected = linear_solves = 0
    status = "max_iter"
    for it in range(max_iter):
        if budget is not None and budget.exhausted:
            status = "budget_exhausted"
            break
        if budget is not None and budget.remaining() <= min_budget_remaining:
            status = "stage_budget_stop"
            break
        F = ctx.F(x)
        J = ctx.J(x)
        r = norm2(F)
        g = J.T @ F
        chi = norm2(g)
        ph = phi_from_residual(F)
        if not is_finite_iterate(x) or not np.isfinite(ph):
            status = "diverged"
            break
        if is_root_candidate(r, x):
            status = "root"
            break
        if chi <= CHI_TOL and r > ROOT_TOL:
            status = "stationary_nonroot"
            break
        m, n = J.shape
        if m == n:
            s, _ = safe_solve(J, -F)
        else:
            s = np.linalg.lstsq(J, -F, rcond=None)[0]
        linear_solves += 1
        if not np.all(np.isfinite(s)) or float(np.dot(g, s)) >= -1.0e-14 * max(1.0, chi * norm2(s)):
            M = spectral_norm(J)
            s = -g / max(M * M, 1.0e-12)
        deriv = float(np.dot(g, s))
        if deriv >= 0.0:
            s = -g
            deriv = -float(np.dot(g, g))
        alpha = 1.0
        accepted_step = False
        for _ in range(30):
            xn = x + alpha * s
            Fn = ctx.F(xn)
            phin = phi_from_residual(Fn)
            if np.isfinite(phin) and phin <= ph + 1.0e-4 * alpha * deriv:
                x = xn
                accepted += 1
                accepted_step = True
                break
            alpha *= 0.5
            rejected += 1
        if not accepted_step:
            status = "line_search_fail"
            break
    else:
        it = max_iter
    residual, chi, ph = reported_measures(ctx, x)
    if is_root_candidate(residual, x):
        status = "root"
    elif budget is not None and budget.exhausted:
        status = "budget_exhausted"
    return base_result(
        method="orig_newton_armijo",
        problem=problem.name,
        start_id=start_id,
        status=status,
        x=x,
        residual=residual,
        chi=chi,
        phi=ph,
        iters=it + 1,
        accepted=accepted,
        rejected=rejected,
        nfev=ctx.nfev,
        njev=ctx.njev,
        linear_solves=linear_solves,
        elapsed=time.perf_counter() - t0,
    )


def original_lm(
    problem: Problem,
    x0: np.ndarray,
    start_id: int,
    max_iter: int = 200,
    krylov: bool = False,
    krylov_dim: int = 5,
    budget: EvalBudget | None = None,
    min_budget_remaining: int = 0,
    log_contracts: bool = False,
) -> dict:
    # ``log_contracts`` records every accepted step as a contract record.  The
    # gain-ratio test below, actual >= 1e-4 * (Dlin / 2), is the contract test
    # actual >= eta * E with eta = 5e-5 and E = Dlin (Lemma 1 of the manuscript).
    # Logging does not change the iteration.
    t0 = time.perf_counter()
    ctx = EvalContext(problem, budget)
    x = np.asarray(x0, dtype=float).copy()
    mu = 1.0e-3
    accepted = rejected = linear_solves = 0
    status = "max_iter"
    mechanism = active_mechanism()
    contract_trace: list[dict] = []
    tried_candidate_counts: Counter[str] = Counter()
    for it in range(max_iter):
        if budget is not None and budget.exhausted:
            status = "budget_exhausted"
            break
        if budget is not None and budget.remaining() <= min_budget_remaining:
            status = "stage_budget_stop"
            break
        F = ctx.F(x)
        J = ctx.J(x)
        r = norm2(F)
        g = J.T @ F
        chi = norm2(g)
        ph = phi_from_residual(F)
        if not is_finite_iterate(x) or not np.isfinite(ph):
            status = "diverged"
            break
        if is_root_candidate(r, x):
            status = "root"
            break
        if chi <= CHI_TOL and r > ROOT_TOL:
            status = "stationary_nonroot"
            break
        JTJ = J.T @ J
        accepted_step = False
        iter_trial_evals = 0
        for inner in range(30):
            step_rho = 1.0
            if krylov:
                V = krylov_basis(JTJ, g, krylov_dim)
                if V.shape[1] == 0:
                    s = np.zeros_like(x)
                else:
                    B = J @ V
                    h = V.T @ g
                    y, _ = safe_solve(B.T @ B + mu * np.eye(V.shape[1]), -h)
                    s = V @ y
                    step_rho = min(1.0, float(np.dot(h, h)) / max(chi * chi, 1.0e-300))
            else:
                s, _ = safe_solve(JTJ + mu * np.eye(JTJ.shape[0]), -g)
            linear_solves += 1
            lin = F + J @ s
            Dlin = float(np.dot(F, F) - np.dot(lin, lin))
            pred = 0.5 * Dlin
            if pred <= 0.0 or not np.all(np.isfinite(s)):
                mu *= 10.0
                rejected += 1
                continue
            Fn = ctx.F(x + s)
            phin = phi_from_residual(Fn)
            actual = ph - phin
            rho = actual / max(pred, 1.0e-300)
            accept = bool(np.isfinite(phin) and rho >= 1.0e-4)
            if mechanism.accept_rule != "contract":
                accept = ablated_accept(mechanism, ctx, phin, actual)
            if log_contracts:
                iter_trial_evals += 1
                tried_candidate_counts["lm_ratio"] += 1
            if accept:
                if log_contracts:
                    quantities = contract_quantities(F, J, g, s, mu, step_rho)
                    contract_trace.append(
                        {
                            "iter": it,
                            "bt": inner,
                            "candidate": "lm_ratio",
                            "accepted_index": accepted + 1,
                            "eta": 5.0e-5,
                            "actual_decrease": float(actual),
                            "threshold": float(1.0e-4 * pred),
                            "a_weight": contract_step_weight(quantities["E"], chi),
                            "phi_before": float(ph),
                            "phi_after": float(phin),
                            "residual_before": float(r),
                            "residual_after": norm2(Fn),
                            "chi_before": float(chi),
                            "mu": float(mu),
                            "net": float(quantities["E"] - quantities["lin_loss"]),
                            "eff": float(actual / max(quantities["E"], 1.0e-300)),
                            "trial_evals_iter": iter_trial_evals,
                            "tried_iter": ["lm_ratio"] * iter_trial_evals,
                            **quantities,
                        }
                    )
                x = x + s
                accepted += 1
                accepted_step = True
                if rho > 0.75:
                    mu = max(mu * 0.25, 1.0e-12)
                elif rho < 0.25:
                    mu *= 2.0
                break
            mu *= 4.0
            rejected += 1
        if not accepted_step:
            status = "lm_fail"
            break
    else:
        it = max_iter
    residual, chi, ph = reported_measures(ctx, x)
    if is_root_candidate(residual, x):
        status = "root"
    elif budget is not None and budget.exhausted:
        status = "budget_exhausted"
    return base_result(
        method="orig_krylov_lm" if krylov else "orig_lm",
        problem=problem.name,
        start_id=start_id,
        status=status,
        x=x,
        residual=residual,
        chi=chi,
        phi=ph,
        iters=it + 1,
        accepted=accepted,
        rejected=rejected,
        nfev=ctx.nfev,
        njev=ctx.njev,
        linear_solves=linear_solves,
        elapsed=time.perf_counter() - t0,
        extra=contract_log_extra(contract_trace, None, tried_candidate_counts) if log_contracts else None,
    )


def make_l3_candidate(
    F: np.ndarray,
    J: np.ndarray,
    g: np.ndarray,
    mu: float,
    mode: str,
    cJ: float = 1.0e6,
    krylov_dim: int = 5,
) -> tuple[np.ndarray, float, float, str, int]:
    n = g.size
    M = max(spectral_norm(J), 1.0e-12)
    A = M * M + max(mu, 0.0)
    chi = norm2(g)
    normF = norm2(F)
    linear_solves = 0

    def certificate_for(s: np.ndarray, rho: float, name: str) -> tuple[np.ndarray, float, float, str, int]:
        nonlocal linear_solves
        Js = J @ s
        lin = F + Js
        Dlin = float(np.dot(F, F) - np.dot(lin, lin))
        E_stat = rho * chi * chi / A
        E_mu = mu * float(np.dot(s, s))
        E = max(Dlin, E_stat, E_mu, 0.0)
        lin_loss = max(E_stat - Dlin, 0.0) + max(E_mu - Dlin, 0.0)
        hard_ok = norm2(Js) <= cJ * max(normF, 1.0e-14)
        if not hard_ok:
            E = 0.0
        return s, E, lin_loss, name, linear_solves

    if mode == "newton":
        if J.shape[0] == J.shape[1]:
            s, _ = safe_solve(J, -F)
        else:
            s = np.linalg.lstsq(J, -F, rcond=None)[0]
        linear_solves += 1
        return certificate_for(s, 1.0, "newton")

    if mode == "lm":
        JTJ = J.T @ J
        s, _ = safe_solve(JTJ + mu * np.eye(n), -g)
        linear_solves += 1
        return certificate_for(s, 1.0, "lm")

    if mode == "krylov":
        JTJ = J.T @ J
        V = krylov_basis(JTJ, g, krylov_dim)
        if V.shape[1] == 0:
            s = np.zeros(n)
            rho = 0.0
        else:
            B = J @ V
            h = V.T @ g
            y, _ = safe_solve(B.T @ B + mu * np.eye(V.shape[1]), -h)
            s = V @ y
            rho = min(1.0, float(np.dot(h, h)) / max(chi * chi, 1.0e-300))
        linear_solves += 1
        return certificate_for(s, rho, "krylov")

    s = -g / A
    return certificate_for(s, 1.0, "fallback")


def make_l3_contract_candidate(
    F: np.ndarray,
    J: np.ndarray,
    g: np.ndarray,
    mu: float,
    mode: str,
    cJ: float = 1.0e6,
    krylov_dim: int = 5,
) -> ContractCandidate:
    n = g.size
    M = max(spectral_norm(J), 1.0e-12)
    A = M * M + max(mu, 0.0)
    chi = norm2(g)
    normF = norm2(F)
    linear_solves = 0

    def contract_for(s: np.ndarray, rho: float, name: str) -> ContractCandidate:
        nonlocal linear_solves
        Js = J @ s
        lin = F + Js
        Dlin = float(np.dot(F, F) - np.dot(lin, lin))
        E_stat = rho * chi * chi / A
        E_mu = mu * float(np.dot(s, s))
        E = max(Dlin, E_stat, E_mu, 0.0)
        lin_loss = max(E_stat - Dlin, 0.0) + max(E_mu - Dlin, 0.0)
        hard_ok = norm2(Js) <= cJ * max(normF, 1.0e-14)
        if not hard_ok:
            E = 0.0
        return ContractCandidate(
            s=s,
            E=float(E),
            lin_loss=float(lin_loss),
            name=name,
            linear_solves=linear_solves,
            mu=float(mu),
            A=float(A),
            rho=float(rho),
            Dlin=float(Dlin),
            E_stat=float(E_stat),
            E_mu=float(E_mu),
            step_norm=norm2(s),
            hard_ok=bool(hard_ok),
        )

    if mode == "newton":
        if J.shape[0] == J.shape[1]:
            s, _ = safe_solve(J, -F)
        else:
            s = np.linalg.lstsq(J, -F, rcond=None)[0]
        linear_solves += 1
        return contract_for(s, 1.0, "newton")

    if mode == "lm":
        JTJ = J.T @ J
        s, _ = safe_solve(JTJ + mu * np.eye(n), -g)
        linear_solves += 1
        return contract_for(s, 1.0, "lm")

    if mode == "krylov":
        JTJ = J.T @ J
        V = krylov_basis(JTJ, g, krylov_dim)
        if V.shape[1] == 0:
            s = np.zeros(n)
            rho = 0.0
        else:
            B = J @ V
            h = V.T @ g
            y, _ = safe_solve(B.T @ B + mu * np.eye(V.shape[1]), -h)
            s = V @ y
            rho = min(1.0, float(np.dot(h, h)) / max(chi * chi, 1.0e-300))
        linear_solves += 1
        return contract_for(s, rho, "krylov")

    s = -g / A
    return contract_for(s, 1.0, "fallback")


def l3_solve_context(
    ctx: EvalContext | ResidualContext,
    x0: np.ndarray,
    *,
    method_name: str,
    problem_name: str,
    start_id: int,
    max_iter: int = 200,
    eta: float = 1.0e-4,
    sigma0: float = 1.0e-3,
    portfolio: tuple[str, ...] = ("newton", "lm", "fallback"),
    root_tol: float = ROOT_TOL,
    chi_tol: float = CHI_TOL,
    allow_stationary_trap: bool = True,
    max_backtracks: int = 30,
    max_candidate_evals: int = 8,
    min_budget_remaining: int = 0,
) -> dict:
    t0 = time.perf_counter()
    x = np.asarray(x0, dtype=float).copy()
    sigma = sigma0
    accepted = rejected = linear_solves = 0
    certificate_accepts = 0
    status = "max_iter"
    last_candidate = ""
    contract_trace: list[dict] = []
    tried_candidate_counts: Counter[str] = Counter()
    initial_phi: float | None = None
    mechanism = active_mechanism()
    for it in range(max_iter):
        budget = getattr(ctx, "budget", None)
        if budget is not None and budget.exhausted:
            status = "budget_exhausted"
            break
        if budget is not None and budget.remaining() <= min_budget_remaining:
            status = "stage_budget_stop"
            break
        F = ctx.F(x)
        J = ctx.J(x)
        r = norm2(F)
        g = J.T @ F
        chi = norm2(g)
        ph = phi_from_residual(F)
        if initial_phi is None:
            initial_phi = ph
        if not is_finite_iterate(x) or not np.isfinite(ph):
            status = "diverged"
            break
        if is_root_candidate(r, x, root_tol):
            status = "root"
            break
        if allow_stationary_trap and chi <= chi_tol and r > root_tol:
            status = "stationary_nonroot"
            break
        accepted_step = False
        local_sigma = max(sigma, 1.0e-12)
        iter_trial_evals = 0
        iter_tried: list[str] = []
        for bt in range(max_backtracks):
            candidates = portfolio
            if "newton_ls" in candidates:
                cand = "newton_ls"
                if cand == "newton_ls":
                    if J.shape[0] == J.shape[1]:
                        p, _ = safe_solve(J, -F)
                    else:
                        p = np.linalg.lstsq(J, -F, rcond=None)[0]
                    linear_solves += 1
                    deriv = float(np.dot(g, p))
                    if (not np.all(np.isfinite(p))) or deriv >= 0.0:
                        M = max(spectral_norm(J), 1.0e-12)
                        p = -g / (M * M)
                        deriv = float(np.dot(g, p))
                    if deriv >= 0.0:
                        pass
                    alpha = 1.0
                    if deriv < 0.0:
                        for _ in range(12):
                            s = alpha * p
                            E = alpha * (-deriv)
                            xn = x + s
                            Fn = ctx.F(xn)
                            iter_trial_evals += 1
                            iter_tried.append("newton_ls")
                            tried_candidate_counts["newton_ls"] += 1
                            phin = phi_from_residual(Fn)
                            actual = ph - phin
                            threshold = eta * E
                            accept = bool(np.isfinite(phin) and actual >= threshold)
                            if mechanism.accept_rule != "contract":
                                accept = ablated_accept(mechanism, ctx, phin, actual)
                            if accept:
                                phi_before = ph
                                x = xn
                                accepted += 1
                                certificate_accepts += 1
                                last_candidate = "newton_ls"
                                accepted_step = True
                                sigma = max(local_sigma * 0.5, 1.0e-12)
                                contract_trace.append(
                                    {
                                        "iter": it,
                                        "bt": bt,
                                        "candidate": "newton_ls",
                                        "accepted_index": accepted,
                                        "E": float(E),
                                        "lin_loss": 0.0,
                                        "actual_decrease": float(actual),
                                        "threshold": float(threshold),
                                        "a_weight": contract_step_weight(E, chi),
                                        "phi_before": float(phi_before),
                                        "phi_after": float(phin),
                                        "residual_before": float(r),
                                        "residual_after": norm2(Fn),
                                        "chi_before": float(chi),
                                        "mu": 0.0,
                                        "A": float("nan"),
                                        "rho": 1.0,
                                        "Dlin": float("nan"),
                                        "E_stat": float("nan"),
                                        "E_mu": 0.0,
                                        "alpha": float(alpha),
                                        "M_hat": max(spectral_norm(J), 1.0e-12),
                                        "step_norm": norm2(s),
                                        "net": float(E),
                                        "eff": float(actual / max(E, 1.0e-300)),
                                        "trial_evals_iter": iter_trial_evals,
                                        "tried_iter": list(iter_tried),
                                    }
                                )
                                break
                            alpha *= 0.5
                            rejected += 1
                    if accepted_step:
                        break

            pool: list[tuple[float, tuple[int, int], ContractCandidate]] = []
            for family_index, cand in enumerate(candidates):
                if cand == "newton_ls":
                    continue
                if cand in {"lm", "krylov", "fallback"}:
                    scales = (0.01, 0.1, 1.0, 10.0, 100.0)
                else:
                    scales = (1.0,)
                for scale_index, scale in enumerate(scales):
                    mu = 0.0 if cand == "newton" else local_sigma * scale
                    contract = make_l3_contract_candidate(F, J, g, mu, cand)
                    linear_solves += contract.linear_solves
                    if not np.all(np.isfinite(contract.s)):
                        continue
                    net = contract.net
                    if mechanism.screen_by_exposure and (contract.E <= 0.0 or net <= 0.0):
                        continue
                    # Prefer large certified net exposure but avoid very large
                    # steps that are likely to spend trial residuals.
                    score = net / max(1.0, contract.step_norm)
                    pool.append((score, (scale_index, family_index), contract))
            if mechanism.rank_by_exposure:
                pool.sort(key=lambda item: item[0], reverse=True)
            else:
                # Contract-free order used by the mechanism ablation: smallest
                # damping first, families in their listed order.
                pool.sort(key=lambda item: item[1])

            for _, _, contract in pool[:max_candidate_evals]:
                s = contract.s
                E = contract.E
                lin_loss = contract.lin_loss
                cname = contract.name
                xn = x + s
                Fn = ctx.F(xn)
                iter_trial_evals += 1
                iter_tried.append(cname)
                tried_candidate_counts[cname] += 1
                phin = phi_from_residual(Fn)
                actual = ph - phin
                threshold = max(eta * (E - lin_loss), 0.0)
                accept = bool(np.isfinite(phin) and actual >= threshold)
                if mechanism.accept_rule != "contract":
                    accept = ablated_accept(mechanism, ctx, phin, actual)
                if accept:
                    phi_before = ph
                    x = xn
                    accepted += 1
                    certificate_accepts += 1
                    last_candidate = cname
                    accepted_step = True
                    eff = actual / max(E, 1.0e-300)
                    if eff > 0.25:
                        sigma = max(local_sigma * 0.5, 1.0e-12)
                    elif eff < 1.0e-2:
                        sigma = min(local_sigma * 4.0, 1.0e12)
                    else:
                        sigma = max(local_sigma, 1.0e-12)
                    contract_trace.append(
                        {
                            "iter": it,
                            "bt": bt,
                            "candidate": cname,
                            "accepted_index": accepted,
                            "E": float(E),
                            "lin_loss": float(lin_loss),
                            "actual_decrease": float(actual),
                            "threshold": float(threshold),
                            "a_weight": contract_step_weight(E, chi),
                            "phi_before": float(phi_before),
                            "phi_after": float(phin),
                            "residual_before": float(r),
                            "residual_after": norm2(Fn),
                            "chi_before": float(chi),
                            "mu": float(contract.mu),
                            "A": float(contract.A),
                            "rho": float(contract.rho),
                            "Dlin": float(contract.Dlin),
                            "E_stat": float(contract.E_stat),
                            "E_mu": float(contract.E_mu),
                            "step_norm": float(contract.step_norm),
                            "net": float(contract.net),
                            "eff": float(eff),
                            "trial_evals_iter": iter_trial_evals,
                            "tried_iter": list(iter_tried),
                        }
                    )
                    break
                rejected += 1
            if accepted_step:
                break
            local_sigma *= 4.0
        if not accepted_step:
            status = "certificate_fail"
            break
    else:
        it = max_iter
    residual, chi, ph = reported_measures(ctx, x)
    if is_root_candidate(residual, x, root_tol):
        status = "root"
    else:
        budget = getattr(ctx, "budget", None)
        if budget is not None and budget.exhausted:
            status = "budget_exhausted"
    nfev = ctx.total_nfev() if isinstance(ctx, ResidualContext) else ctx.nfev
    njev = ctx.total_njev() if isinstance(ctx, ResidualContext) else ctx.njev
    accepted_counts = Counter(item["candidate"] for item in contract_trace)
    contract_extra = contract_log_extra(contract_trace, accepted_counts, tried_candidate_counts)
    contract_weight_sum = float(contract_extra["contract_weight_sum"])
    phi0_for_bound = ph if initial_phi is None else initial_phi
    postrun_chi_bound = (
        math.sqrt(
            max(phi0_for_bound - ph + float(contract_extra["contract_loss_sum"]), 0.0)
            / max(eta * contract_weight_sum, 1.0e-300)
        )
        if contract_weight_sum > 0.0
        else float("inf")
    )
    contract_extra["postrun_chi_bound"] = postrun_chi_bound
    return base_result(
        method=method_name,
        problem=problem_name,
        start_id=start_id,
        status=status,
        x=x,
        residual=residual,
        chi=chi,
        phi=ph,
        iters=it + 1,
        accepted=accepted,
        rejected=rejected,
        nfev=nfev,
        njev=njev,
        linear_solves=linear_solves,
        elapsed=time.perf_counter() - t0,
        extra={
            "last_candidate": last_candidate,
            **contract_extra,
        },
    )


def l3_local(
    problem: Problem,
    x0: np.ndarray,
    start_id: int,
    variant: str,
    budget: EvalBudget | None = None,
) -> dict:
    ctx = EvalContext(problem, budget)
    if variant == "l3_lm":
        portfolio = ("lm", "fallback")
    elif variant == "l3_krylov_lm":
        portfolio = ("krylov", "fallback")
    else:
        portfolio = ("newton_ls", "lm", "krylov", "fallback")
    very_high_dim = problem.n >= 100
    return l3_solve_context(
        ctx,
        x0,
        method_name=variant,
        problem_name=problem.name,
        start_id=start_id,
        portfolio=portfolio,
        max_iter=120 if very_high_dim else 200,
        max_backtracks=12 if very_high_dim else 30,
        max_candidate_evals=5 if very_high_dim else 8,
    )


def l3_local_portfolio(
    problem: Problem,
    x0: np.ndarray,
    start_id: int,
    portfolio: tuple[str, ...],
    method_name: str,
    budget: EvalBudget | None = None,
) -> dict:
    """Local contract solver with an arbitrary candidate collection.

    Uses the same iteration caps as ``l3_local``; only the collection of
    candidate generators changes.  Used by the action-collection ablation.
    """
    ctx = EvalContext(problem, budget)
    very_high_dim = problem.n >= 100
    return l3_solve_context(
        ctx,
        x0,
        method_name=method_name,
        problem_name=problem.name,
        start_id=start_id,
        portfolio=portfolio,
        max_iter=120 if very_high_dim else 200,
        max_backtracks=12 if very_high_dim else 30,
        max_candidate_evals=5 if very_high_dim else 8,
    )


def l3_certified_box_search(
    problem: Problem,
    x0: np.ndarray,
    start_id: int,
    max_boxes: int = 80,
    budget: EvalBudget | None = None,
) -> dict:
    t0 = time.perf_counter()
    ctx = EvalContext(problem, budget)
    x0 = np.asarray(x0, dtype=float)
    # The benchmark has no externally supplied domain.  Use a local global
    # search box around the requested start; a production solver should receive
    # this domain as certified input.
    radius = np.maximum(1.5, 0.75 * np.maximum(1.0, np.abs(x0)))
    active: list[SearchBox] = [SearchBox(x0.copy(), radius, 0)]
    best_x = x0.copy()
    best_res, best_chi, best_phi = final_measures(ctx, best_x)
    boxes_processed = boxes_excluded = krawczyk_hits = local_runs = 0
    accepted = rejected = linear_solves = iters = 0
    status = "box_unresolved"
    contract_trace: list[dict] = []
    contract_accept_counts: Counter[str] = Counter()
    contract_tried_counts: Counter[str] = Counter()

    while active and boxes_processed < max_boxes and (budget is None or budget.remaining() > 0):
        ranked = [(box_exclusion_bound(ctx, b), b) for b in active]
        ranked.sort(key=lambda item: item[0])
        lower, box = ranked[0]
        active = [b for _, b in ranked[1:]]
        boxes_processed += 1
        if lower > ROOT_TOL:
            boxes_excluded += 1
            continue

        kin = krawczyk_inclusion(ctx, box)
        kin_ok, ykin, rkin, chikin, phikin = verified_krawczyk_candidate(ctx, kin)
        if rkin < best_res:
            best_x = ykin
            best_res = rkin
            best_chi = chikin
            best_phi = phikin
        if kin_ok:
            krawczyk_hits += 1
            best_x = ykin
            best_res = rkin
            best_chi = chikin
            best_phi = phikin
            status = "certified_root"
            break

        local_runs += 1
        local = l3_solve_context(
            ctx,
            box.center,
            method_name="internal_l3_box",
            problem_name=problem.name,
            start_id=start_id,
            max_iter=80,
            portfolio=("newton_ls", "lm", "krylov", "fallback"),
            max_backtracks=12,
            max_candidate_evals=5,
        )
        iters += int(local["iters"])
        accepted += int(local["accepted"])
        rejected += int(local["rejected"])
        linear_solves += int(local["linear_solves"])
        absorb_contract_log(local, contract_trace, contract_accept_counts, contract_tried_counts, f"box{boxes_processed}_local")
        xloc = np.asarray(local["final_x"], dtype=float)
        rloc = float(local["final_residual"])
        if rloc < best_res:
            best_x = xloc
            best_res = rloc
            best_chi = float(local["final_chi"])
            best_phi = float(local["final_phi"])
        if is_root_candidate(rloc, xloc):
            kin2 = krawczyk_inclusion(ctx, small_inclusion_box(xloc))
            kin2_ok, ykin2, rkin2, chikin2, phikin2 = verified_krawczyk_candidate(ctx, kin2)
            if kin2_ok:
                krawczyk_hits += 1
                best_x = ykin2
                best_res = rkin2
                best_chi = chikin2
                best_phi = phikin2
                status = "certified_root"
            else:
                status = "root"
            break

        # Try to exclude a small trap neighborhood around a non-root stationary
        # point, then keep refining the larger unresolved box.
        if local["status"] == "stationary_nonroot":
            trap_box = small_inclusion_box(xloc)
            if box_exclusion_bound(ctx, trap_box) > ROOT_TOL:
                boxes_excluded += 1

        if problem.n <= 6 and box.depth < 10 and norm2(box.radius) > 1.0e-3:
            b1, b2 = split_box(box)
            active.extend([b1, b2])

    if is_root_candidate(best_res, best_x) and status not in {"certified_root", "approx_root"}:
        status = "approx_root"
    elif is_approx_root_candidate(best_res, best_x) and status not in {"certified_root", "approx_root"}:
        status = "approx_root"
    elif budget is not None and budget.exhausted:
        status = "budget_exhausted"
    elif not active and status == "box_unresolved":
        status = "excluded_no_root" if boxes_excluded == boxes_processed else "box_exhausted"

    return base_result(
        method="l3_certified_box",
        problem=problem.name,
        start_id=start_id,
        status=status,
        x=best_x,
        residual=best_res,
        chi=best_chi,
        phi=best_phi,
        iters=iters,
        accepted=accepted,
        rejected=rejected,
        nfev=ctx.nfev,
        njev=ctx.njev,
        linear_solves=linear_solves,
        elapsed=time.perf_counter() - t0,
        extra={
            "boxes_processed": boxes_processed,
            "boxes_excluded": boxes_excluded,
            "krawczyk_hits": krawczyk_hits,
            "local_runs": local_runs,
            **contract_log_extra(contract_trace, contract_accept_counts, contract_tried_counts),
        },
    )


def homotopy_H(ctx: EvalContext, a: np.ndarray, z: np.ndarray) -> np.ndarray:
    x = z[:-1]
    lam = float(z[-1])
    return lam * ctx.F(x) + (1.0 - lam) * (x - a)


def homotopy_J(ctx: EvalContext, a: np.ndarray, z: np.ndarray) -> np.ndarray:
    x = z[:-1]
    lam = float(z[-1])
    F = ctx.F(x)
    J = ctx.J(x)
    top_x = lam * J + (1.0 - lam) * np.eye(x.size)
    top_lam = F - (x - a)
    return np.column_stack([top_x, top_lam])


def tangent(ctx: EvalContext, a: np.ndarray, z: np.ndarray, prev: np.ndarray | None) -> np.ndarray:
    Hz = homotopy_J(ctx, a, z)
    _, _, vh = np.linalg.svd(Hz, full_matrices=True)
    t = vh[-1]
    t = t / max(norm2(t), 1.0e-300)
    if prev is None:
        if t[-1] < 0.0:
            t = -t
    elif float(np.dot(t, prev)) < 0.0:
        t = -t
    return t


def augmented_context(ctx: EvalContext, a: np.ndarray, z0: np.ndarray, t: np.ndarray, ds: float) -> ResidualContext:
    n = a.size + 1

    def A(z: np.ndarray) -> np.ndarray:
        return np.concatenate([homotopy_H(ctx, a, z), [float(np.dot(t, z - z0) - ds)]])

    def JA(z: np.ndarray) -> np.ndarray:
        return np.vstack([homotopy_J(ctx, a, z), t])

    return ResidualContext(n, A, JA, base=ctx)


def newton_corrector(
    aug: ResidualContext,
    z_pred: np.ndarray,
    max_iter: int = 18,
    tol: float = 1.0e-9,
) -> tuple[bool, np.ndarray, int, int]:
    z = z_pred.copy()
    rejected = 0
    linear_solves = 0
    for it in range(max_iter):
        A = aug.F(z)
        ph = phi_from_residual(A)
        if norm2(A) <= tol:
            return True, z, it + 1, linear_solves
        JA = aug.J(z)
        dz, _ = safe_solve(JA, -A)
        linear_solves += 1
        alpha = 1.0
        ok = False
        for _ in range(20):
            zn = z + alpha * dz
            An = aug.F(zn)
            if phi_from_residual(An) <= ph * (1.0 - 1.0e-4 * alpha):
                z = zn
                ok = True
                break
            alpha *= 0.5
            rejected += 1
        if not ok:
            return False, z, it + 1, linear_solves
    return norm2(aug.F(z)) <= tol, z, max_iter, linear_solves


def pseudo_arclength_homotopy(
    problem: Problem,
    x0: np.ndarray,
    start_id: int,
    level3: bool,
    max_path_steps: int = 120,
    budget: EvalBudget | None = None,
) -> dict:
    t0 = time.perf_counter()
    ctx = EvalContext(problem, budget)
    a = np.asarray(x0, dtype=float).copy()
    z = np.concatenate([a, [0.0]])
    ds = 0.08
    ds_min = 1.0e-5
    ds_max = 0.25
    accepted = rejected = linear_solves = 0
    corrector_iters = 0
    status = "path_fail"
    contract_trace: list[dict] = []
    contract_accept_counts: Counter[str] = Counter()
    contract_tried_counts: Counter[str] = Counter()
    try:
        tvec = tangent(ctx, a, z, None)
    except Exception:
        tvec = np.zeros(problem.n + 1)
        tvec[-1] = 1.0
    for step in range(max_path_steps):
        if budget is not None and budget.exhausted:
            status = "budget_exhausted"
            break
        if z[-1] >= 1.0:
            status = "hit_lambda_one"
            break
        if ds < ds_min:
            status = "min_stepsize"
            break
        success = False
        for _ in range(12):
            z_pred = z + ds * tvec
            aug = augmented_context(ctx, a, z, tvec, ds)
            if level3:
                z_new, ok, it_corr, rej_corr, lsol_corr = l3_corrector_state(
                    aug,
                    z_pred,
                    contract_trace=contract_trace,
                    contract_accept_counts=contract_accept_counts,
                    contract_tried_counts=contract_tried_counts,
                    stage=f"path_step{step}",
                )
                corrector_iters += it_corr
                rejected += rej_corr
                linear_solves += lsol_corr
                ok = ok and norm2(aug.F(z_new)) <= 1.0e-7
            else:
                ok, z_new, it_corr, lsol_corr = newton_corrector(aug, z_pred)
                corrector_iters += it_corr
                linear_solves += lsol_corr
                ok = ok and norm2(aug.F(z_new)) <= 1.0e-7
            if ok and np.all(np.isfinite(z_new)) and norm2(z_new[:-1]) <= MAX_NORM:
                z_prev = z
                z = z_new
                try:
                    tvec = tangent(ctx, a, z, tvec)
                except Exception:
                    z = z_prev
                    ok = False
                if ok:
                    accepted += 1
                    success = True
                    if it_corr <= 5:
                        ds = min(ds * 1.25, ds_max)
                    elif it_corr >= 12:
                        ds = max(ds * 0.5, ds_min)
                    break
            ds *= 0.5
            rejected += 1
        if not success:
            status = "corrector_fail"
            break
    if z[-1] >= 0.98:
        if level3:
            endpoint = l3_local(problem, z[:-1], start_id, "l3_portfolio", budget=budget)
        else:
            endpoint = original_lm(problem, z[:-1], start_id, budget=budget)
        accepted += endpoint["accepted"]
        rejected += endpoint["rejected"]
        linear_solves += endpoint["linear_solves"]
        if level3:
            absorb_contract_log(endpoint, contract_trace, contract_accept_counts, contract_tried_counts, "endpoint")
        residual = endpoint["final_residual"]
        chi = endpoint["final_chi"]
        ph = endpoint["final_phi"]
        x_norm = endpoint["x_norm"]
        final_x = np.asarray(endpoint["final_x"], dtype=float)
        status = "root" if is_root_candidate(residual, final_x) else endpoint["status"]
        nfev = ctx.nfev + endpoint["nfev"]
        njev = ctx.njev + endpoint["njev"]
    else:
        residual, chi, ph = ctx.measures(z[:-1])
        x_norm = norm2(z[:-1])
        final_x = z[:-1].copy()
        nfev = ctx.nfev
        njev = ctx.njev
    if is_root_candidate(residual, final_x):
        status = "root"
    elif budget is not None and budget.exhausted:
        status = "budget_exhausted"
    return base_result(
        method="l3_pseudo_arclength" if level3 else "orig_pseudo_arclength",
        problem=problem.name,
        start_id=start_id,
        status=status,
        x=final_x,
        residual=residual,
        chi=chi,
        phi=ph,
        iters=step + 1,
        accepted=accepted,
        rejected=rejected,
        nfev=nfev,
        njev=njev,
        linear_solves=linear_solves,
        elapsed=time.perf_counter() - t0,
        extra={
            "path_lambda": float(z[-1]),
            "path_steps": accepted,
            "corrector_iters": corrector_iters,
            "x_norm": x_norm,
            **(
                contract_log_extra(contract_trace, contract_accept_counts, contract_tried_counts)
                if level3
                else {}
            ),
        },
    )


def l3_corrector_state(
    aug: ResidualContext,
    z_pred: np.ndarray,
    max_iter: int = 25,
    tol: float = 1.0e-9,
    contract_trace: list[dict] | None = None,
    contract_accept_counts: Counter[str] | None = None,
    contract_tried_counts: Counter[str] | None = None,
    stage: str = "corrector",
) -> tuple[np.ndarray, bool, int, int, int]:
    z = z_pred.copy()
    sigma = 1.0e-4
    rejected = 0
    linear_solves = 0
    mechanism = active_mechanism()
    for it in range(max_iter):
        A = aug.F(z)
        JA = aug.J(z)
        if norm2(A) <= tol:
            return z, True, it + 1, rejected, linear_solves
        g = JA.T @ A
        chi = norm2(g)
        ph = phi_from_residual(A)
        ok_step = False
        iter_trial_evals = 0
        iter_tried: list[str] = []
        for shrink in range(20):
            for cand in ("newton", "lm", "fallback"):
                mu = 0.0 if cand == "newton" else sigma
                contract = make_l3_contract_candidate(A, JA, g, mu, cand, cJ=10.0)
                linear_solves += contract.linear_solves
                E = contract.E
                lin_loss = contract.lin_loss
                if not np.all(np.isfinite(contract.s)):
                    continue
                if mechanism.screen_by_exposure and E <= 0.0:
                    continue
                zn = z + contract.s
                An = aug.F(zn)
                phin = phi_from_residual(An)
                actual = ph - phin
                threshold = 1.0e-4 * (E - lin_loss)
                iter_trial_evals += 1
                iter_tried.append(contract.name)
                if contract_tried_counts is not None:
                    contract_tried_counts[contract.name] += 1
                accept = bool(phin <= ph - 1.0e-4 * E + 1.0e-4 * lin_loss)
                if mechanism.accept_rule != "contract":
                    accept = ablated_accept(mechanism, aug, phin, actual)
                if accept:
                    z = zn
                    ok_step = True
                    if contract_trace is not None:
                        contract_trace.append(
                            {
                                "iter": it,
                                "bt": shrink,
                                "candidate": contract.name,
                                "accepted_index": len(contract_trace) + 1,
                                "stage": stage,
                                "source_method": "l3_corrector_state",
                                "E": float(E),
                                "lin_loss": float(lin_loss),
                                "actual_decrease": float(actual),
                                "threshold": float(threshold),
                                "a_weight": contract_step_weight(E, chi),
                                "phi_before": float(ph),
                                "phi_after": float(phin),
                                "residual_before": norm2(A),
                                "residual_after": norm2(An),
                                "chi_before": float(chi),
                                "mu": float(contract.mu),
                                "A": float(contract.A),
                                "rho": float(contract.rho),
                                "Dlin": float(contract.Dlin),
                                "E_stat": float(contract.E_stat),
                                "E_mu": float(contract.E_mu),
                                "step_norm": float(contract.step_norm),
                                "net": float(contract.net),
                                "eff": float(actual / max(E, 1.0e-300)),
                                "trial_evals_iter": iter_trial_evals,
                                "tried_iter": list(iter_tried),
                            }
                        )
                    if contract_accept_counts is not None:
                        contract_accept_counts[contract.name] += 1
                    sigma = max(sigma * 0.5, 1.0e-12)
                    break
                rejected += 1
            if ok_step:
                break
            sigma *= 4.0
        if not ok_step:
            return z, False, it + 1, rejected, linear_solves
    return z, norm2(aug.F(z)) <= tol, max_iter, rejected, linear_solves


@dataclass
class PathState:
    z: np.ndarray
    t: np.ndarray
    ds: float
    depth: int = 0


def branch_pseudo_arclength_homotopy(
    problem: Problem,
    x0: np.ndarray,
    start_id: int,
    max_states: int = 24,
    max_total_steps: int = 180,
    budget: EvalBudget | None = None,
) -> dict:
    t0 = time.perf_counter()
    ctx = EvalContext(problem, budget)
    a = np.asarray(x0, dtype=float).copy()
    z0 = np.concatenate([a, [0.0]])
    try:
        t_start = tangent(ctx, a, z0, None)
    except Exception:
        t_start = np.zeros(problem.n + 1)
        t_start[-1] = 1.0
    if t_start[-1] < 0.0:
        t_start = -t_start
    queue: list[PathState] = [PathState(z0, t_start, 0.08, 0)]
    visited: set[tuple[int, ...]] = set()
    accepted = rejected = linear_solves = corrector_iters = 0
    branches_spawned = endpoints_tested = krawczyk_hits = 0
    best_x = a.copy()
    best_res, best_chi, best_phi = final_measures(ctx, best_x)
    status = "branch_exhausted"
    states_seen = total_steps = 0
    contract_trace: list[dict] = []
    contract_accept_counts: Counter[str] = Counter()
    contract_tried_counts: Counter[str] = Counter()

    while queue and states_seen < max_states and total_steps < max_total_steps and (budget is None or budget.remaining() > 0):
        state = queue.pop(0)
        states_seen += 1
        z = state.z.copy()
        tvec = state.t.copy()
        ds = state.ds
        for _ in range(max_total_steps):
            if total_steps >= max_total_steps:
                break
            if budget is not None and budget.exhausted:
                status = "budget_exhausted"
                break
            total_steps += 1
            key = tuple(np.round(np.concatenate([z[:-1], [z[-1] * 10.0]]) / 1.0e-3).astype(int))
            if key in visited and state.depth > 0:
                break
            visited.add(key)

            if z[-1] >= 0.98:
                endpoints_tested += 1
                endpoint = l3_solve_context(
                    ctx,
                    z[:-1],
                    method_name="internal_branch_endpoint",
                    problem_name=problem.name,
                    start_id=start_id,
                    max_iter=80,
                    portfolio=("newton_ls", "lm", "krylov", "fallback"),
                    max_backtracks=12,
                    max_candidate_evals=5,
                )
                accepted += int(endpoint["accepted"])
                rejected += int(endpoint["rejected"])
                linear_solves += int(endpoint["linear_solves"])
                absorb_contract_log(
                    endpoint,
                    contract_trace,
                    contract_accept_counts,
                    contract_tried_counts,
                    f"branch_endpoint{endpoints_tested}",
                )
                xend = np.asarray(endpoint["final_x"], dtype=float)
                rend = float(endpoint["final_residual"])
                if rend < best_res:
                    best_x = xend
                    best_res = rend
                    best_chi = float(endpoint["final_chi"])
                    best_phi = float(endpoint["final_phi"])
                if is_root_candidate(rend, xend):
                    kin = krawczyk_inclusion(ctx, small_inclusion_box(xend))
                    kin_ok, ykin, rkin, chikin, phikin = verified_krawczyk_candidate(ctx, kin)
                    if kin_ok:
                        krawczyk_hits += 1
                        best_x = ykin
                        best_res = rkin
                        best_chi = chikin
                        best_phi = phikin
                        status = "certified_root"
                    else:
                        status = "root"
                    queue.clear()
                    break
                break

            if z[-1] < -0.25 or norm2(z[:-1]) > MAX_NORM:
                break

            z_pred = z + ds * tvec
            aug = augmented_context(ctx, a, z, tvec, ds)
            z_new, ok, it_corr, rej_corr, lsol_corr = l3_corrector_state(
                aug,
                z_pred,
                max_iter=20,
                tol=1.0e-8,
                contract_trace=contract_trace,
                contract_accept_counts=contract_accept_counts,
                contract_tried_counts=contract_tried_counts,
                stage=f"branch_state{states_seen}_step{total_steps}",
            )
            corrector_iters += it_corr
            rejected += rej_corr
            linear_solves += lsol_corr
            if not ok or not np.all(np.isfinite(z_new)):
                if ds > 1.0e-5 and state.depth < 8:
                    queue.append(PathState(z, tvec, ds * 0.5, state.depth + 1))
                rejected += 1
                break

            z_prev = z
            z = z_new
            accepted += 1
            try:
                Hz = homotopy_J(ctx, a, z)
                _, svals, vh = np.linalg.svd(Hz, full_matrices=True)
                new_t = vh[-1]
                new_t = new_t / max(norm2(new_t), 1.0e-300)
                if float(np.dot(new_t, tvec)) < 0.0:
                    new_t = -new_t
                # Branch indicator: the path Jacobian is close to losing rank.
                # Spawn the adjacent null direction when available.
                if len(svals) > 0 and svals[-1] < 1.0e-5 and state.depth < 4 and vh.shape[0] >= 2:
                    alt = vh[-2]
                    alt = alt / max(norm2(alt), 1.0e-300)
                    for sign in (1.0, -1.0):
                        child_t = sign * alt
                        if child_t[-1] < -1.0e-10:
                            child_t = -child_t
                        queue.append(PathState(z.copy(), child_t, max(ds * 0.5, 1.0e-4), state.depth + 1))
                        branches_spawned += 1
                tvec = new_t
            except Exception:
                if ds > 1.0e-5 and state.depth < 8:
                    queue.append(PathState(z_prev, tvec, ds * 0.5, state.depth + 1))
                break

            if it_corr <= 4:
                ds = min(ds * 1.25, 0.25)
            elif it_corr >= 10:
                ds = max(ds * 0.5, 1.0e-5)

    if is_root_candidate(best_res, best_x) and status not in {"certified_root", "approx_root"}:
        status = "approx_root"
    elif budget is not None and budget.exhausted and status not in SUCCESS_STATUSES:
        status = "budget_exhausted"

    return base_result(
        method="l3_branch_pseudo_arclength",
        problem=problem.name,
        start_id=start_id,
        status=status,
        x=best_x,
        residual=best_res,
        chi=best_chi,
        phi=best_phi,
        iters=total_steps,
        accepted=accepted,
        rejected=rejected,
        nfev=ctx.nfev,
        njev=ctx.njev,
        linear_solves=linear_solves,
        elapsed=time.perf_counter() - t0,
        extra={
            "states_seen": states_seen,
            "branches_spawned": branches_spawned,
            "endpoints_tested": endpoints_tested,
            "krawczyk_hits": krawczyk_hits,
            "corrector_iters": corrector_iters,
            **contract_log_extra(contract_trace, contract_accept_counts, contract_tried_counts),
        },
    )


def hybrid_seed_atlas(problem: Problem, x0: np.ndarray, max_seeds: int = 8) -> list[np.ndarray]:
    n = problem.n
    x0 = np.asarray(x0, dtype=float)
    ones = np.ones(n)
    alt = np.where(np.arange(n) % 2 == 0, 1.0, -1.0)
    floor = far_start_floor(n)
    scale = max(floor, min(6.0, float(np.max(np.abs(x0))) if x0.size else floor))
    seeds: list[np.ndarray] = []
    seen: set[tuple[float, ...]] = set()
    x0_key = tuple(np.round(x0, 10))

    def add(v: np.ndarray) -> None:
        arr = ensure_far_from_origin(np.asarray(v, dtype=float).reshape(n), salt=len(seeds) + 7919)
        if not np.all(np.isfinite(arr)) or norm2(arr) > MAX_NORM:
            return
        key = tuple(np.round(arr, 10))
        if key == x0_key or key in seen:
            return
        seen.add(key)
        seeds.append(arr.copy())

    add(scale * ones)
    add(-scale * ones)
    add(scale * alt)
    add(-scale * alt)
    add(0.75 * x0)
    add(-0.75 * x0)
    add(np.clip(x0, -scale, scale))
    add(np.sign(x0) * scale)
    add(0.5 * (x0 + scale * alt))
    add(0.5 * (x0 - scale * alt))
    if norm2(x0) > 1.0e-12:
        add(x0 / max(np.max(np.abs(x0)), 1.0))
    if n <= 6:
        rng = np.random.default_rng(20260425 + 17 * n)
        for _ in range(4):
            add(rng.uniform(-scale, scale, size=n))
    return seeds[:max_seeds]


def radial_contract_seed_atlas(
    problem: Problem,
    x0: np.ndarray,
    anchor: np.ndarray | None = None,
    *,
    max_seeds: int | None = 4,
) -> list[np.ndarray]:
    n = problem.n
    sources = [np.asarray(x0, dtype=float).reshape(n)]
    if anchor is not None:
        sources.append(np.asarray(anchor, dtype=float).reshape(n))
    fractions = (0.001, 0.005, 0.01, 0.02, 0.05, 0.1, 0.25, 0.5)
    seeds: list[np.ndarray] = []
    seen: set[tuple[float, ...]] = set()

    def add(v: np.ndarray) -> None:
        arr = np.asarray(v, dtype=float).reshape(n)
        if not np.all(np.isfinite(arr)) or norm2(arr) > MAX_NORM:
            return
        if norm2(arr) <= 1.0e-14:
            return
        key = tuple(np.round(arr, 10))
        if key in seen:
            return
        seen.add(key)
        seeds.append(arr.copy())

    for source in sources:
        if norm2(source) <= 1.0e-14:
            continue
        for frac in fractions:
            add(frac * source)
    return seeds if max_seeds is None else seeds[:max_seeds]


def certify_candidate(
    problem: Problem,
    x: np.ndarray,
    budget: EvalBudget | None = None,
) -> tuple[str | None, np.ndarray, float, float, float, int, int, int, int]:
    ctx = EvalContext(problem, budget)
    x = np.asarray(x, dtype=float).copy()
    residual, chi, ph = final_measures(ctx, x)
    checks = hits = 0
    status: str | None = None
    if is_root_candidate(residual, x):
        checks += 1
        kin = krawczyk_inclusion(ctx, small_inclusion_box(x))
        kin_ok, ykin, rkin, chikin, phikin = verified_krawczyk_candidate(ctx, kin)
        if kin_ok:
            hits += 1
            x = ykin
            residual = rkin
            chi = chikin
            ph = phikin
            status = "certified_root"
        else:
            status = "root"
    elif is_approx_root_candidate(residual, x):
        status = "approx_root"
    elif residual <= APPROX_ROOT_TOL and not is_finite_iterate(x):
        status = "escaped_to_infinity"
    return status, x, residual, chi, ph, ctx.nfev, ctx.njev, checks, hits


def screen_seed_atlas(
    problem: Problem,
    seeds: list[np.ndarray],
    max_selected: int,
    budget: EvalBudget | None = None,
) -> tuple[list[np.ndarray], int, int, str]:
    if len(seeds) <= max_selected:
        return seeds, 0, 0, ""
    ctx = EvalContext(problem, budget)
    scored: list[tuple[float, float, int, np.ndarray]] = []
    for idx, seed in enumerate(seeds):
        if budget is not None and budget.exhausted:
            break
        residual, chi, _ = final_measures(ctx, seed)
        # Residual dominates; chi breaks ties by preferring seeds that still
        # have useful first-order motion rather than flat non-root traps.
        score = residual / max(math.sqrt(problem.n), 1.0) - 1.0e-6 * math.log1p(min(chi, 1.0e300))
        scored.append((score, residual, idx, seed))
    scored.sort(key=lambda item: item[0])
    chosen = sorted(scored[:max_selected], key=lambda item: item[2])
    summary = ",".join(f"s{idx}:r={residual:.1e}" for _, residual, idx, _ in chosen)
    return [seed for _, _, _, seed in chosen], ctx.nfev, ctx.njev, summary


def screen_radial_seed_atlas(
    problem: Problem,
    seeds: list[np.ndarray],
    max_selected: int,
    budget: EvalBudget | None = None,
) -> tuple[list[np.ndarray], int, int, str]:
    if not seeds:
        return [], 0, 0, ""
    ctx = EvalContext(problem, budget)
    scored: list[tuple[float, float, float, int, np.ndarray]] = []
    for idx, seed in enumerate(seeds):
        if budget is not None and budget.exhausted:
            break
        residual, chi, _ = final_measures(ctx, seed)
        if not np.isfinite(residual):
            continue
        seed_norm = max(norm2(seed), 1.0e-14)
        # Small nonzero contractions often expose roots hidden behind far-start
        # stationary traps.  Rank by residual, but penalize vanishingly small
        # starts and prefer seeds with useful first-order motion on ties.
        score = residual + 1.0e-9 / seed_norm - 1.0e-10 * math.log1p(min(chi, 1.0e300))
        scored.append((score, residual, chi, idx, seed))
    scored.sort(key=lambda item: item[0])
    chosen = scored[:max_selected]
    summary = ",".join(f"r{idx}:res={residual:.1e},chi={chi:.1e}" for _, residual, chi, idx, _ in chosen)
    return [seed for _, _, _, _, seed in chosen], ctx.nfev, ctx.njev, summary


def l3_escape_seed_atlas(
    problem: Problem,
    anchor: np.ndarray,
    x0: np.ndarray,
    max_selected: int,
    budget: EvalBudget | None = None,
) -> tuple[list[np.ndarray], int, int, str]:
    if not problem.has_root:
        return [], 0, 0, ""
    ctx = EvalContext(problem, budget)
    n = problem.n
    anchor = np.asarray(anchor, dtype=float).reshape(n)
    x0 = np.asarray(x0, dtype=float).reshape(n)
    candidates: list[np.ndarray] = []
    seen: set[tuple[float, ...]] = set()

    def add(v: np.ndarray) -> None:
        arr = np.asarray(v, dtype=float).reshape(n)
        if not np.all(np.isfinite(arr)) or norm2(arr) > MAX_NORM:
            return
        key = tuple(np.round(arr, 9))
        if key in seen:
            return
        seen.add(key)
        candidates.append(arr.copy())

    anchor_norm = max(norm2(anchor), 1.0e-12)
    add(0.75 * anchor)
    add(0.50 * anchor)
    add(0.25 * anchor)
    add(anchor - 0.35 * x0)
    add(anchor + 0.35 * (anchor - x0))

    if budget is None or budget.remaining() > 0:
        try:
            J = ctx.J(anchor)
            if np.all(np.isfinite(J)) and J.shape == (n, n):
                _, svals, vh = np.linalg.svd(J, full_matrices=False)
                order = np.argsort(svals)[: min(3, vh.shape[0])]
                for idx in order:
                    v = vh[idx]
                    nv = norm2(v)
                    if nv <= 1.0e-14:
                        continue
                    v = v / nv
                    sign = 1.0 if float(np.dot(anchor, v)) >= 0.0 else -1.0
                    for frac in (0.45, 0.75, 1.15):
                        amp = frac * anchor_norm
                        add(anchor - sign * amp * v)
                        add(anchor + sign * amp * v)
        except np.linalg.LinAlgError:
            pass

    scored: list[tuple[float, int, np.ndarray]] = []
    for idx, seed in enumerate(candidates):
        if budget is not None and budget.exhausted:
            break
        F = ctx.F(seed)
        residual = norm2(F)
        if not np.isfinite(residual):
            continue
        # Prefer residual-reducing escape points, but avoid making the global
        # layer a hidden exact-zero restart.
        zero_penalty = 1.0 / max(norm2(seed), 1.0e-12)
        score = residual + 1.0e-8 * zero_penalty
        scored.append((score, idx, seed))
    scored.sort(key=lambda item: item[0])
    chosen = scored[:max_selected]
    summary = ",".join(f"e{idx}:r={score:.1e}" for score, idx, _ in chosen)
    return [seed for _, _, seed in chosen], ctx.nfev, ctx.njev, summary


def multistart_classic(
    problem: Problem,
    x0: np.ndarray,
    start_id: int,
    variant: str,
    max_extra_seeds: int = 6,
    budget: EvalBudget | None = None,
) -> dict:
    t0 = time.perf_counter()
    x0 = np.asarray(x0, dtype=float)
    launch_points = [x0.copy()] + hybrid_seed_atlas(problem, x0, max_seeds=max_extra_seeds)
    best_row: dict | None = None
    best_key = (-1, -float("inf"))
    accepted = rejected = linear_solves = iters = 0
    nfev = njev = 0
    starts_tried = 0
    component_statuses: list[str] = []
    stopping_launch = -1

    if variant == "multi_newton_armijo":
        runner = lambda seed: original_newton_armijo(problem, seed, start_id, budget=budget)
    elif variant == "multi_lm":
        runner = lambda seed: original_lm(problem, seed, start_id, budget=budget)
    elif variant == "multi_krylov_lm":
        runner = lambda seed: original_lm(problem, seed, start_id, krylov=True, budget=budget)
    else:
        raise ValueError(f"unknown multistart variant: {variant}")

    for launch_id, seed in enumerate(launch_points):
        if budget is not None and budget.exhausted:
            break
        starts_tried += 1
        row = runner(seed)
        accepted += int(row["accepted"])
        rejected += int(row["rejected"])
        linear_solves += int(row["linear_solves"])
        iters += int(row["iters"])
        nfev += int(row["nfev"])
        njev += int(row["njev"])
        residual = float(row["final_residual"])
        component_statuses.append(f"s{launch_id}:{row['status']}:{residual:.2e}")
        key = (STATUS_RANK.get(str(row["status"]), 0), -residual)
        if key > best_key:
            best_row = row
            best_key = key
        if bool(row["success"]):
            stopping_launch = launch_id
            break

    if best_row is None:
        ctx = EvalContext(problem)
        residual, chi, ph = final_measures(ctx, x0)
        best_row = base_result(
            method=variant,
            problem=problem.name,
            start_id=start_id,
            status="multistart_empty",
            x=x0,
            residual=residual,
            chi=chi,
            phi=ph,
            iters=0,
            accepted=0,
            rejected=0,
            nfev=ctx.nfev,
            njev=ctx.njev,
            linear_solves=0,
            elapsed=0.0,
        )
        nfev += ctx.nfev
        njev += ctx.njev

    return base_result(
        method=variant,
        problem=problem.name,
        start_id=start_id,
        status=str(best_row["status"]),
        x=np.asarray(best_row["final_x"], dtype=float),
        residual=float(best_row["final_residual"]),
        chi=float(best_row["final_chi"]),
        phi=float(best_row["final_phi"]),
        iters=iters,
        accepted=accepted,
        rejected=rejected,
        nfev=nfev,
        njev=njev,
        linear_solves=linear_solves,
        elapsed=time.perf_counter() - t0,
        extra={
            "starts_tried": starts_tried,
            "stopping_launch": stopping_launch,
            "seed_policy": "x0_plus_deterministic_atlas",
            "component_statuses": ";".join(component_statuses),
        },
    )


def l3_framework_hybrid(
    problem: Problem,
    x0: np.ndarray,
    start_id: int,
    budget: EvalBudget | None = None,
    config: HybridConfig | None = None,
) -> dict:
    t0 = time.perf_counter()
    if config is None:
        config = HybridConfig()
    x0 = np.asarray(x0, dtype=float)
    high_dim = problem.n >= 30
    very_high_dim = problem.n >= 100
    stage_portfolio = config.local_portfolio or (
        ("newton_ls", "krylov", "lm", "fallback") if high_dim else ("newton_ls", "lm", "krylov", "fallback")
    )
    allow_branch = config.enable_branch and problem.n <= 25
    allow_box = config.enable_box and problem.n <= 12
    best_x = x0.copy()
    best_res = float("inf")
    best_chi = float("inf")
    best_phi = float("inf")
    best_status = "framework_unresolved"
    best_key = (-1, -float("inf"))
    accepted = rejected = linear_solves = iters = 0
    nfev = njev = 0
    seed_runs = escape_runs = radial_runs = certification_checks = krawczyk_hits = 0
    component_statuses: list[str] = []
    final_stage = "unresolved"
    contract_trace: list[dict] = []
    contract_accept_counts: Counter[str] = Counter()
    contract_tried_counts: Counter[str] = Counter()

    def reserve(units: int) -> int:
        scaled = max(0, int(math.ceil(units * max(config.budget_reserve_scale, 0.0))))
        if budget is None:
            return scaled
        cap = max(0, int(math.floor(budget.max_units * max(config.budget_reserve_cap_fraction, 0.0))))
        return min(scaled, cap)

    def consider(status: str, x: np.ndarray, residual: float, chi: float, ph: float) -> None:
        nonlocal best_x, best_res, best_chi, best_phi, best_status, best_key
        rank = STATUS_RANK.get(status, 0)
        key = (rank, -residual)
        if key > best_key:
            best_x = np.asarray(x, dtype=float).copy()
            best_res = float(residual)
            best_chi = float(chi)
            best_phi = float(ph)
            best_status = status
            best_key = key

    def absorb(row: dict, stage: str) -> None:
        nonlocal accepted, rejected, linear_solves, iters, nfev, njev
        accepted += int(row["accepted"])
        rejected += int(row["rejected"])
        linear_solves += int(row["linear_solves"])
        iters += int(row["iters"])
        nfev += int(row["nfev"])
        njev += int(row["njev"])
        absorb_contract_log(row, contract_trace, contract_accept_counts, contract_tried_counts, stage)
        residual = float(row["final_residual"])
        component_statuses.append(f"{stage}:{row['status']}:{residual:.2e}")
        consider(
            str(row["status"]),
            np.asarray(row["final_x"], dtype=float),
            residual,
            float(row["final_chi"]),
            float(row["final_phi"]),
        )

    def promote_if_possible(x: np.ndarray, stage: str) -> bool:
        nonlocal nfev, njev, certification_checks, krawczyk_hits
        status, xp, residual, chi, ph, dnfev, dnjev, checks, hits = certify_candidate(problem, x, budget=budget)
        nfev += dnfev
        njev += dnjev
        certification_checks += checks
        krawczyk_hits += hits
        if status is None:
            return False
        component_statuses.append(f"{stage}_cert:{status}:{residual:.2e}")
        consider(status, xp, residual, chi, ph)
        return status in SUCCESS_STATUSES

    def polish_near_root(x: np.ndarray, stage: str) -> None:
        polish_ctx = EvalContext(problem, budget)
        polished = l3_solve_context(
            polish_ctx,
            x,
            method_name="internal_hybrid_polish",
            problem_name=problem.name,
            start_id=start_id,
            max_iter=35 if very_high_dim else (35 if high_dim else 30),
            sigma0=1.0e-8,
            portfolio=stage_portfolio,
            root_tol=ROOT_TOL,
            allow_stationary_trap=False,
            max_backtracks=4 if very_high_dim else (5 if high_dim else 7),
            max_candidate_evals=3 if high_dim else 4,
            min_budget_remaining=reserve(80 if high_dim else 50),
        )
        absorb(polished, f"{stage}_polish")

    def settle_near_candidate(x: np.ndarray, residual: float, stage: str) -> None:
        if ROOT_TOL < residual <= APPROX_ROOT_TOL:
            polish_near_root(x, stage)
        if is_approx_root_candidate(best_res, best_x) and best_status != "certified_root":
            promote_if_possible(best_x, stage)

    def try_branch_search(stage: str, max_states: int, max_steps: int) -> bool:
        if not allow_branch or not problem.has_root:
            return False
        if budget is not None and budget.remaining() <= 20:
            return False
        branch = branch_pseudo_arclength_homotopy(
            problem,
            x0,
            start_id,
            max_states=max_states,
            max_total_steps=max_steps,
            budget=budget,
        )
        absorb(branch, stage)
        if row_has_usable_root(branch):
            settle_near_candidate(np.asarray(branch["final_x"], dtype=float), float(branch["final_residual"]), stage)
            return True
        return False

    def finish(stage: str) -> dict:
        status = best_status
        if is_approx_root_candidate(best_res, best_x) and status not in SUCCESS_STATUSES:
            status = "approx_root"
        return base_result(
            method=config.method_name,
            problem=problem.name,
            start_id=start_id,
            status=status,
            x=best_x,
            residual=best_res,
            chi=best_chi,
            phi=best_phi,
            iters=iters,
            accepted=accepted,
            rejected=rejected,
            nfev=nfev,
            njev=njev,
            linear_solves=linear_solves,
            elapsed=time.perf_counter() - t0,
            extra={
                "hybrid_stage": stage,
                "component_statuses": ";".join(component_statuses),
                "seed_runs": seed_runs,
                "escape_runs": escape_runs,
                "radial_runs": radial_runs,
                "certification_checks": certification_checks,
                "krawczyk_hits": krawczyk_hits,
                **contract_log_extra(contract_trace, contract_accept_counts, contract_tried_counts),
            },
        )

    if config.enable_fast_lm and problem.has_root and (budget is None or budget.remaining() > 12):
        fast_lm = original_lm(
            problem,
            x0,
            start_id,
            max_iter=70 if high_dim else 45,
            budget=budget,
            min_budget_remaining=reserve(180 if high_dim else 120),
            log_contracts=True,
        )
        absorb(fast_lm, "fast_lm")
        if row_has_usable_root(fast_lm):
            settle_near_candidate(np.asarray(fast_lm["final_x"], dtype=float), float(fast_lm["final_residual"]), "fast_lm")
            return finish("fast_lm")
        if is_asymptotic_escape(
            np.asarray(fast_lm["final_x"], dtype=float),
            float(fast_lm["final_residual"]),
            float(fast_lm["final_chi"]),
        ):
            if try_branch_search("branch_after_escape", min(16, BRANCH_MAX_STATES), min(140, BRANCH_MAX_STEPS)):
                return finish("branch_after_escape")
        if float(fast_lm["final_residual"]) <= 1.0e-2 and (budget is None or budget.remaining() > 24):
            polish_near_root(np.asarray(fast_lm["final_x"], dtype=float), "fast_lm_near")
            if best_status in SUCCESS_STATUSES or is_approx_root_candidate(best_res, best_x):
                settle_near_candidate(best_x, best_res, "fast_lm_near")
                return finish("fast_lm_near")

    if (
        config.enable_radial
        and problem.has_root
        and np.isfinite(best_res)
        and best_res <= (1.0 if high_dim else 10.0)
        and (budget is None or budget.remaining() > (90 if high_dim else 45))
    ):
        radial_seeds = radial_contract_seed_atlas(
            problem,
            x0,
            best_x if np.isfinite(best_res) else None,
            max_seeds=None,
        )
        radial_seeds, dnfev, dnjev, radial_summary = screen_radial_seed_atlas(
            problem,
            radial_seeds,
            max_selected=config.radial_max_selected_high if high_dim else config.radial_max_selected_low,
            budget=budget,
        )
        nfev += dnfev
        njev += dnjev
        if radial_summary:
            component_statuses.append(f"radial_probe:{radial_summary}")
        for seed in radial_seeds:
            if budget is not None and budget.remaining() <= (45 if high_dim else 25):
                break
            radial_runs += 1
            remaining_before = budget.remaining() if budget is not None else None
            stage_cap = (
                config.radial_stage_cap_very_high
                if very_high_dim
                else (config.radial_stage_cap_high if high_dim else config.radial_stage_cap_low)
            )
            min_remaining = reserve(35 if high_dim else 20)
            if remaining_before is not None:
                min_remaining = max(min_remaining, remaining_before - stage_cap)
            radial_ctx = EvalContext(problem, budget)
            radial = l3_solve_context(
                radial_ctx,
                seed,
                method_name="internal_hybrid_radial",
                problem_name=problem.name,
                start_id=start_id,
                max_iter=85 if very_high_dim else (80 if high_dim else 45),
                sigma0=1.0e-4,
                portfolio=stage_portfolio,
                root_tol=ROOT_TOL,
                allow_stationary_trap=False,
                max_backtracks=5 if high_dim else 7,
                max_candidate_evals=3 if high_dim else 4,
                min_budget_remaining=min_remaining,
            )
            absorb(radial, f"radial{radial_runs}")
            if row_has_usable_root(radial):
                settle_near_candidate(np.asarray(radial["final_x"], dtype=float), float(radial["final_residual"]), f"radial{radial_runs}")
                return finish(f"radial{radial_runs}")

    early_seed_keys: set[tuple[float, ...]] = set()
    if config.enable_early_seeds and problem.has_root and (budget is None or budget.remaining() > 80):
        early_seeds = hybrid_seed_atlas(
            problem,
            x0,
            max_seeds=config.early_seed_max_high if high_dim else config.early_seed_max_low,
        )
        for seed in early_seeds:
            if budget is not None and budget.remaining() <= (45 if high_dim else 35):
                break
            early_seed_keys.add(tuple(np.round(seed, 10)))
            seed_runs += 1
            seed_lm = original_lm(
                problem,
                seed,
                start_id,
                max_iter=45 if high_dim else 45,
                budget=budget,
                min_budget_remaining=reserve(45 if high_dim else 30),
                log_contracts=True,
            )
            absorb(seed_lm, f"early_seed{seed_runs}_lm")
            if row_has_usable_root(seed_lm):
                settle_near_candidate(
                    np.asarray(seed_lm["final_x"], dtype=float),
                    float(seed_lm["final_residual"]),
                    f"early_seed{seed_runs}_lm",
                )
                return finish(f"early_seed{seed_runs}_lm")

    local: dict | None = None
    if config.enable_local:
        local_ctx = EvalContext(problem, budget)
        local = l3_solve_context(
            local_ctx,
            x0,
            method_name="internal_hybrid_local",
            problem_name=problem.name,
            start_id=start_id,
            max_iter=12 if very_high_dim else (16 if high_dim else 30),
            portfolio=stage_portfolio,
            max_backtracks=3 if very_high_dim else (4 if high_dim else 7),
            max_candidate_evals=2 if high_dim else 3,
            min_budget_remaining=reserve(145 if high_dim else 90),
        )
        absorb(local, "local")
        if row_has_usable_root(local):
            settle_near_candidate(np.asarray(local["final_x"], dtype=float), float(local["final_residual"]), "local")
            return finish("local")

    local_res = float(local["final_residual"]) if local is not None else best_res
    branch_first = (
        allow_branch
        and problem.n <= 4
        and local_res > 2.0
        and (local is not None and str(local["status"]) in {"certificate_fail", "stationary_nonroot", "max_iter"})
    )
    box_already_run = False

    if branch_first:
        branch = branch_pseudo_arclength_homotopy(
            problem,
            x0,
            start_id,
            max_states=min(16, BRANCH_MAX_STATES),
            max_total_steps=min(140, BRANCH_MAX_STEPS),
            budget=budget,
        )
        absorb(branch, "branch")
        if row_has_usable_root(branch):
            settle_near_candidate(np.asarray(branch["final_x"], dtype=float), float(branch["final_residual"]), "branch")
            return finish("branch")

    if (
        config.enable_escape
        and
        problem.has_root
        and best_status in {"stationary_nonroot", "certificate_fail", "max_iter", "framework_unresolved"}
        and best_res > APPROX_ROOT_TOL
        and (budget is None or budget.remaining() > 12)
    ):
        escape_seeds, dnfev, dnjev, escape_summary = l3_escape_seed_atlas(
            problem,
            best_x,
            x0,
            max_selected=3 if high_dim else 2,
            budget=budget,
        )
        nfev += dnfev
        njev += dnjev
        if escape_summary:
            component_statuses.append(f"escape_probe:{escape_summary}")
        for seed in escape_seeds:
            if budget is not None and budget.exhausted:
                break
            escape_runs += 1
            escape_ctx = EvalContext(problem, budget)
            escaped = l3_solve_context(
                escape_ctx,
                seed,
                method_name="internal_hybrid_escape",
                problem_name=problem.name,
                start_id=start_id,
            max_iter=70 if high_dim else 50,
            portfolio=stage_portfolio,
            root_tol=ROOT_TOL,
            allow_stationary_trap=False,
            max_backtracks=5 if high_dim else 7,
            max_candidate_evals=4 if high_dim else 3,
            min_budget_remaining=reserve(70 if high_dim else 45),
        )
            absorb(escaped, f"escape{escape_runs}")
            if row_has_usable_root(escaped):
                settle_near_candidate(np.asarray(escaped["final_x"], dtype=float), float(escaped["final_residual"]), f"escape{escape_runs}")
                return finish(f"escape{escape_runs}")

    if config.enable_restarts:
        seeds = hybrid_seed_atlas(
            problem,
            x0,
            max_seeds=config.restart_atlas_max_high if high_dim else config.restart_atlas_max_low,
        )
        if high_dim:
            seeds, dnfev, dnjev, probe_summary = screen_seed_atlas(
                problem,
                seeds,
                max_selected=config.restart_screen_selected_very_high
                if very_high_dim
                else config.restart_screen_selected_high,
                budget=budget,
            )
            nfev += dnfev
            njev += dnjev
            if probe_summary:
                component_statuses.append(f"seed_probe:{probe_summary}")

        for seed in seeds:
            if budget is not None and budget.exhausted:
                break
            if tuple(np.round(seed, 10)) in early_seed_keys:
                continue
            seed_runs += 1
            seed_lm = original_lm(
                problem,
                seed,
                start_id,
                max_iter=60 if high_dim else 40,
                budget=budget,
                min_budget_remaining=reserve(55 if high_dim else 35),
                log_contracts=True,
            )
            absorb(seed_lm, f"seed{seed_runs}_lm")
            if row_has_usable_root(seed_lm):
                settle_near_candidate(np.asarray(seed_lm["final_x"], dtype=float), float(seed_lm["final_residual"]), f"seed{seed_runs}_lm")
                return finish(f"seed{seed_runs}_lm")
            if budget is not None and budget.remaining() <= 10:
                break
            seed_ctx = EvalContext(problem, budget)
            seeded = l3_solve_context(
                seed_ctx,
                seed,
                method_name="internal_hybrid_seed",
                problem_name=problem.name,
                start_id=start_id,
                max_iter=40 if very_high_dim else (45 if high_dim else 40),
                portfolio=stage_portfolio,
                max_backtracks=4 if very_high_dim else (5 if high_dim else 7),
                max_candidate_evals=3,
                min_budget_remaining=reserve(30 if high_dim else 20),
            )
            absorb(seeded, f"seed{seed_runs}")
            if row_has_usable_root(seeded):
                settle_near_candidate(np.asarray(seeded["final_x"], dtype=float), float(seeded["final_residual"]), f"seed{seed_runs}")
                return finish(f"seed{seed_runs}")
            # Stop spending cheap restarts once several unrelated anchors have all
            # certified the same nonzero stationarity pattern.
            if seed_runs >= 3 and best_status == "stationary_nonroot" and best_res > 1.0e-3:
                break

    if best_status not in SUCCESS_STATUSES and is_asymptotic_escape(best_x, best_res, best_chi):
        if try_branch_search("branch_escape_fallback", min(12, BRANCH_MAX_STATES), min(120, BRANCH_MAX_STEPS)):
            return finish("branch_escape_fallback")

    if allow_box and problem.n == 1 and best_status not in SUCCESS_STATUSES:
        box = l3_certified_box_search(problem, x0, start_id, max_boxes=40, budget=budget)
        box_already_run = True
        absorb(box, "box")
        return finish("box")

    if allow_branch and not branch_first and best_status not in SUCCESS_STATUSES:
        branch = branch_pseudo_arclength_homotopy(
            problem,
            x0,
            start_id,
            max_states=min(12, BRANCH_MAX_STATES),
            max_total_steps=min(120, BRANCH_MAX_STEPS),
            budget=budget,
        )
        absorb(branch, "branch")
        if row_has_usable_root(branch):
            settle_near_candidate(np.asarray(branch["final_x"], dtype=float), float(branch["final_residual"]), "branch")
            return finish("branch")

    if allow_box and not box_already_run and best_status not in SUCCESS_STATUSES:
        box = l3_certified_box_search(problem, x0, start_id, max_boxes=50, budget=budget)
        absorb(box, "box")
        if box["status"] in SUCCESS_STATUSES or str(box["status"]) == "excluded_no_root":
            final_stage = "box"

    return finish(final_stage)


def build_problems() -> list[Problem]:
    problems: list[Problem] = []

    def periodic_laplacian_matrix(n: int) -> np.ndarray:
        L = np.zeros((n, n))
        idx = np.arange(n)
        L[idx, idx] = 2.0
        L[idx, (idx - 1) % n] -= 1.0
        L[idx, (idx + 1) % n] -= 1.0
        return L

    def rosen_f(x: np.ndarray) -> np.ndarray:
        return np.array([10.0 * (x[1] - x[0] ** 2), 1.0 - x[0]])

    def rosen_j(x: np.ndarray) -> np.ndarray:
        return np.array([[-20.0 * x[0], 10.0], [-1.0, 0.0]])

    problems.append(
        Problem(
            "rosenbrock2",
            2,
            rosen_f,
            rosen_j,
            [np.array(v, dtype=float) for v in ([-1.2, 1.0], [2.0, 2.0], [-2.0, 2.0], [0.0, 0.0])],
            tags="banana",
        )
    )

    def freud_f(x: np.ndarray) -> np.ndarray:
        x1, x2 = x
        return np.array(
            [
                -13.0 + x1 + ((5.0 - x2) * x2 - 2.0) * x2,
                -29.0 + x1 + ((x2 + 1.0) * x2 - 14.0) * x2,
            ]
        )

    def freud_j(x: np.ndarray) -> np.ndarray:
        _, x2 = x
        return np.array([[1.0, -3.0 * x2**2 + 10.0 * x2 - 2.0], [1.0, 3.0 * x2**2 + 2.0 * x2 - 14.0]])

    problems.append(
        Problem(
            "freudenstein_roth2",
            2,
            freud_f,
            freud_j,
            [np.array(v, dtype=float) for v in ([0.5, -2.0], [5.0, 5.0], [-5.0, 5.0], [1.0, 1.0])],
            tags="multiple-stationary",
        )
    )

    def powell_f(x: np.ndarray) -> np.ndarray:
        return np.array(
            [
                x[0] + 10.0 * x[1],
                math.sqrt(5.0) * (x[2] - x[3]),
                (x[1] - 2.0 * x[2]) ** 2,
                math.sqrt(10.0) * (x[0] - x[3]) ** 2,
            ]
        )

    def powell_j(x: np.ndarray) -> np.ndarray:
        return np.array(
            [
                [1.0, 10.0, 0.0, 0.0],
                [0.0, 0.0, math.sqrt(5.0), -math.sqrt(5.0)],
                [0.0, 2.0 * (x[1] - 2.0 * x[2]), -4.0 * (x[1] - 2.0 * x[2]), 0.0],
                [2.0 * math.sqrt(10.0) * (x[0] - x[3]), 0.0, 0.0, -2.0 * math.sqrt(10.0) * (x[0] - x[3])],
            ]
        )

    problems.append(
        Problem(
            "powell_singular4",
            4,
            powell_f,
            powell_j,
            [
                np.array([3.0, -1.0, 0.0, 1.0]),
                np.array([10.0, -10.0, 5.0, -5.0]),
                np.array([-2.0, 2.0, -1.0, 1.0]),
                np.array([1.0, 1.0, 1.0, 1.0]),
            ],
            tags="singular-root",
        )
    )

    def brown_f(x: np.ndarray) -> np.ndarray:
        n = x.size
        s = float(np.sum(x))
        out = np.empty(n)
        out[:-1] = x[:-1] + s - (n + 1.0)
        out[-1] = float(np.prod(x)) - 1.0
        return out

    def brown_j(x: np.ndarray) -> np.ndarray:
        n = x.size
        J = np.ones((n, n))
        for i in range(n - 1):
            J[i, i] += 1.0
        prod = float(np.prod(x))
        for j in range(n):
            if abs(x[j]) > 1.0e-14:
                J[-1, j] = prod / x[j]
            else:
                p = 1.0
                for k in range(n):
                    if k != j:
                        p *= x[k]
                J[-1, j] = p
        return J

    n = 10
    problems.append(
        Problem(
            "brown_almost_linear10",
            n,
            brown_f,
            brown_j,
            [
                0.5 * np.ones(n),
                -1.0 * np.ones(n),
                2.0 * np.ones(n),
                np.linspace(-1.0, 1.0, n),
            ],
            tags="ill-conditioned-product",
        )
    )

    def broyden_f(x: np.ndarray) -> np.ndarray:
        n = x.size
        out = np.empty(n)
        for i in range(n):
            xm = x[i - 1] if i > 0 else 0.0
            xp = x[i + 1] if i < n - 1 else 0.0
            out[i] = (3.0 - 2.0 * x[i]) * x[i] - xm - 2.0 * xp + 1.0
        return out

    def broyden_j(x: np.ndarray) -> np.ndarray:
        n = x.size
        J = np.zeros((n, n))
        for i in range(n):
            J[i, i] = 3.0 - 4.0 * x[i]
            if i > 0:
                J[i, i - 1] = -1.0
            if i < n - 1:
                J[i, i + 1] = -2.0
        return J

    n = 20
    rng = np.random.default_rng(7)
    problems.append(
        Problem(
            "broyden_tridiagonal20",
            n,
            broyden_f,
            broyden_j,
            [-np.ones(n), np.zeros(n), 0.5 * np.ones(n), rng.uniform(-1.0, 1.0, size=n)],
            tags="large-sparse-like",
        )
    )

    n = 60
    problems.append(
        Problem(
            "broyden_tridiagonal60",
            n,
            broyden_f,
            broyden_j,
            [-np.ones(n), 0.5 * np.ones(n), rng.uniform(-1.0, 1.0, size=n)],
            tags="high-dimensional sparse-like",
        )
    )

    n = 120
    problems.append(
        Problem(
            "broyden_tridiagonal120",
            n,
            broyden_f,
            broyden_j,
            [-np.ones(n), rng.uniform(-1.0, 1.0, size=n)],
            tags="very-high-dimensional sparse-like",
        )
    )

    n = 40

    def ext_rosen_f(x: np.ndarray) -> np.ndarray:
        out = np.empty_like(x)
        for k in range(x.size // 2):
            i = 2 * k
            out[i] = 10.0 * (x[i + 1] - x[i] ** 2)
            out[i + 1] = 1.0 - x[i]
        return out

    def ext_rosen_j(x: np.ndarray) -> np.ndarray:
        J = np.zeros((x.size, x.size))
        for k in range(x.size // 2):
            i = 2 * k
            J[i, i] = -20.0 * x[i]
            J[i, i + 1] = 10.0
            J[i + 1, i] = -1.0
        return J

    problems.append(
        Problem(
            "extended_rosenbrock40",
            n,
            ext_rosen_f,
            ext_rosen_j,
            [np.tile(np.array([-1.2, 1.0]), n // 2), 2.0 * np.ones(n), np.linspace(-2.0, 2.0, n)],
            tags="high-dimensional block-nonconvex",
        )
    )

    def trig_f(x: np.ndarray) -> np.ndarray:
        n = x.size
        csum = float(np.sum(np.cos(x)))
        idx = np.arange(1, n + 1, dtype=float)
        return n - csum + idx * (1.0 - np.cos(x)) - np.sin(x)

    def trig_j(x: np.ndarray) -> np.ndarray:
        n = x.size
        J = np.tile(np.sin(x), (n, 1))
        idx = np.arange(1, n + 1, dtype=float)
        for i in range(n):
            J[i, i] += idx[i] * np.sin(x[i]) - np.cos(x[i])
        return J

    n = 10
    problems.append(
        Problem(
            "trig10",
            n,
            trig_f,
            trig_j,
            [0.1 * np.ones(n), np.ones(n), -np.ones(n), rng.uniform(-2.0, 2.0, size=n)],
            tags="oscillatory",
        )
    )

    n = 50
    problems.append(
        Problem(
            "trig50",
            n,
            trig_f,
            trig_j,
            [0.1 * np.ones(n), np.ones(n), rng.uniform(-2.0, 2.0, size=n)],
            tags="high-dimensional oscillatory",
        )
    )

    n = 120
    problems.append(
        Problem(
            "trig120",
            n,
            trig_f,
            trig_j,
            [np.ones(n), rng.uniform(-2.0, 2.0, size=n)],
            tags="very-high-dimensional oscillatory",
        )
    )

    n = 50
    h = 1.0 / (n + 1.0)

    def bvp_f(x: np.ndarray) -> np.ndarray:
        left = np.r_[0.0, x[:-1]]
        right = np.r_[x[1:], 0.0]
        return 2.0 * x - left - right + h * h * (np.exp(x) - 1.0)

    def bvp_j(x: np.ndarray) -> np.ndarray:
        J = np.zeros((x.size, x.size))
        diag = 2.0 + h * h * np.exp(x)
        for i in range(x.size):
            J[i, i] = diag[i]
            if i > 0:
                J[i, i - 1] = -1.0
            if i < x.size - 1:
                J[i, i + 1] = -1.0
        return J

    problems.append(
        Problem(
            "nonlinear_bvp50",
            n,
            bvp_f,
            bvp_j,
            [2.0 * np.ones(n), -2.0 * np.ones(n), np.linspace(-3.0, 3.0, n)],
            tags="high-dimensional stiff-bvp",
        )
    )

    n = 120
    h120 = 1.0 / (n + 1.0)

    def bvp120_f(x: np.ndarray) -> np.ndarray:
        left = np.r_[0.0, x[:-1]]
        right = np.r_[x[1:], 0.0]
        return 2.0 * x - left - right + h120 * h120 * (np.exp(x) - 1.0)

    def bvp120_j(x: np.ndarray) -> np.ndarray:
        J = np.zeros((x.size, x.size))
        diag = 2.0 + h120 * h120 * np.exp(x)
        for i in range(x.size):
            J[i, i] = diag[i]
            if i > 0:
                J[i, i - 1] = -1.0
            if i < x.size - 1:
                J[i, i + 1] = -1.0
        return J

    problems.append(
        Problem(
            "nonlinear_bvp120",
            n,
            bvp120_f,
            bvp120_j,
            [3.0 * np.ones(n), np.linspace(-4.0, 4.0, n)],
            tags="very-high-dimensional stiff-bvp",
        )
    )

    n = 60
    sine_root = np.linspace(-0.6, 0.6, n)
    sine_left = np.r_[0.0, sine_root[:-1]]
    sine_right = np.r_[sine_root[1:], 0.0]
    sine_rhs = sine_root + 0.25 * np.sin(sine_root) + 0.05 * (2.0 * sine_root - sine_left - sine_right)

    def coupled_sine_f(x: np.ndarray) -> np.ndarray:
        left = np.r_[0.0, x[:-1]]
        right = np.r_[x[1:], 0.0]
        return x + 0.25 * np.sin(x) + 0.05 * (2.0 * x - left - right) - sine_rhs

    def coupled_sine_j(x: np.ndarray) -> np.ndarray:
        J = np.zeros((x.size, x.size))
        for i in range(x.size):
            J[i, i] = 1.1 + 0.25 * math.cos(float(x[i]))
            if i > 0:
                J[i, i - 1] = -0.05
            if i < x.size - 1:
                J[i, i + 1] = -0.05
        return J

    problems.append(
        Problem(
            "coupled_sine60",
            n,
            coupled_sine_f,
            coupled_sine_j,
            [np.zeros(n), 2.0 * np.ones(n), np.linspace(2.0, -2.0, n)],
            tags="high-dimensional nonzero-root coupled",
        )
    )

    n = 160
    ill_root = 0.35 * np.sin(np.linspace(0.0, math.pi, n))
    ill_left = np.r_[0.0, ill_root[:-1]]
    ill_right = np.r_[ill_root[1:], 0.0]
    ill_scale = np.exp(np.linspace(-4.0, 4.0, n))
    ill_couple = 2.0e-2
    ill_rank = 5.0e-3
    ill_rhs = (
        ill_scale * ill_root
        + 0.15 * np.sin(ill_root)
        + ill_couple * (2.0 * ill_root - ill_left - ill_right)
        + ill_rank * float(np.mean(ill_root))
    )

    def ill_scaled_sine_f(x: np.ndarray) -> np.ndarray:
        left = np.r_[0.0, x[:-1]]
        right = np.r_[x[1:], 0.0]
        return (
            ill_scale * x
            + 0.15 * np.sin(x)
            + ill_couple * (2.0 * x - left - right)
            + ill_rank * float(np.mean(x))
            - ill_rhs
        )

    def ill_scaled_sine_j(x: np.ndarray) -> np.ndarray:
        J = np.full((x.size, x.size), ill_rank / x.size)
        for i in range(x.size):
            J[i, i] += ill_scale[i] + 0.15 * math.cos(float(x[i])) + 2.0 * ill_couple
            if i > 0:
                J[i, i - 1] -= ill_couple
            if i < x.size - 1:
                J[i, i + 1] -= ill_couple
        return J

    problems.append(
        Problem(
            "ill_scaled_sine160",
            n,
            ill_scaled_sine_f,
            ill_scaled_sine_j,
            [np.zeros(n), 1.5 * np.ones(n)],
            tags="very-high-dimensional ill-scaled coupled",
        )
    )

    n = 80
    cubic_beta = 0.04
    cubic_L = periodic_laplacian_matrix(n)
    cubic_trap = 1.0 / math.sqrt(3.0)
    cubic_alt = np.where(np.arange(n) % 2 == 0, 0.7, -0.7)

    def cubic_multibasin_f(x: np.ndarray, L: np.ndarray = cubic_L, beta: float = cubic_beta) -> np.ndarray:
        return x**3 - x + beta * (L @ x)

    def cubic_multibasin_j(x: np.ndarray, L: np.ndarray = cubic_L, beta: float = cubic_beta) -> np.ndarray:
        return np.diag(3.0 * x * x - 1.0) + beta * L

    problems.append(
        Problem(
            "cubic_multibasin80",
            n,
            cubic_multibasin_f,
            cubic_multibasin_j,
            [cubic_trap * np.ones(n), -cubic_trap * np.ones(n), cubic_alt],
            tags="high-dimensional multibasin multistationary coupled",
        )
    )

    n = 100
    shifted_beta = 0.035
    shifted_L = periodic_laplacian_matrix(n)
    shifted_root = 0.37
    shifted_trap = 1.0 / math.sqrt(3.0)
    shifted_alt = shifted_root + np.where(np.arange(n) % 2 == 0, 0.7, -0.7)

    def shifted_cubic_multibasin_f(
        x: np.ndarray,
        L: np.ndarray = shifted_L,
        beta: float = shifted_beta,
        root: float = shifted_root,
    ) -> np.ndarray:
        y = x - root
        return y**3 - y + beta * (L @ y)

    def shifted_cubic_multibasin_j(
        x: np.ndarray,
        L: np.ndarray = shifted_L,
        beta: float = shifted_beta,
        root: float = shifted_root,
    ) -> np.ndarray:
        y = x - root
        return np.diag(3.0 * y * y - 1.0) + beta * L

    problems.append(
        Problem(
            "shifted_cubic_multibasin100",
            n,
            shifted_cubic_multibasin_f,
            shifted_cubic_multibasin_j,
            [
                (shifted_root + shifted_trap) * np.ones(n),
                (shifted_root - shifted_trap) * np.ones(n),
                shifted_alt,
            ],
            tags="very-high-dimensional multibasin multistationary shifted-root coupled",
        )
    )

    n = 120
    sine_multi_beta = 0.02
    sine_multi_L = periodic_laplacian_matrix(n)
    sine_multi_trap = math.pi / 6.0
    sine_multi_rng = np.random.default_rng(314159)

    def sine_multibasin_f(x: np.ndarray, L: np.ndarray = sine_multi_L, beta: float = sine_multi_beta) -> np.ndarray:
        return np.sin(3.0 * x) + beta * (L @ x)

    def sine_multibasin_j(x: np.ndarray, L: np.ndarray = sine_multi_L, beta: float = sine_multi_beta) -> np.ndarray:
        return np.diag(3.0 * np.cos(3.0 * x)) + beta * L

    problems.append(
        Problem(
            "sine_multibasin120",
            n,
            sine_multibasin_f,
            sine_multibasin_j,
            [
                sine_multi_trap * np.ones(n),
                sine_multi_trap * np.where(np.arange(n) % 2 == 0, 1.0, -1.0),
                sine_multi_rng.uniform(-2.0, 2.0, size=n),
            ],
            tags="very-high-dimensional multibasin multistationary oscillatory coupled",
        )
    )

    def abs_f(x: np.ndarray) -> np.ndarray:
        return np.array([abs(x[0]) - 1.0, 10.0 * (x[1] - x[0] ** 2)])

    def abs_j(x: np.ndarray) -> np.ndarray:
        sign = 1.0 if x[0] > 0.0 else (-1.0 if x[0] < 0.0 else 0.0)
        return np.array([[sign, 0.0], [-20.0 * x[0], 10.0]])

    problems.append(
        Problem(
            "abs_shift2",
            2,
            abs_f,
            abs_j,
            [np.array([0.0, 0.0]), np.array([2.0, 2.0]), np.array([-2.0, 2.0]), np.array([0.1, 0.0])],
            tags="a-e-differentiable",
        )
    )

    def zero_at_infinity_f(x: np.ndarray) -> np.ndarray:
        return np.array([x[0] / (1.0 + x[0] * x[0])])

    def zero_at_infinity_j(x: np.ndarray) -> np.ndarray:
        denom = 1.0 + x[0] * x[0]
        return np.array([[(1.0 - x[0] * x[0]) / (denom * denom)]])

    problems.append(
        Problem(
            "zero_at_infinity_trap1",
            1,
            zero_at_infinity_f,
            zero_at_infinity_j,
            [np.array([3.0]), np.array([-3.0])],
            has_root=True,
            tags="globalization-counterexample zero-at-infinity nonglobal-divergence finite-root",
        )
    )

    def noroot_f(x: np.ndarray) -> np.ndarray:
        return np.array([x[0] ** 2 + 1.0])

    def noroot_j(x: np.ndarray) -> np.ndarray:
        return np.array([[2.0 * x[0]]])

    problems.append(
        Problem(
            "no_root_scalar",
            1,
            noroot_f,
            noroot_j,
            [np.array([-2.0]), np.array([0.0]), np.array([2.0]), np.array([10.0])],
            has_root=False,
            tags="no-root-stationary-trap",
        )
    )

    return enforce_far_initial_starts(problems)


def method_applicable(method: str, problem: Problem) -> bool:
    return True


def attach_budget_metadata(row: dict, budget: EvalBudget, x0: np.ndarray) -> dict:
    if budget.exhausted and not bool(row.get("success", False)):
        row["status"] = "budget_exhausted"
        row["success"] = False
    row["eval_budget"] = budget.max_units
    row["budget_used"] = budget.used
    row["budget_exhausted"] = budget.exhausted
    row["start_norm"] = norm2(np.asarray(x0, dtype=float))
    row["far_start_floor"] = far_start_floor(np.asarray(x0, dtype=float).size)
    return row


def terminal_bucket(row: dict) -> str:
    status = str(row.get("status", ""))
    if status == "certified_root":
        return "certified_root"
    if status == "root":
        return "root"
    if status == "approx_root" or row_has_usable_root(row):
        return "approx_root"
    if status in {"stationary_nonroot", "certificate_fail"}:
        return "stationary_or_certificate"
    if status in {"budget_exhausted", "stage_budget_stop", "max_iter"}:
        return "budget_or_iteration"
    if status in {"escaped_to_infinity", "diverged"}:
        return "diverged_or_escape"
    if status in {"excluded_no_root", "box_exhausted", "box_unresolved"}:
        return "box_or_exclusion"
    if status in {"branch_exhausted"}:
        return "branch_exhausted"
    return "other"


def run_all() -> list[dict]:
    rows: list[dict] = []
    hybrid_ablations = [
        HybridConfig(),
        HybridConfig(method_name="l3_hybrid_no_radial", enable_radial=False),
        HybridConfig(method_name="l3_hybrid_no_escape", enable_escape=False),
        HybridConfig(method_name="l3_hybrid_no_restarts", enable_early_seeds=False, enable_restarts=False),
        HybridConfig(method_name="l3_hybrid_no_branch", enable_branch=False),
        HybridConfig(method_name="l3_hybrid_no_box", enable_box=False),
        HybridConfig(
            method_name="l3_hybrid_local_only",
            enable_fast_lm=False,
            enable_radial=False,
            enable_early_seeds=False,
            enable_escape=False,
            enable_restarts=False,
            enable_branch=False,
            enable_box=False,
        ),
    ]
    methods = [
        ("orig_newton_armijo", lambda p, x, sid, b: original_newton_armijo(p, x, sid, budget=b)),
        ("multi_newton_armijo", lambda p, x, sid, b: multistart_classic(p, x, sid, "multi_newton_armijo", budget=b)),
        ("orig_lm", lambda p, x, sid, b: original_lm(p, x, sid, budget=b)),
        ("multi_lm", lambda p, x, sid, b: multistart_classic(p, x, sid, "multi_lm", budget=b)),
        ("l3_lm", lambda p, x, sid, b: l3_local(p, x, sid, "l3_lm", budget=b)),
        ("orig_krylov_lm", lambda p, x, sid, b: original_lm(p, x, sid, krylov=True, budget=b)),
        ("multi_krylov_lm", lambda p, x, sid, b: multistart_classic(p, x, sid, "multi_krylov_lm", budget=b)),
        ("l3_krylov_lm", lambda p, x, sid, b: l3_local(p, x, sid, "l3_krylov_lm", budget=b)),
        ("l3_portfolio", lambda p, x, sid, b: l3_local(p, x, sid, "l3_portfolio", budget=b)),
        *[
            (
                cfg.method_name,
                (lambda cfg: (lambda p, x, sid, b: l3_framework_hybrid(p, x, sid, budget=b, config=cfg)))(cfg),
            )
            for cfg in hybrid_ablations
        ],
        ("l3_certified_box", lambda p, x, sid, b: l3_certified_box_search(p, x, sid, budget=b)),
        (
            "orig_pseudo_arclength",
            lambda p, x, sid, b: pseudo_arclength_homotopy(
                p,
                x,
                sid,
                level3=False,
                max_path_steps=HOMOTOPY_PATH_STEPS,
                budget=b,
            ),
        ),
        (
            "l3_pseudo_arclength",
            lambda p, x, sid, b: pseudo_arclength_homotopy(
                p,
                x,
                sid,
                level3=True,
                max_path_steps=HOMOTOPY_PATH_STEPS,
                budget=b,
            ),
        ),
        (
            "l3_branch_pseudo_arclength",
            lambda p, x, sid, b: branch_pseudo_arclength_homotopy(
                p,
                x,
                sid,
                max_states=BRANCH_MAX_STATES,
                max_total_steps=BRANCH_MAX_STEPS,
                budget=b,
            ),
        ),
    ]
    for problem in build_problems():
        for sid, x0 in enumerate(problem.starts):
            for method_name, fn in methods:
                if not method_applicable(method_name, problem):
                    continue
                budget = EvalBudget(EVAL_BUDGET_UNITS)
                row = fn(problem, x0, sid, budget)
                row = attach_budget_metadata(row, budget, x0)
                row["has_root"] = problem.has_root
                row["tags"] = problem.tags
                rows.append(row)
                print(
                    f"{row['problem']:24s} start={sid} {row['method']:22s} "
                    f"{row['status']:20s} r={row['final_residual']:.2e} "
                    f"it={row['iters']:4d} fev={row['nfev']:5d} budget={row['budget_used']:4d}/{row['eval_budget']}"
                )
    return rows


def summarize(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    by_method: dict[str, list[dict]] = {}
    by_pair: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        by_method.setdefault(row["method"], []).append(row)
        by_pair.setdefault((row["problem"], row["method"]), []).append(row)

    method_summary: list[dict] = []
    for method, rs in sorted(by_method.items()):
        root_cases = [r for r in rs if r["has_root"]]
        no_root_cases = [r for r in rs if not r["has_root"]]
        successes = [r for r in root_cases if r["success"]]
        traps = [r for r in rs if r["status"] == "stationary_nonroot"]
        exhausted = [r for r in rs if bool(r.get("budget_exhausted", False))]
        terminal_counts = Counter(terminal_bucket(r) for r in rs)
        method_summary.append(
            {
                "method": method,
                "root_success_rate": len(successes) / max(len(root_cases), 1),
                "root_successes": len(successes),
                "root_cases": len(root_cases),
                "stationary_traps": len(traps),
                "no_root_cases": len(no_root_cases),
                "median_residual_root_cases": float(np.median([r["final_residual"] for r in root_cases])),
                "median_nfev": float(np.median([r["nfev"] for r in rs])),
                "median_njev": float(np.median([r["njev"] for r in rs])),
                "median_iters": float(np.median([r["iters"] for r in rs])),
                "median_budget_used": float(np.median([r.get("budget_used", r["nfev"] + r["njev"]) for r in rs])),
                "budget_exhausted_cases": len(exhausted),
                "median_time_sec": float(np.median([r["time_sec"] for r in rs])),
                "total_rejected": int(sum(r["rejected"] for r in rs)),
                "certified_roots": int(terminal_counts.get("certified_root", 0)),
                "plain_roots": int(terminal_counts.get("root", 0)),
                "approx_roots": int(terminal_counts.get("approx_root", 0)),
                "budget_or_iteration_failures": int(terminal_counts.get("budget_or_iteration", 0)),
                "stationary_or_certificate_failures": int(terminal_counts.get("stationary_or_certificate", 0)),
                "diverged_or_escape_failures": int(terminal_counts.get("diverged_or_escape", 0)),
                "box_or_exclusion_outputs": int(terminal_counts.get("box_or_exclusion", 0)),
                "branch_exhausted_outputs": int(terminal_counts.get("branch_exhausted", 0)),
                "other_outputs": int(terminal_counts.get("other", 0)),
            }
        )

    pair_summary: list[dict] = []
    for (problem, method), rs in sorted(by_pair.items()):
        successes = [r for r in rs if r["success"]]
        pair_summary.append(
            {
                "problem": problem,
                "method": method,
                "success_rate": len(successes) / len(rs),
                "median_residual": float(np.median([r["final_residual"] for r in rs])),
                "median_nfev": float(np.median([r["nfev"] for r in rs])),
                "median_budget_used": float(np.median([r.get("budget_used", r["nfev"] + r["njev"]) for r in rs])),
                "median_iters": float(np.median([r["iters"] for r in rs])),
            }
        )
    return method_summary, pair_summary


def write_outputs(rows: list[dict], outdir: Path) -> None:
    outdir.mkdir(exist_ok=True)
    method_summary, pair_summary = summarize(rows)

    traces = []
    csv_rows = []
    for idx, row in enumerate(rows):
        row_copy = dict(row)
        trace = row_copy.pop("contract_trace", [])
        if trace:
            traces.append(
                {
                    "row_id": idx,
                    "method": row["method"],
                    "problem": row["problem"],
                    "start_id": row["start_id"],
                    "status": row["status"],
                    "success": row["success"],
                    "trace": trace,
                }
            )
        csv_rows.append(row_copy)

    fieldnames = sorted({k for row in csv_rows for k in row.keys()})
    with (outdir / "level3_benchmark_results.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in csv_rows:
            writer.writerow(row)

    with (outdir / "level3_contract_traces.jsonl").open("w") as f:
        for item in traces:
            f.write(json.dumps(item, allow_nan=True) + "\n")

    with (outdir / "level3_benchmark_summary_by_method.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(method_summary[0].keys()))
        writer.writeheader()
        writer.writerows(method_summary)

    with (outdir / "level3_benchmark_summary_by_problem.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(pair_summary[0].keys()))
        writer.writeheader()
        writer.writerows(pair_summary)

    with (outdir / "level3_benchmark_results.json").open("w") as f:
        json.dump({"rows": rows, "method_summary": method_summary, "pair_summary": pair_summary}, f, indent=2)

    lines = []
    lines.append("# Level-III Benchmark Summary")
    lines.append("")
    lines.append("Root-case success excludes the deliberate no-root scalar test and is computed over cases attempted by each method.")
    lines.append(f"Every method call uses the same user-level evaluation budget: `{EVAL_BUDGET_UNITS}` total `F/J` calls.  All listed starts are projected outside the far-start norm floor before benchmarking.")
    lines.append("")
    lines.append("| Method | Root success | Median residual on root cases | Median budget used | Budget exhausted | Median nfev | Median njev | Median iter | Total rejected | Traps |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for s in sorted(method_summary, key=lambda x: (-x["root_success_rate"], x["median_nfev"])):
        lines.append(
            f"| {s['method']} | {s['root_successes']}/{s['root_cases']} ({100*s['root_success_rate']:.1f}%) "
            f"| {s['median_residual_root_cases']:.2e} | {s['median_budget_used']:.1f} | {s['budget_exhausted_cases']} "
            f"| {s['median_nfev']:.1f} | {s['median_njev']:.1f} "
            f"| {s['median_iters']:.1f} | {s['total_rejected']} | {s['stationary_traps']} |"
        )
    lines.append("")
    hybrid_methods = [
        s
        for s in method_summary
        if s["method"] == "l3_framework_hybrid" or s["method"].startswith("l3_hybrid_")
    ]
    if hybrid_methods:
        lines.append("## Hybrid Ablation Study")
        lines.append("")
        lines.append("| Method | Root success | Median residual | Median budget | Certified | Approx/plain | Budget/iter fail | Stationary/cert fail | Diverged/escape |")
        lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
        for s in sorted(hybrid_methods, key=lambda x: (-x["root_success_rate"], x["method"])):
            approx_plain = int(s["plain_roots"]) + int(s["approx_roots"])
            lines.append(
                f"| {s['method']} | {s['root_successes']}/{s['root_cases']} ({100*s['root_success_rate']:.1f}%) "
                f"| {s['median_residual_root_cases']:.2e} | {s['median_budget_used']:.1f} "
                f"| {s['certified_roots']} | {approx_plain} | {s['budget_or_iteration_failures']} "
                f"| {s['stationary_or_certificate_failures']} | {s['diverged_or_escape_failures']} |"
            )
        lines.append("")
    lines.append("## Terminal Declaration / Failure Taxonomy")
    lines.append("")
    lines.append("| Method | Certified | Root | Approx | Budget/iter | Stationary/cert | Diverged/escape | Box/exclusion | Branch exhausted | Other |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for s in sorted(method_summary, key=lambda x: (-x["root_success_rate"], x["method"])):
        lines.append(
            f"| {s['method']} | {s['certified_roots']} | {s['plain_roots']} | {s['approx_roots']} "
            f"| {s['budget_or_iteration_failures']} | {s['stationary_or_certificate_failures']} "
            f"| {s['diverged_or_escape_failures']} | {s['box_or_exclusion_outputs']} "
            f"| {s['branch_exhausted_outputs']} | {s['other_outputs']} |"
        )
    lines.append("")
    lines.append("## Per-Problem Median Residual")
    lines.append("")
    methods = sorted({r["method"] for r in rows})
    problems = sorted({r["problem"] for r in rows})
    lines.append("| Problem | " + " | ".join(methods) + " |")
    lines.append("|---|" + "|".join(["---:"] * len(methods)) + "|")
    pair_map = {(r["problem"], r["method"]): r for r in pair_summary}
    for p in problems:
        vals = []
        for m in methods:
            item = pair_map.get((p, m))
            vals.append("n/a" if item is None else f"{item['median_residual']:.1e}")
        lines.append("| " + p + " | " + " | ".join(vals) + " |")
    lines.append("")
    multibasin_rows = [
        r
        for r in rows
        if r.get("has_root", True) and "multibasin" in str(r.get("tags", ""))
    ]
    if multibasin_rows:
        lines.append("## High-Dimensional Multibasin / Multistationary Slice")
        lines.append("")
        lines.append("| Method | Root success | Median residual | Median budget used | Median nfev | Traps |")
        lines.append("|---|---:|---:|---:|---:|---:|")
        for method in sorted({r["method"] for r in multibasin_rows}):
            rs = [r for r in multibasin_rows if r["method"] == method]
            successes = [r for r in rs if r["success"]]
            traps = [r for r in rs if r["status"] == "stationary_nonroot"]
            lines.append(
                f"| {method} | {len(successes)}/{len(rs)} ({100.0 * len(successes) / max(len(rs), 1):.1f}%) "
                f"| {float(np.median([r['final_residual'] for r in rs])):.2e} "
                f"| {float(np.median([r.get('budget_used', r['nfev'] + r['njev']) for r in rs])):.1f} "
                f"| {float(np.median([r['nfev'] for r in rs])):.1f} | {len(traps)} |"
            )
        lines.append("")
    divergence_rows = [
        r
        for r in rows
        if r.get("has_root", True) and "nonglobal-divergence" in str(r.get("tags", ""))
    ]
    if divergence_rows:
        lines.append("## Non-Globalization Divergence Trap Slice")
        lines.append("")
        lines.append("| Method | Root success | Escaped/diverged | Median residual | Median x-norm | Median budget used |")
        lines.append("|---|---:|---:|---:|---:|---:|")
        for method in sorted({r["method"] for r in divergence_rows}):
            rs = [r for r in divergence_rows if r["method"] == method]
            successes = [r for r in rs if r["success"]]
            escaped = [r for r in rs if r["status"] in {"escaped_to_infinity", "diverged"}]
            lines.append(
                f"| {method} | {len(successes)}/{len(rs)} ({100.0 * len(successes) / max(len(rs), 1):.1f}%) "
                f"| {len(escaped)}/{len(rs)} "
                f"| {float(np.median([r['final_residual'] for r in rs])):.2e} "
                f"| {float(np.median([r['x_norm'] for r in rs])):.2e} "
                f"| {float(np.median([r.get('budget_used', r['nfev'] + r['njev']) for r in rs])):.1f} |"
            )
        lines.append("")
    lines.append("## Notes")
    lines.append("")
    trace_rows = [r for r in rows if int(r.get("certificate_accepts", 0) or 0) > 0]
    if trace_rows:
        total_accept_counts: Counter[str] = Counter()
        total_tried_counts: Counter[str] = Counter()
        for row in trace_rows:
            total_accept_counts.update(row.get("contract_accept_counts", {}) or {})
            total_tried_counts.update(row.get("contract_tried_counts", {}) or {})
        lines.append("## Contract Logging Summary")
        lines.append("")
        lines.append("| Candidate | Accepted contracts | Trial evaluations |")
        lines.append("|---|---:|---:|")
        for cand in sorted(set(total_accept_counts) | set(total_tried_counts)):
            lines.append(
                f"| {cand} | {int(total_accept_counts.get(cand, 0))} "
                f"| {int(total_tried_counts.get(cand, 0))} |"
            )
        lines.append("")
        by_method_contract = {}
        for method in sorted({r["method"] for r in trace_rows}):
            rs = [r for r in trace_rows if r["method"] == method]
            postrun_values = []
            for r in rs:
                try:
                    val = float(r.get("postrun_chi_bound", float("nan")))
                except (TypeError, ValueError):
                    val = float("nan")
                if np.isfinite(val):
                    postrun_values.append(val)
            by_method_contract[method] = {
                "accepted": int(sum(int(r.get("certificate_accepts", 0) or 0) for r in rs)),
                "E_sum": float(sum(float(r.get("contract_E_sum", 0.0) or 0.0) for r in rs)),
                "loss_sum": float(sum(float(r.get("contract_loss_sum", 0.0) or 0.0) for r in rs)),
                "actual_sum": float(sum(float(r.get("contract_actual_sum", 0.0) or 0.0) for r in rs)),
                "weight_sum": float(sum(float(r.get("contract_weight_sum", 0.0) or 0.0) for r in rs)),
                "median_postrun": float(np.median(postrun_values)) if postrun_values else float("nan"),
            }
        lines.append("| Method | Contract accepts | Sum E | Sum loss | Sum actual decrease | Sum weight | Median post-run chi bound |")
        lines.append("|---|---:|---:|---:|---:|---:|---:|")
        for method, item in sorted(by_method_contract.items()):
            postrun = "n/a" if not np.isfinite(item["median_postrun"]) else f"{item['median_postrun']:.2e}"
            lines.append(
                f"| {method} | {item['accepted']} | {item['E_sum']:.2e} "
                f"| {item['loss_sum']:.2e} | {item['actual_sum']:.2e} "
                f"| {item['weight_sum']:.2e} | {postrun} |"
            )
        lines.append("")
    lines.append("- Level-III variants use exact dense spectral envelopes in these experiments; evaluation errors are zero.")
    lines.append("- `Median post-run chi bound` is reported only for local solves with a single merit sequence; composite rows that merge homotopy, box, restart, or hybrid subcontexts are marked `n/a`.")
    lines.append("- Final residual and stationarity reports are direct diagnostic evaluations at the returned point, separate from the solver's charged `F/J` budget.  This prevents budget sentinels from being reported as mathematical residuals.")
    lines.append("- All original starts are deterministically projected outside `max(2.5, 0.45 sqrt(n))` in Euclidean norm; generic restart atlases no longer include the exact zero vector.")
    lines.append("- `multi_*` methods are classical solvers restarted from the same far-start deterministic atlas used by the framework; they expose how much improvement comes from restarts alone under the common budget.")
    lines.append("- `l3_framework_hybrid` is the integrated Level-III controller: it uses stage-reserved budgets for a cheap LM sprint, contracted radial probes, early far-seed LM probes, a short Level-III local portfolio, adaptive stationary-point escape, ranked deterministic far seeds, pseudo-arclength branch tracking, and finally box exclusion/Krawczyk certification under one residual/certificate ledger.")
    lines.append("- Contracted radial probes never insert the exact zero vector.  They screen and residual-rank small nonzero contractions of the original start or current incumbent, cap each radial local solve's stage budget, and are reported through the `radial_runs` and component-status fields.  The ablation row `l3_hybrid_no_radial` measures their contribution.")
    lines.append("- For high-dimensional cases (`n >= 30`), the framework reserves budget for later global layers, probes and ranks seed candidates before launching solves, prioritizes Krylov/LM candidates, and skips low-dimensional branch/box layers unless their assumptions are appropriate.")
    lines.append("- Pseudo-arclength methods now participate in every problem, including `n >= 100`, but their path and branch queues are capped and charged against the same `F/J` budget.")
    lines.append("- `zero_at_infinity_trap1` is a deliberate globalization counterexample: `F(x)=x/(1+x^2)` has the unique finite zero `x=0`, while the residual also tends to zero as `|x|` grows.  Residual-only stopping is therefore not accepted unless the returned point stays inside the finite search envelope.")
    lines.append("- The high-dimensional suite includes extended Rosenbrock-40, Broyden tridiagonal-60/120, Trig-50/120, nonlinear BVP-50/120, coupled sine chain-60, ill-scaled sine chain-160, coupled cubic multibasin-80, shifted coupled cubic multibasin-100, and coupled sine multibasin-120.")
    lines.append("- The multibasin stress tests place starts at exact or near nonzero least-squares stationary traps: constant `+/-1/sqrt(3)` for cubic double wells, shifted `0.37 +/- 1/sqrt(3)` for the shifted double well, and `pi/6` for the sine system.")
    lines.append("- The adaptive escape layer is only available to `l3_framework_hybrid`: after a nonzero stationary/certificate failure, it uses local near-null Jacobian directions and radial contraction probes to spend a few budget units on root-seeking escape channels.")
    lines.append("- `l3_certified_box` adds local box exclusion and sampled Krawczyk inclusion.  The benchmark functions do not provide symbolic interval extensions, so this is an interval-style enclosure with safety inflation rather than a proof assistant.")
    lines.append("- `l3_branch_pseudo_arclength` tracks the anchor homotopy `H_a(x,lambda)=lambda F(x)+(1-lambda)(x-a)` with a path-state queue and Krawczyk endpoint checks.")
    lines.append("- `excluded_no_root` means no root was certified in the searched local box, not in the whole mathematical domain unless that box is externally supplied as the full domain.")
    lines.append("- The no-root scalar case is included to expose stationary non-root traps; only the box layer attempts no-root exclusion.")
    (outdir / "level3_benchmark_summary.md").write_text("\n".join(lines) + "\n")


HARD_BUDGETS = (80, 120, 200, 350, 500)
HARD_BUDGET_PROBLEMS = (
    "broyden_tridiagonal60",
    "broyden_tridiagonal120",
    "trig50",
    "trig120",
    "ill_scaled_sine160",
    "nonlinear_bvp120",
    "zero_at_infinity_trap1",
)
HARD_ORACLE_PROBLEMS = (
    "broyden_tridiagonal120",
    "trig50",
    "trig120",
    "ill_scaled_sine160",
    "nonlinear_bvp120",
    "sine_multibasin120",
)


def clone_problem_with_jacobian(
    problem: Problem,
    suffix: str,
    jfun: Callable[[np.ndarray], np.ndarray],
    tags: str,
) -> Problem:
    return Problem(
        name=f"{problem.name}_{suffix}",
        n=problem.n,
        f=problem.f,
        j=jfun,
        starts=[np.asarray(start, dtype=float).copy() for start in problem.starts],
        has_root=problem.has_root,
        tags=f"{problem.tags} {tags}".strip(),
    )


def finite_difference_jacobian(problem: Problem, rel_step: float = 1.0e-6) -> Callable[[np.ndarray], np.ndarray]:
    def fd_j(x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, dtype=float)
        f0 = np.asarray(problem.f(x), dtype=float)
        J = np.empty((f0.size, x.size), dtype=float)
        for j in range(x.size):
            h = rel_step * max(1.0, abs(float(x[j])))
            xp = x.copy()
            xp[j] += h
            fp = np.asarray(problem.f(xp), dtype=float)
            J[:, j] = (fp - f0) / h
        return J

    return fd_j


def perturbed_jacobian(problem: Problem, noise_level: float = 3.0e-3) -> Callable[[np.ndarray], np.ndarray]:
    salt = 0.013 * (sum(ord(c) for c in problem.name) + problem.n)

    def noisy_j(x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, dtype=float)
        J = np.asarray(problem.j(x), dtype=float)
        rows = np.arange(1, J.shape[0] + 1, dtype=float)[:, None]
        cols = np.arange(1, J.shape[1] + 1, dtype=float)[None, :]
        phase = 0.173 * rows * (cols + 1.0) + 0.017 * float(np.sum(x)) + salt
        pattern = np.sin(phase)
        scale = max(float(np.linalg.norm(J, ord=np.inf)), 1.0) / max(math.sqrt(max(J.shape[1], 1)), 1.0)
        return J + noise_level * scale * pattern

    return noisy_j


def hard_oracle_problems(base_problems: list[Problem]) -> list[Problem]:
    base = {p.name: p for p in base_problems}
    out: list[Problem] = []
    for name in HARD_ORACLE_PROBLEMS:
        problem = base[name]
        out.append(
            clone_problem_with_jacobian(
                problem,
                "fdJ",
                finite_difference_jacobian(problem, rel_step=1.0e-6),
                "hard-oracle finite-difference-jacobian",
            )
        )
        out.append(
            clone_problem_with_jacobian(
                problem,
                "noisyJ",
                perturbed_jacobian(problem, noise_level=3.0e-3),
                "hard-oracle deterministic-jacobian-perturbation",
            )
        )
    return out


def selected_problems(base_problems: list[Problem], names: tuple[str, ...]) -> list[Problem]:
    by_name = {p.name: p for p in base_problems}
    return [by_name[name] for name in names]


def hard_budget_methods() -> list[tuple[str, Callable[[Problem, np.ndarray, int, EvalBudget], dict]]]:
    return [
        ("orig_lm", lambda p, x, sid, b: original_lm(p, x, sid, budget=b)),
        ("multi_lm", lambda p, x, sid, b: multistart_classic(p, x, sid, "multi_lm", budget=b)),
        ("l3_portfolio", lambda p, x, sid, b: l3_local(p, x, sid, "l3_portfolio", budget=b)),
        (
            "l3_framework_hybrid",
            lambda p, x, sid, b: l3_framework_hybrid(p, x, sid, budget=b, config=HybridConfig()),
        ),
        (
            "l3_hybrid_no_radial",
            lambda p, x, sid, b: l3_framework_hybrid(
                p,
                x,
                sid,
                budget=b,
                config=HybridConfig(method_name="l3_hybrid_no_radial", enable_radial=False),
            ),
        ),
        (
            "l3_hybrid_no_restarts",
            lambda p, x, sid, b: l3_framework_hybrid(
                p,
                x,
                sid,
                budget=b,
                config=HybridConfig(
                    method_name="l3_hybrid_no_restarts",
                    enable_early_seeds=False,
                    enable_restarts=False,
                ),
            ),
        ),
        (
            "l3_hybrid_no_branch",
            lambda p, x, sid, b: l3_framework_hybrid(
                p,
                x,
                sid,
                budget=b,
                config=HybridConfig(method_name="l3_hybrid_no_branch", enable_branch=False),
            ),
        ),
    ]


def hard_oracle_methods() -> list[tuple[str, Callable[[Problem, np.ndarray, int, EvalBudget], dict]]]:
    return [
        ("orig_lm", lambda p, x, sid, b: original_lm(p, x, sid, budget=b)),
        ("multi_lm", lambda p, x, sid, b: multistart_classic(p, x, sid, "multi_lm", budget=b)),
        ("l3_portfolio", lambda p, x, sid, b: l3_local(p, x, sid, "l3_portfolio", budget=b)),
        (
            "l3_framework_hybrid",
            lambda p, x, sid, b: l3_framework_hybrid(p, x, sid, budget=b, config=HybridConfig()),
        ),
        (
            "l3_hybrid_no_radial",
            lambda p, x, sid, b: l3_framework_hybrid(
                p,
                x,
                sid,
                budget=b,
                config=HybridConfig(method_name="l3_hybrid_no_radial", enable_radial=False),
            ),
        ),
    ]


def hard_policy_methods() -> list[tuple[str, Callable[[Problem, np.ndarray, int, EvalBudget], dict]]]:
    configs = [
        HybridConfig(method_name="hard_default"),
        HybridConfig(
            method_name="hard_radial_cap40",
            radial_stage_cap_low=30,
            radial_stage_cap_high=40,
            radial_stage_cap_very_high=45,
        ),
        HybridConfig(
            method_name="hard_radial_cap140",
            radial_stage_cap_low=70,
            radial_stage_cap_high=120,
            radial_stage_cap_very_high=140,
        ),
        HybridConfig(
            method_name="hard_restart_small",
            early_seed_max_high=1,
            restart_atlas_max_low=3,
            restart_atlas_max_high=4,
            restart_screen_selected_high=2,
            restart_screen_selected_very_high=2,
        ),
        HybridConfig(
            method_name="hard_restart_large",
            early_seed_max_high=3,
            restart_atlas_max_low=8,
            restart_atlas_max_high=14,
            restart_screen_selected_high=6,
            restart_screen_selected_very_high=5,
        ),
        HybridConfig(method_name="hard_reserve_low", budget_reserve_scale=0.55, budget_reserve_cap_fraction=0.25),
        HybridConfig(method_name="hard_reserve_high", budget_reserve_scale=1.45, budget_reserve_cap_fraction=0.65),
        HybridConfig(method_name="hard_no_radial", enable_radial=False),
        HybridConfig(method_name="hard_no_restarts", enable_early_seeds=False, enable_restarts=False),
    ]
    return [
        (
            cfg.method_name,
            (lambda cfg: (lambda p, x, sid, b: l3_framework_hybrid(p, x, sid, budget=b, config=cfg)))(cfg),
        )
        for cfg in configs
    ]


def run_hard_case(
    *,
    rows: list[dict],
    problem: Problem,
    x0: np.ndarray,
    sid: int,
    method_name: str,
    fn: Callable[[Problem, np.ndarray, int, EvalBudget], dict],
    budget_units: int,
    suite: str,
    oracle_model: str,
    policy: str,
) -> None:
    budget = EvalBudget(budget_units)
    row = fn(problem, x0, sid, budget)
    row = attach_budget_metadata(row, budget, x0)
    row["has_root"] = problem.has_root
    row["tags"] = problem.tags
    row["hard_suite"] = suite
    row["oracle_model"] = oracle_model
    row["policy"] = policy
    row["budget_units"] = budget_units
    rows.append(row)
    print(
        f"[hard:{suite}] {problem.name:30s} start={sid} {method_name:24s} "
        f"B={budget_units:3d} {row['status']:20s} r={row['final_residual']:.2e} "
        f"used={row['budget_used']:4d}/{row['eval_budget']}"
    )


def run_hard_experiments() -> list[dict]:
    rows: list[dict] = []
    base_problems = build_problems()
    budget_problems = selected_problems(base_problems, HARD_BUDGET_PROBLEMS)
    for budget_units in HARD_BUDGETS:
        for problem in budget_problems:
            for sid, x0 in enumerate(problem.starts):
                for method_name, fn in hard_budget_methods():
                    run_hard_case(
                        rows=rows,
                        problem=problem,
                        x0=x0,
                        sid=sid,
                        method_name=method_name,
                        fn=fn,
                        budget_units=budget_units,
                        suite="budget_sweep",
                        oracle_model="exactJ",
                        policy=method_name,
                    )

    for problem in hard_oracle_problems(base_problems):
        oracle_model = "fdJ" if problem.name.endswith("_fdJ") else "noisyJ"
        for sid, x0 in enumerate(problem.starts):
            for method_name, fn in hard_oracle_methods():
                run_hard_case(
                    rows=rows,
                    problem=problem,
                    x0=x0,
                    sid=sid,
                    method_name=method_name,
                    fn=fn,
                    budget_units=500,
                    suite="oracle_stress",
                    oracle_model=oracle_model,
                    policy=method_name,
                )

    policy_problems = selected_problems(base_problems, HARD_BUDGET_PROBLEMS)
    for problem in policy_problems:
        for sid, x0 in enumerate(problem.starts):
            for method_name, fn in hard_policy_methods():
                run_hard_case(
                    rows=rows,
                    problem=problem,
                    x0=x0,
                    sid=sid,
                    method_name=method_name,
                    fn=fn,
                    budget_units=350,
                    suite="policy_sensitivity",
                    oracle_model="exactJ",
                    policy=method_name,
                )
    return rows


def grouped_hard_summary(rows: list[dict], group_keys: tuple[str, ...]) -> list[dict]:
    groups: dict[tuple[str, ...], list[dict]] = {}
    for row in rows:
        key = tuple(str(row.get(k, "")) for k in group_keys)
        groups.setdefault(key, []).append(row)
    out: list[dict] = []
    for key, rs in sorted(groups.items()):
        root_cases = [r for r in rs if r.get("has_root", True)]
        successes = [r for r in root_cases if r.get("success", False)]
        terminal_counts = Counter(terminal_bucket(r) for r in rs)
        item = {k: v for k, v in zip(group_keys, key)}
        item.update(
            {
                "root_successes": len(successes),
                "root_cases": len(root_cases),
                "root_success_rate": len(successes) / max(len(root_cases), 1),
                "median_residual": float(np.median([r["final_residual"] for r in root_cases])) if root_cases else float("nan"),
                "median_budget_used": float(np.median([r.get("budget_used", r["nfev"] + r["njev"]) for r in rs])),
                "budget_exhausted": int(sum(bool(r.get("budget_exhausted", False)) for r in rs)),
                "certified_roots": int(terminal_counts.get("certified_root", 0)),
                "plain_roots": int(terminal_counts.get("root", 0)),
                "approx_roots": int(terminal_counts.get("approx_root", 0)),
                "budget_or_iteration_failures": int(terminal_counts.get("budget_or_iteration", 0)),
                "stationary_or_certificate_failures": int(terminal_counts.get("stationary_or_certificate", 0)),
                "diverged_or_escape_failures": int(terminal_counts.get("diverged_or_escape", 0)),
            }
        )
        out.append(item)
    return out


def write_summary_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_hard_outputs(rows: list[dict], outdir: Path) -> None:
    outdir.mkdir(exist_ok=True)
    traces = []
    csv_rows = []
    for idx, row in enumerate(rows):
        row_copy = dict(row)
        trace = row_copy.pop("contract_trace", [])
        if trace:
            traces.append(
                {
                    "row_id": idx,
                    "method": row["method"],
                    "problem": row["problem"],
                    "start_id": row["start_id"],
                    "status": row["status"],
                    "success": row["success"],
                    "hard_suite": row.get("hard_suite", ""),
                    "oracle_model": row.get("oracle_model", ""),
                    "policy": row.get("policy", ""),
                    "budget_units": row.get("budget_units", ""),
                    "trace": trace,
                }
            )
        csv_rows.append(row_copy)

    fieldnames = sorted({k for row in csv_rows for k in row.keys()})
    with (outdir / "hard_benchmark_results.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_rows)
    with (outdir / "hard_contract_traces.jsonl").open("w") as f:
        for item in traces:
            f.write(json.dumps(item, allow_nan=True) + "\n")

    budget_summary = grouped_hard_summary(
        [r for r in rows if r.get("hard_suite") == "budget_sweep"],
        ("budget_units", "method"),
    )
    oracle_summary = grouped_hard_summary(
        [r for r in rows if r.get("hard_suite") == "oracle_stress"],
        ("oracle_model", "method"),
    )
    policy_summary = grouped_hard_summary(
        [r for r in rows if r.get("hard_suite") == "policy_sensitivity"],
        ("policy",),
    )
    overall_summary = grouped_hard_summary(rows, ("hard_suite", "method"))
    write_summary_csv(outdir / "hard_budget_sweep_summary.csv", budget_summary)
    write_summary_csv(outdir / "hard_oracle_summary.csv", oracle_summary)
    write_summary_csv(outdir / "hard_policy_summary.csv", policy_summary)
    write_summary_csv(outdir / "hard_overall_summary.csv", overall_summary)

    with (outdir / "hard_benchmark_results.json").open("w") as f:
        json.dump(
            {
                "rows": rows,
                "budget_summary": budget_summary,
                "oracle_summary": oracle_summary,
                "policy_summary": policy_summary,
                "overall_summary": overall_summary,
            },
            f,
            indent=2,
            allow_nan=True,
        )

    lines = []
    lines.append("# Hard Level-III Benchmark Summary")
    lines.append("")
    lines.append("This file extends the baseline benchmark with deliberately harder tests: low-budget sweeps, finite-difference/noisy Jacobian oracles, and hybrid policy sensitivity.")
    lines.append("")
    lines.append("## Budget Sensitivity")
    lines.append("")
    lines.append("| Budget | Method | Root success | Median residual | Median budget used | Budget exhausted |")
    lines.append("|---:|---|---:|---:|---:|---:|")
    for s in sorted(budget_summary, key=lambda x: (int(x["budget_units"]), -x["root_success_rate"], x["method"])):
        lines.append(
            f"| {s['budget_units']} | {s['method']} | "
            f"{s['root_successes']}/{s['root_cases']} ({100*s['root_success_rate']:.1f}%) "
            f"| {s['median_residual']:.2e} | {s['median_budget_used']:.1f} | {s['budget_exhausted']} |"
        )
    lines.append("")
    lines.append("## Oracle Stress")
    lines.append("")
    lines.append("| Oracle | Method | Root success | Median residual | Median budget used | Budget exhausted |")
    lines.append("|---|---|---:|---:|---:|---:|")
    for s in sorted(oracle_summary, key=lambda x: (x["oracle_model"], -x["root_success_rate"], x["method"])):
        lines.append(
            f"| {s['oracle_model']} | {s['method']} | "
            f"{s['root_successes']}/{s['root_cases']} ({100*s['root_success_rate']:.1f}%) "
            f"| {s['median_residual']:.2e} | {s['median_budget_used']:.1f} | {s['budget_exhausted']} |"
        )
    lines.append("")
    lines.append("## Hybrid Policy Sensitivity")
    lines.append("")
    lines.append("| Policy | Root success | Median residual | Median budget used | Certified | Plain/approx | Budget/iter fail |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for s in sorted(policy_summary, key=lambda x: (-x["root_success_rate"], x["policy"])):
        plain_approx = int(s["plain_roots"]) + int(s["approx_roots"])
        lines.append(
            f"| {s['policy']} | {s['root_successes']}/{s['root_cases']} ({100*s['root_success_rate']:.1f}%) "
            f"| {s['median_residual']:.2e} | {s['median_budget_used']:.1f} "
            f"| {s['certified_roots']} | {plain_approx} | {s['budget_or_iteration_failures']} |"
        )
    lines.append("")

    radial_rows = [
        r
        for r in rows
        if str(r.get("method", "")).startswith(("l3_framework_hybrid", "hard_"))
        and int(r.get("radial_runs", 0) or 0) > 0
    ]
    lines.append("## Radial Probe Usage")
    lines.append("")
    lines.append("| Suite | Method | Rows using radial | Successes | Median radial runs | Median budget used |")
    lines.append("|---|---|---:|---:|---:|---:|")
    radial_groups: dict[tuple[str, str], list[dict]] = {}
    for row in radial_rows:
        radial_groups.setdefault((str(row.get("hard_suite", "")), str(row.get("method", ""))), []).append(row)
    for (suite, method), rs in sorted(radial_groups.items()):
        successes = [r for r in rs if r.get("success", False)]
        lines.append(
            f"| {suite} | {method} | {len(rs)} | {len(successes)} "
            f"| {float(np.median([int(r.get('radial_runs', 0) or 0) for r in rs])):.1f} "
            f"| {float(np.median([r.get('budget_used', r['nfev'] + r['njev']) for r in rs])):.1f} |"
        )
    lines.append("")

    failures = [r for r in rows if r.get("has_root", True) and not r.get("success", False)]
    lines.append("## Worst Unresolved Root Cases")
    lines.append("")
    lines.append("| Suite | Budget | Oracle | Method | Problem | Start | Status | Residual | Budget used |")
    lines.append("|---|---:|---|---|---|---:|---|---:|---:|")
    failures.sort(key=lambda r: (str(r.get("hard_suite", "")), str(r.get("method", "")), float(r.get("final_residual", float("inf")))))
    for row in failures[:60]:
        lines.append(
            f"| {row.get('hard_suite', '')} | {row.get('budget_units', '')} | {row.get('oracle_model', '')} "
            f"| {row['method']} | {row['problem']} | {row['start_id']} | {row['status']} "
            f"| {float(row['final_residual']):.2e} | {row.get('budget_used', row['nfev'] + row['njev'])} |"
        )
    lines.append("")
    lines.append("## Notes")
    lines.append("")
    lines.append("- Budget sweeps use the hardest exact-J root cases from the baseline suite and budgets 80, 120, 200, 350, and 500.")
    lines.append("- Oracle stress keeps the residual function exact but replaces the Jacobian by either a forward finite-difference Jacobian or a deterministic dense perturbation of the analytic Jacobian.")
    lines.append("- Policy sensitivity keeps the hard exact-J cases at budget 350 and varies radial stage caps, restart atlas size, and budget reservation scale.")
    lines.append("- The finite-difference Jacobian is counted as one charged Jacobian call, matching the black-box oracle accounting used by the rest of the benchmark; the table is therefore an algorithmic robustness stress, not a wall-clock finite-difference cost model.")
    (outdir / "hard_benchmark_summary.md").write_text("\n".join(lines) + "\n")


def main() -> None:
    rows = run_all()
    write_outputs(rows, (Path(__file__).resolve().parent / "benchmark_results_logged"))
    hard_rows = run_hard_experiments()
    write_hard_outputs(hard_rows, (Path(__file__).resolve().parent / "benchmark_results_logged"))


if __name__ == "__main__":
    main()
