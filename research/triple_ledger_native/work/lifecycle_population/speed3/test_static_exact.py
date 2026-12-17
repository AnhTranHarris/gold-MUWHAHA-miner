import sys,time,json,ast
from pathlib import Path
import numpy as np
from static_exact import density_last,apply_many,install_v10,install_v17,install_v18
W=Path(__file__).resolve().parents[2]/'runtime/triple_ledger_cumulative';sys.path.insert(0,str(W))
from v10_source import OriginalV10,ROW
from v17_source import OriginalV17
rng=np.random.default_rng(61)
v=OriginalV10(W/'original_v10')
dt=np.cumsum(rng.integers(0,2000,100000,dtype='i8'))
dt[20:22]=dt[20]
dt.sort()
orig=v.density(dt)
assert np.array_equal(orig[-1:],density_last(dt))
checks=0
for end in [1,2,3,20,100,256,1000,10000,100000]+rng.integers(4,100000,size=80).tolist():
    # Original returned row is identical to full chronological prefix.
    assert orig[end-1:end].tobytes()==density_last(dt[:end]).tobytes(),end
    checks+=1
def bench(fn,n=25):
    t=time.perf_counter()
    for _ in range(n):fn()
    return (time.perf_counter()-t)/n
p=bench(lambda:v.density(dt)[-1:]);q=bench(lambda:density_last(dt))
# Differential frozen V10 and V17 on all test months (not market grading).
v17=OriginalV17()
original_v10=v.static;original_v17=v17.static
rows=np.zeros(100,ROW);rows['dt']=dt[:100];rows['p'][:]=rng.random(rows['p'].shape).astype('f4')
parent=np.zeros((100,4),'f4');parent[:,::2]=rng.integers(-1,2,(100,2));parent[:,1::2]=rng.random((100,2))
checks10=checks17=0
cases=[]
for m in range(1,10):
    X=rng.normal(size=(1,520));V9=rng.normal(size=(1,1020));geo=rng.normal(size=(1,94)).astype('f4')
    g=rng.normal(size=(1,72)).astype('f4');top=rng.normal(size=(1,84)).astype('f4');htf=rng.normal(size=(1,84)).astype('f4');pop=[m%4]
    cases.append((m,X,V9,geo,g,top,htf,pop,original_v10(m,rows,parent,X,V9,geo),original_v17(m,g,top,htf,pop)))
install_v10(v);install_v17(v17)
for m,X,V9,geo,g,top,htf,pop,a,b in cases:
    assert a.tobytes()==v.static(m,rows,parent,X,V9,geo).tobytes(),m
    assert b.tobytes()==v17.static(m,g,top,htf,pop).tobytes(),m
    checks10+=1;checks17+=1
f=next(n for n in ast.parse((W/'original_v18/research.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='apply')
scope={'np':np};exec(compile(ast.Module(body=[f],type_ignores=[]),'<original apply>','exec'),scope);old=scope['apply']
arms=0
for base in (-1,0,1):
    for k in range(100):
        x=rng.normal(size=11).astype('f4');th=rng.normal(size=(11,2))
        if k%10==0:th[:4]=np.inf;x[4:7]=np.nan
        a=[int(old(np.array([base],'i1'),np.array([s]),t)[0]) for s,t in zip(x,th)]
        assert a==apply_many(base,x,th)
        arms+=11
print(json.dumps(dict(density_cases=checks,density_original_s=p,density_native_s=q,density_speedup=p/q,v10_month_cases=checks10,v17_month_cases=checks17,v18_arm_checks=arms,all_exact=True),indent=2))
