"""Differential engineering tests, no trading or future quote labels."""
import os,sys,json,time
from pathlib import Path
D=Path(__file__).resolve().parents[1]
W=D.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(W),str(D.parent/'c42/c42'),str(D.parent/'native_profit_baseline/wu02'),str(D/'speed4')]
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
import numpy as np
from v9_prefix import install
import v9_exact
from v9_source import ROW
import surface_exact as s
rng=np.random.default_rng(20261217)
def test_prefix():
    old=v9_exact.Stream;install();new=v9_exact.Stream
    n=512;r=np.zeros(n,ROW);r['dt']=np.arange(n)*125+1_800_000_000_000;r['t']=r['dt']+10
    r['p']=rng.normal(size=r['p'].shape).astype('f4');r['valid']=1;r['y']=rng.integers(-150,151,r['y'].shape)
    static=rng.normal(size=(n,40));parent=rng.integers(-1,2,(n,2),dtype='i4');paths=rng.integers(-100,100,(n,2,4),dtype='i4')
    a=old(8);b=new(8);checks=0
    for i in range(1,n):
        if i%29==0:static[i//2,0]+=1
        if i%37==0:r['y'][0,0]+=1
        if i%47==0:static[i//2,1]=-0.
        if i%53==0:static[i//2,2]=np.nan
        if i%59==0:r['p'][0,0]*=-1
        x=(r[:i+1],parent[:i+1],static[:i+1],paths[:i+1])
        ca=a.changed(*x);cb=b.changed(*x);assert ca==cb,(i,ca,cb)
        if ca:a=old(8);b=new(8)
        a.n=b.n=i;a.remember(*x,i);b.remember(*x,i);checks+=1
    # Growth without changes, large exact comparison and append.
    N=100000;rr=np.zeros(N+1,ROW);rr['t']=rr['dt']=np.arange(N+1)*100
    pp=np.zeros((N+1,2),'i4');zz=rng.normal(size=(N+1,40));yy=np.zeros((N+1,2,4),'i4')
    A=old(8);B=new(8);start=40000;A.n=B.n=start
    A.remember(rr[:start+1],pp[:start+1],zz[:start+1],yy[:start+1],start)
    B.remember(rr[:start+1],pp[:start+1],zz[:start+1],yy[:start+1],start)
    def bench(v):
        t=time.perf_counter()
        for j in range(start+1,start+101):
            x=(rr[:j+1],pp[:j+1],zz[:j+1],yy[:j+1]);assert not v.changed(*x);v.n=j;v.remember(*x,j)
        return time.perf_counter()-t
    a0=bench(A);b0=bench(B)
    return dict(prefix_cases=checks,reference_seconds=a0,native_prefix_seconds=b0,speedup=a0/b0)
def test_surface():
    q=np.zeros(1,dtype=[('t','i8'),('b','i4'),('a','i4')]);gates={f'{m}_{r}':float(v) for m in s.s.MODES for r,v in zip(s.s.ROLES,[0,10,25,50,100])}
    cases=[];frozen=0
    for i in range(1200):
        x=rng.normal(size=(1,1,40)).astype('f4');x[:,:,1]=rng.choice(np.array([0,.2,.5,.9,27999/30000,28000/30000,29000/30000],'f4'));g=np.array([[i%6]],'i1');o=np.array([[i%51]],'i4')
        d=(x,o,g,np.zeros((1,1),'i4'),None,None,None)
        p=rng.normal(size=(1,1,7,2,6)).astype('f4')*60
        p[...,1:4]=np.clip(p[...,1:4],0,1);p[...,4]=np.maximum(p[...,4],0);p[...,5]=rng.choice(np.array([.95999,.96,.96001,.96999,.97,.97001,1.],'f4'),size=p[...,5].shape)
        ep=rng.choice(np.array([-1,0,25,25.000002,50,100,101],'f4'),size=(1,1,2));pred={m:(p,ep) for m in s.s.MODES}
        cases.append((q,0,d,pred,gates))
    for m in range(2,10):
        model=s.s.immutable_npz(s.s.D/f'models_{m}.npz');gates=json.loads((s.s.D/f'gates_{m}.json').read_text())
        for i in range(24):
            x=rng.normal(scale=.3,size=(1,1,40)).astype('f4');x[:,:,1]=i/30;g=np.array([[i%6]],'i1');o=np.array([[i+1]],'i4');d=(x,o,g,np.array([[i]],'i4'),None,None,None)
            pred={mode:s.s.E['predict'](d,(model[mode+'_surface'],model[mode+'_early']),mode) for mode in s.s.MODES if mode+'_surface' in model}
            cases.append((q,0,d,pred,gates));frozen+=1
    t=time.perf_counter();a=[s.original(*c) for c in cases];orig=time.perf_counter()-t
    t=time.perf_counter();b=[s.choices(*c) for c in cases];native=time.perf_counter()-t
    for i,(v,w) in enumerate(zip(a,b)):np.testing.assert_array_equal(v,w,err_msg=str(i))
    return dict(surface_cases=len(cases),frozen_model_cases=frozen,original_seconds=orig,native_seconds=native,speedup=orig/native)
print(json.dumps(dict(**test_prefix(),**{f'surface_{k}':v for k,v in test_surface().items()},all_exact=True),indent=2))
