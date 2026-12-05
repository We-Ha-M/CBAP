# Run from the repository root: python checks/hybrid_stage_summary.py
import csv, collections, re
csv.field_size_limit(10**9)
rows = list(csv.DictReader(open('benchmark_results_logged/level3_benchmark_results.csv')))
h = [r for r in rows if r['method'] == 'l3_framework_hybrid']
root = [r for r in h if r['has_root'] == 'True']
res = [float(r['final_residual']) for r in root]
print('hybrid rows', len(h), 'root rows', len(root), 'success', sum(r['success'] == 'True' for r in root), 'residual<=1e-8', sum(x <= 1e-8 for x in res), 'residual<=1e-6', sum(x <= 1e-6 for x in res))
print('status', dict(collections.Counter(r['status'] for r in root)))
print('stage', dict(collections.Counter(re.sub(r'[0-9]+', '', r['hybrid_stage']) for r in root)))
calls = lambda r: int(float(r['nfev'])) + int(float(r['njev']))
print('max calls', max(calls(r) for r in h), 'budget_used==calls', all(calls(r) == int(float(r['budget_used'])) for r in h))
for r in h:
    if r['problem'] in ('broyden_tridiagonal60', 'broyden_tridiagonal120') and r['start_id'] in ('1', '2'):
        print(r['problem'], r['start_id'], r['nfev'], r['njev'], r['budget_used'], r['status'], r['hybrid_stage'], r['final_residual'])
