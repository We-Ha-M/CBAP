# Benchmark Interpretation

This note summarizes what `run_level3_benchmarks.py` and
`benchmark_results/level3_benchmark_summary.md` actually demonstrate.

## 1. Implementation Layers

The script contains two distinct layers.

### Local Candidate-Contract Layer

The local layer is implemented by:

- `make_l3_candidate`
- `l3_solve_context`
- `l3_local`

`make_l3_candidate` turns a candidate step into a contract.  For a candidate
step \(s\), it computes:

\[
D_{\rm lin}=\|F\|^2-\|F+Js\|^2,
\]

\[
E_{\rm stat}=\rho\frac{\chi^2}{A},
\qquad
A=\|J\|_2^2+\mu,
\]

and

\[
E_\mu=\mu\|s\|^2.
\]

It then uses

\[
E=\max\{D_{\rm lin},E_{\rm stat},E_\mu,0\}
\]

and records the linear/model loss

\[
\ell_{\rm lin}
=
[E_{\rm stat}-D_{\rm lin}]_+
+
[E_\mu-D_{\rm lin}]_+.
\]

`l3_solve_context` ranks candidates by certified net progress per step size,
evaluates trial residuals, and accepts a candidate only if

\[
\phi(x_k)-\phi(x_k+s)
\ge
\eta(E-\ell_{\rm lin}).
\]

The implemented candidate families are:

- Newton line search;
- dense LM;
- Krylov LM;
- fallback Cauchy step.

This is already a working prototype of the candidate-contract interface.

### Global Controller Layer

The global layer is implemented by `l3_framework_hybrid`.  It combines:

- cheap LM sprint;
- early deterministic far-seed LM probes;
- short local Level-III portfolio;
- stationary-trap escape probes;
- ranked deterministic seed atlas;
- pseudo-arclength branch tracking;
- Krawczyk-style local inclusion;
- sampled box exclusion;
- stage-reserved budgets.

This layer is much stronger than the local portfolio.  It is a budgeted
root-search action controller rather than a single local globalization method.
Homotopy advances, branch spawning, restart launches, escape probes, and
Krawczyk tests should be viewed as action families parallel to local LM/Krylov
correction actions.

## 2. Aggregate Results

Every method receives the same user-level budget of 500 total \(F/J\) calls.
The main root-case summary is:

| Method | Root success | Median residual | Median budget | Budget exhausted | Traps |
|---|---:|---:|---:|---:|---:|
| `l3_framework_hybrid` | 58/62 (93.5%) | 2.93e-16 | 160.5 | 5 | 1 |
| `multi_lm` | 44/62 (71.0%) | 8.10e-10 | 92.5 | 7 | 13 |
| `multi_newton_armijo` | 42/62 (67.7%) | 9.43e-10 | 45.5 | 16 | 4 |
| `l3_certified_box` | 41/62 (66.1%) | 3.27e-15 | 343.0 | 23 | 0 |
| `multi_krylov_lm` | 41/62 (66.1%) | 3.13e-09 | 117.5 | 13 | 9 |
| `l3_portfolio` | 35/62 (56.5%) | 2.19e-09 | 26.0 | 18 | 10 |
| `orig_newton_armijo` | 30/62 (48.4%) | 4.42e-08 | 26.0 | 11 | 13 |
| `orig_lm` | 29/62 (46.8%) | 2.45e-07 | 31.5 | 2 | 28 |
| `orig_krylov_lm` | 28/62 (45.2%) | 6.22e-07 | 38.5 | 10 | 22 |

The important point is not just that the hybrid method wins.  The table shows
three separate effects:

1. single local methods have many stationary traps;
2. deterministic multistart greatly improves robustness;
3. the integrated hybrid still beats multistart by combining local portfolios
   with escape, homotopy, and certification modules.

## 3. Local Portfolio Findings

`l3_portfolio` succeeds on 35/62 root cases, compared with 29/62 for
single-start LM and 30/62 for single-start Newton Armijo.  It also has a much
smaller median residual than the single-start baselines.

