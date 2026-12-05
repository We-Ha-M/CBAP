# Run from the repository root: python checks/check_r2_box_examples.py
import sys,types,traceback
sys.path.insert(0,'.')
import numpy as np
import run_level3_benchmarks_logged as drv
try:
    p=lambda x:x*x*(1-x*x)**2
    dp=lambda x:2*x*(1-x*x)*(1-3*x*x)
    def mk(f,j):
        return types.SimpleNamespace(name='ce',n=1,f=lambda a:np.array([f(float(a[0]))]),j=lambda a:np.array([[j(float(a[0]))]]),has_root=True,tags='')
    P1=mk(lambda x:1-64/9*p(x),lambda x:-64/9*dp(x))
    P2=mk(lambda x:x-32/9*p(x),lambda x:1-32/9*dp(x))
    box=drv.SearchBox(np.array([0.0]),np.array([1.0]),0)
    c1=drv.EvalContext(P1,None)
    print('F1 exclusion lower bound on [-1,1]:',drv.box_exclusion_bound(c1,box),' F1(1/2)=',P1.f(np.array([0.5])))
    c2=drv.EvalContext(P2,None)
    print('F2 Krawczyk report:',drv.krawczyk_inclusion(c2,box),' F2(0),F2(1/2)=',P2.f(np.array([0.0])),P2.f(np.array([0.5])))
except Exception:
    traceback.print_exc()
