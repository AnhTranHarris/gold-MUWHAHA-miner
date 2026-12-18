import os,sys,json
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ['TL_COOPERATIVE_PARITY']='1'
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative';sys.path[:0]=[str(D.parent),str(W)]
import numpy as np
from native_cooperative_packets import fast as F
from r5cde_source import OriginalR5CDE
from v6_source import OriginalV6
from v18_source import OriginalV18,Buffer
rng=np.random.default_rng(182026)
a=OriginalR5CDE(W/'original_v3');F.install_cde(a)
for i in range(30):
    x=rng.normal(size=(1,234)).astype('f4');x[0,34:38]=rng.uniform(0,5,4);x[0,225]=rng.uniform(0,80)
    p=rng.normal(size=(1,2)).astype('f4');b=rng.normal(size=(1,383)).astype('f4');a.calculate_extra(x,None,[1],p,b)
    if i==0:a.calculate_extra(np.repeat(x,2,axis=1)[:,::2],None,[1],p,b)
print('CDE',F.receipt(),flush=True)
v=OriginalV6(W/'original_v6',W/'original_v4',W/'original_v5');F.install_v6(v)
for i in range(36):
    raw=rng.uniform(-1,1,(1,30));raw[0,21:23]=rng.uniform(-10,10,2);raw[0,29]=i%24
    x=rng.normal(size=(1,228)).astype('f4');q=rng.normal(size=(1,210)).astype('f4');d=rng.normal(size=(1,180)).astype('f4')
    v.calculate(raw,x,q,d)
    if i==0:v.calculate(raw,np.repeat(x,2,axis=1)[:,::2],q,d)
print('V6',F.receipt(),flush=True)
v=OriginalV18();oracle=F.install_v18(v)
v.all=Buffer(4);v.buff=[Buffer(4),Buffer(4)]
# deterministic market-feature stress fixtures (not trade performance);
# chronological matured label injection at +35s; no future access in inference
pending=[];i=0
for m in range(1,10):
    for j in range(36):
        dt=1000000+i*5000;t=dt+25
        while pending and pending[0][0]<=dt:
            _,d,y=pending.pop(0);v.teach(d,y)
        p=np.array([j%3-1,j//3%3-1],'i4')
        g=rng.normal(0,.7,1340);x=rng.normal(0,.8,96).astype('f4')
        v.received(m,i,dt,t,i%4,p,g,x);pending.append((dt+35000,i,rng.integers(-1,2,3,dtype='i4')));i+=1
    print('V18 month',m,F.receipt(),flush=True)
while pending:
    _,d,y=pending.pop(0);v.teach(d,y)
assert v.all.cap>=324 and all(b.cap>=216 for b in v.buff)
r=F.receipt();r.update(scope='Constructed finite inputs, nine month bundles, independent BUY/SELL and absent parent, buffer resizing and delayed teach. No performance inference.',v18_buffer_capacity=v.all.cap,month_bundles=9,parent_combinations=9)
(D/'fixture.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r),flush=True)
