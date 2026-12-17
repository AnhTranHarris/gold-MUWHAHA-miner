"""Engineering QC only: compare untouched source policy, real causal Coinexx
event geometry/frozen model forecasts, and stressed threshold/memory cases.
No trading results, training fit, or label reads."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import ast,ctypes as C,json,time
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from hazard_exact import MODES,ROLES,NAMES,GATE_NAMES,candidate
W=Path(__file__).resolve().parents[2]/'runtime/triple_ledger_cumulative'
D=W/'original_h06r_cycle4b'
def definitions(path,names,scope):
    src=path.read_text();nodes=[n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert len(nodes)==len(names)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),scope)
    return {n:scope[n] for n in names}
basis=definitions(next((W/'original_h06r_dependencies').glob('*CYCLE4A*'))/'run.py',('basis',),dict(np=np))['basis']
B=definitions(D/'run.py',('predict','policy'),dict(np=np,a=SimpleNamespace(basis=basis),NA=-1000000000,INF=2147483647,A=6,S=64))
def ro(a):a.setflags(write=False);return a
original=definitions(W/'h06r4b_policy_runtime.py',('choices',),dict(np=np,ROLES=ROLES,MODES=MODES,NAMES=NAMES,B=B,NA=-1000000000,ro=ro))['choices']
fast=candidate(original)
rng=np.random.default_rng(20261217)
cases=[]
# Original scanner, physically bounded native event row, no target data.
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);P=C.c_void_p;I=C.c_int
grid=C.CDLL(str(W/'h06r4b_observed_grid.so'))
grid.make.argtypes=[P,I];grid.make.restype=P
grid.destroy.argtypes=[P];grid.destroy.restype=None
grid.observed_grid.argtypes=[P,I,C.c_int8,I,P,P,P];grid.observed_grid.restype=I
real=0
for month in range(2,10):
    bank=dict(np.load(D/f'models_{month}.npz'))
    gates=json.loads((D/f'gates_{month}.json').read_text());memory=np.load(D/f'memory_{month-2}.npy') if month>2 else None
    q=np.memmap(W.parent/'tl_range05_scratch/raw'/f'month{month:02}.bin',Q,'r')[:45000]
    handle=grid.make(q.ctypes.data,len(q));assert handle
    count=0
    try:
        for f in range(200,44000,300):
            j=min(f+17,len(q)-1)
            if q['t'][j]-q['t'][f]>27000 or np.max(np.diff(q['t'][f:j+1]))>2000:continue
            for side in (0,1):
                x=np.zeros((1,64,40),'f4');o=np.full((1,64),-1,'i4');g=np.full((1,64),-1,'i1')
                assert grid.observed_grid(handle,f,side,j,x.ctypes.data,o.ctypes.data,g.ctypes.data)
                idx=np.flatnonzero(o[0]==j-f)
                if len(idx)!=1:continue
                k=int(idx[0]);xx=x[:,k:k+1];oo=o[:,k:k+1];gg=g[:,k:k+1];mark=int(q['b'][j]-q['a'][f]-2 if side==0 else q['b'][f]-q['a'][j]-2)
                d=(xx,oo,gg,None,None,None,None,np.array([[mark]],'i4'))
                e=dict(x=xx[0,0].copy(),event=j,fill=f,g=int(gg[0,0]),mark=mark,forecasts={m:B['predict'](d,bank[m],m) for m in MODES if m in bank})
                cases.append((e,gates,memory))
                # Also exercise every role actively at thresholds used by original calibration.
                alt={k:float(rng.choice([0,10,25,50,100])) for k in GATE_NAMES}
                cases.append((e,alt,memory));count+=1
            if count>=40:break
    finally:grid.destroy(handle)
    assert count>=10,(month,count)
    real+=count
# Stress threshold boundaries, ties, all six groups and both actual/memory scopes.
for i in range(1600):
    x=rng.normal(size=40).astype('f4');x[1]=rng.choice(np.array([0,.1,.2,.5,23999/30000,24000/30000,26000/30000,28000/30000,.99],'f4'))
    p=rng.choice(np.array([0,.04999999,.05,.05000001,.19999999,.2,.20000002,.5,.8,1.],'f4'),(1,1,6,4))
    delta=rng.choice(np.array([-1e6,-25,0,10,24.999998,25,25.000002,50,100],'f4'),(1,1,6))
    early=np.array([[rng.choice(np.array([-25,0,25,25.000002,50,50.000004,100],'f4'))]],'f4')
    e=dict(x=x,event=i%51,fill=0,g=i%6,mark=0,forecasts={m:(early,p,delta) for m in MODES})
    gates={k:float(rng.choice([0,10,25,50,100,1e9])) for k in GATE_NAMES}
    memory=np.zeros((6,6,6),'f8');memory[...,0]=rng.choice([0,1,299,300,10000],size=(6,6));memory[...,2:4]=rng.normal(size=(6,6,2))*memory[...,:1]
    cases.append((e,gates,memory if i%3 else None))
# Native fallback checked with unsupported age or datatype.
e,g,m=cases[-1];x=e['x'].copy();x[1]=-.1;cases.append((dict(e,x=x),g,m))
t=time.perf_counter();a=[original(*c) for c in cases];before=time.perf_counter()-t
t=time.perf_counter();b=[fast(*c) for c in cases];after=time.perf_counter()-t
for i,(v,w) in enumerate(zip(a,b)):
    np.testing.assert_array_equal(v,w,err_msg=f'case {i}');assert not w.flags.writeable
print(json.dumps(dict(cases=len(cases),real_causal_coinexx_events=real,original_protected_model_months=list(range(2,10)),exact_role_outputs=sum(x.size for x in a),reference_seconds=before,optimized_seconds=after,speedup=before/after,all_exact=True,scope='engineering policy kernel only; no full runtime or trade grading'),indent=2))
