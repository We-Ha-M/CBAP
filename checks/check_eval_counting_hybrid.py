# Run from the repository root: python checks/check_eval_counting_hybrid.py
import sys, copy, os
sys.path.insert(0, '.')
from concurrent.futures import ProcessPoolExecutor
import run_level3_benchmarks_logged as drv
PROBS = drv.build_problems()

def work(task):
    i, sid = task
    p = PROBS[i]
    c = {'f': 0, 'j': 0}
    def f(x, _f=p.f):
        c['f'] += 1
        return _f(x)
    def j(x, _j=p.j):
        c['j'] += 1
        return _j(x)
    q = copy.copy(p)
    object.__setattr__(q, 'f', f)
    object.__setattr__(q, 'j', j)
    b = drv.EvalBudget(drv.EVAL_BUDGET_UNITS)
    row = drv.l3_framework_hybrid(q, p.starts[sid], sid, budget=b, config=drv.HybridConfig())
    row = drv.attach_budget_metadata(row, b, p.starts[sid])
    return (p.name, sid, b.used, c['f'] + c['j'], row['nfev'] + row['njev'], bool(row['success']), bool(p.has_root), float(row['final_residual']))

if __name__ == '__main__':
    tasks = [(i, s) for i, p in enumerate(PROBS) for s in range(len(p.starts))]
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        out = list(ex.map(work, tasks, chunksize=2))
    roots = [o for o in out if o[6]]
    print('starts', len(out), 'charged==raw==nfev+njev', all(o[2] == o[3] == o[4] for o in out), 'max raw', max(o[3] for o in out))
    print('root successes', sum(o[5] for o in roots), 'of', len(roots), 'residual<=1e-8', sum(o[7] <= 1e-8 for o in roots))
    for o in out:
        if o[0] in ('broyden_tridiagonal60', 'broyden_tridiagonal120') and o[1] in (1, 2):
            print(o)
