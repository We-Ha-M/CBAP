# Run from the repository root: python checks/check_eval_counting_all_methods.py
import sys, copy, os, time, collections
sys.path.insert(0, '.')
from concurrent.futures import ProcessPoolExecutor
import run_level3_benchmarks_logged as drv

def lm3(name):
    return lambda p, x, sid, b: drv.l3_local(p, x, sid, name, budget=b)

METHODS = [
    ('orig_lm', lambda p, x, sid, b: drv.original_lm(p, x, sid, budget=b)),
    ('orig_krylov_lm', lambda p, x, sid, b: drv.original_lm(p, x, sid, krylov=True, budget=b)),
    ('l3_lm', lm3('l3_lm')),
    ('l3_krylov_lm', lm3('l3_krylov_lm')),
    ('l3_portfolio', lm3('l3_portfolio')),
    ('orig_pseudo_arclength', lambda p, x, sid, b: drv.pseudo_arclength_homotopy(p, x, sid, level3=False, max_path_steps=drv.HOMOTOPY_PATH_STEPS, budget=b)),
    ('l3_pseudo_arclength', lambda p, x, sid, b: drv.pseudo_arclength_homotopy(p, x, sid, level3=True, max_path_steps=drv.HOMOTOPY_PATH_STEPS, budget=b)),
    ('l3_branch_pseudo_arclength', lambda p, x, sid, b: drv.branch_pseudo_arclength_homotopy(p, x, sid, max_states=drv.BRANCH_MAX_STATES, max_total_steps=drv.BRANCH_MAX_STEPS, budget=b)),
    ('l3_certified_box', lambda p, x, sid, b: drv.l3_certified_box_search(p, x, sid, budget=b)),
    ('l3_framework_hybrid', lambda p, x, sid, b: drv.l3_framework_hybrid(p, x, sid, budget=b, config=drv.HybridConfig())),
]
PROBS = drv.build_problems()

def work(task):
    pi_, sid, mi = task
    p = PROBS[pi_]
    name, fn = METHODS[mi]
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
    try:
        row = fn(q, p.starts[sid], sid, b)
    except Exception as e:
        return (name, p.name, sid, 'ERR', repr(e)[:90])
    row = drv.attach_budget_metadata(row, b, p.starts[sid])
    return (name, p.name, sid, b.used, c['f'] + c['j'], bool(row['success']), bool(p.has_root))

if __name__ == '__main__':
    tasks = [(i, s, m) for i, p in enumerate(PROBS) for s in range(len(p.starts)) for m in range(len(METHODS))]
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        out = list(ex.map(work, tasks, chunksize=2))
    print('tasks', len(tasks), 'seconds', round(time.time() - t0))
    by = collections.defaultdict(list)
    for o in out:
        by[o[0]].append(o)
    for name, _ in METHODS:
        rows = by[name]
        err = [r for r in rows if r[3] == 'ERR']
        ok = [r for r in rows if r[3] != 'ERR']
        leak = [r for r in ok if r[3] != r[4]]
        over = [r for r in ok if r[4] > 500]
        print(f'{name:28s} runs {len(ok):3d} errors {len(err)} charged!=raw {len(leak):3d} raw>500 {len(over):3d} max_raw {max([r[4] for r in ok] or [0])}')
        for r in (err or leak)[:2]:
            print('   ', r)