However, `l3_portfolio` is not enough to solve root-recovery traps.  It still
has:

- 10 stationary traps;
- 18 budget-exhausted cases;
- 2 escaped-to-infinity cases.

The final accepted candidate distribution in the current logs is:

| Last candidate | Count |
|---|---:|
| `newton_ls` | 50 |
| `krylov` | 5 |
| `lm` | 5 |
| `fallback` | 2 |
| empty/failure | 4 |

This shows that the current local portfolio relies heavily on Newton line
search when it works.  For the paper, per-step logs should be added, because
the last candidate alone does not describe the full candidate history.

## 4. Hybrid Controller Findings

`l3_framework_hybrid` succeeds on 58/62 root cases and has no losses against
the listed local/classical baselines in the current result set.

Its stage distribution is:

| Hybrid stage | Count |
|---|---:|
| `fast_lm` | 35 |
| `early_seed1_lm` | 9 |
| `early_seed2_lm` | 8 |
| `fast_lm_near` | 4 |
| `box` | 4 |
| `branch_after_escape` | 2 |
| `unresolved` | 4 |

The unique wins over local/classical baselines occur on:

- `powell_singular4`;
- selected Broyden tridiagonal starts;
- `zero_at_infinity_trap1`.

These wins are not explained by local sufficient decrease alone.  They come
from root-oriented modules: early seed probes, branch search, certification,
and escape logic.

## 5. What the Problem Suite Tests

The benchmark suite is not a generic least-squares timing benchmark.  It is a
stress test for globalization and root recovery:

- Rosenbrock and Freudenstein-Roth test classical local/global behavior.
- Powell singular tests singular-root behavior.
- Broyden, BVP, coupled sine, and ill-scaled sine test high-dimensional
  structured problems.
- Cubic and sine multibasin systems place starts near nonzero stationary traps.
- `no_root_scalar` checks that stationarity is not mistaken for a root.
- `zero_at_infinity_trap1` checks that residuals tending to zero at infinity
  are not accepted as finite roots.

This suite strongly supports the conceptual separation:

\[
\text{least-squares stationarity}
\ne
\text{root recovery}
\ne
\text{global search}.
\]

## 6. Claims Supported by the Current Results

The current results support these claims:

1. A local correction-action portfolio improves robustness over single local
   methods.
2. A single local globalization mechanism is insufficient on multistationary
   and root-recovery traps.
3. Pure multistart improves success but still leaves failure modes.
4. Homotopy and box/Krawczyk modules solve different subsets of failures.
5. The integrated hybrid controller is robust because it deploys heterogeneous
   local and global actions under a common budget.

## 7. Claims Not Yet Fully Supported

The current results do not yet fully support these stronger claims:

1. Matrix-free scalability.  The current experiments use dense Jacobian
   matrices and dense spectral envelopes.
2. Sharp a posteriori stationarity certificates.  The code does not yet record
   per-step \(E_k\), \(\ell_k\), \(A_k\), \(\rho_k\), or \(W_N\).
3. The value of certificate screening versus heuristic candidate selection.
   An ablation without contract screening is needed.
4. The separate contribution of each hybrid action family.  Ablations are
   needed: no restarts, no escape probes, no branch, no box, no budget
   reservation.

## 8. Recommended New Tables

For the JSC paper, add:

1. Per-step candidate counts:
   `newton_ls`, `lm`, `krylov`, `fallback`, failed candidate trials.

2. Contract strength table:
   median \(E_k\), median \(E_k-\ell_k\), median actual decrease,
   median \(A_k\), median Krylov retained fraction \(\rho_k\).

3. Post-run bound table:
   actual final \(\min\chi\) versus the certified bound
   \[
   \left(
   \frac{\phi(x_0)-\phi(x_N)+L_N}{\eta W_N}
   \right)^{1/2}.
   \]

4. Hybrid ablation table:
   full hybrid, no restarts, no escape, no branch, no box, no budget
   reservation.

5. Runtime and evaluation-cost table:
   separate charged \(F\), charged \(J\), trial residual evaluations, and
   linear solves.
