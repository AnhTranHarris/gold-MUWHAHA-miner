"""Deterministic edge fixtures against exact existing source owners, not training.
R5 predecessor quote windows use a small view of the original pinned tape;
features here are constructed to stress boundary conditions, not market statistics.
"""
import os,sys,hashlib,json
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ['TL_SOURCE_PACKET_PARITY']='1'
D=Path(__file__).resolve().parent; W=D.parent.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(D.parent),str(W),str(D.parent.parent/'native_profit_baseline/wu04')]
import numpy as np
from r5cde_source import OriginalR5CDE
from v4_source import OriginalV4
from v7_source import OriginalV7
from r5_basis import Basis
from native_source_packets import fast as F
rng=np.random.default_rng(172026)
q=np.asarray(np.memmap(W.parent/'tl_range05_scratch/raw/month01.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:2048])
a=OriginalR5CDE(W/'original_v3');raw_original=a.calculate;a.basis=Basis(a.basis);old=a.calculate;F.install_r5(a)
v=OriginalV4(W/'original_v4');oldv=v.calculate;F.install_v4(v)
raw_byte_matches=0;raw_numeric_matches=0;causal_checks=0
for j,f in enumerate((1,2,4,8,16,32,64,65,128,511,1024,2048)):
    x=rng.normal(0,1,(1,234)).astype('f4')
    for k in range(12):x[0,16*k+2:16*k+6]=rng.uniform(0,5,4);x[0,16*k+8:16*k+10]=rng.uniform(0,1,2)
    x[0,225]=1 if j%2==0 else 31.3;x[0,2]=np.float32(-0.) if j%2==0 else x[0,2]
    aa,bb=(a.calculate(x,q,[f],ext) for ext in (False,True));
    for ext,got in ((False,aa),(True,bb)):
        r=old(x,q,[f],ext);F.check(got,r,'R5 previous vector basis')
        # Original unaccelerated formula independent of the qualified vector adapter.
        basis=a.basis;a.basis=basis.old
        try:ref=raw_original(x,q,[f],ext)
        finally:a.basis=basis
        assert np.array_equal(got,ref);raw_numeric_matches+=1;raw_byte_matches+=int(got.tobytes()==ref.tobytes())
        if f<len(q):
            changed=np.array(q);changed['b'][f:]+=100000;changed['a'][f:]+=100000;F.check(a.calculate(x,changed,[f],ext),got,'R5 causal future mutation');causal_checks+=1
    r1=rng.normal(0,1,(1,4)).astype('f4');r3=rng.normal(0,1,(1,6)).astype('f4');r4=rng.normal(0,1,(1,8)).astype('f4');parent=(r1[:,1::2]+4*r1[:,::2]);extra=a.calculate_extra(x,q,[f],parent,bb)
    args=(x,r1,r3,r4,aa,bb,extra,[f-1]);out=v.calculate(*args);F.check(out,oldv(*args),'V4 fixture')
    if j==0:
        # Preserve fallback on strided layouts. No partial packet gets substituted.
        xx=np.repeat(x,2,axis=1)[:,::2];assert not xx.flags.c_contiguous
        F.check(a.calculate(xx,q,[f]),aa,'R5 strided');F.check(v.calculate(xx,*args[1:]),out,'V4 strided')
        # Pipeline remains the original independent sklearn validation pathway.
        F.check(v.calculate(*args,use_pipeline=True),oldv(*args,use_pipeline=True),'V4 pipeline')
# Use captured V6 ancestor fields plus controlled market geometry/side states.
v7=OriginalV7(W/'original_v7');before=v7.calculate;F.install_v7(v7)
z=np.load(W/'v7_parent_trace.npz')['v6'];counts={}
for i,j in enumerate(np.linspace(0,len(z)-1,27,dtype=int)):
    x=np.ascontiguousarray(z[j:j+1],dtype='f8');x=x.copy()
    for k,s in ((10,i%3-1),(8,(i//3)%3-1)):
        x[0,460+k*4]=s;x[0,461+k*4]=(-1 if i%2 else 1)
    raw=rng.uniform(-1,1,(1,30));geo=rng.normal(0,.5,(1,192)).astype('f4')
    result=v7.calculate(raw,x,geo);F.check(result,before(raw,x,geo),'V7 side edge');
    if i==0:
        g=np.repeat(geo,2,axis=1)[:,::2];F.check(v7.calculate(raw,x,g),result,'V7 layout fallback')
r=F.receipt();print(json.dumps(r),flush=True);assert r['calls']['r5_fallback']==1 and r['calls']['v4_fallback']==2 and r['calls']['v7_fallback']==1
r.update(scope='Constructed causal/boundary features with actual January predecessor quote view and captured V6 parent fields; not performance evidence',r5_raw_formula_numeric=raw_numeric_matches,r5_raw_formula_bytes=raw_byte_matches,r5_future_mutation_checks=causal_checks,all_side_combinations=9)
(D/'fixture.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
