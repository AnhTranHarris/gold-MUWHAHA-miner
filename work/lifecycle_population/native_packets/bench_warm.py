"""Order-reversed source-packet timing on captured features with all warm bundles.
This is a specialist-only test, not a chronological account simulation.
"""
import os,sys,json,itertools,time,hashlib
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ.setdefault('TL_PACKET_TRANSPORT','direct')
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(D.parent),str(W),str(D.parent/'speed9'),str(D.parent.parent/'native_profit_baseline/wu10')]
import numpy as np
from frozen_accel import install as install_frozen
install_frozen()
from native_dispatch import _deep
_deep.configure_stack(np.column_stack,False);_deep.configure_clip(np.clip)
np.column_stack=_deep.column_stack;np.clip=_deep.clip
from v19_source import OriginalV19
from v20_source import OriginalV20
from coop_compute import fast as C
from stage_exact import install_one
from native_packets import fast as F
def owner():
    a,b=OriginalV19(),OriginalV20()
    for v in (a,b):install_one(v,False)
    C.install_v19(a);C.install_v20(b)
    return a,b
p=owner();q=owner()
for v in q:F.install_one(v,False)
f19=np.load(W/'v19_fixture_capture.npz');f20=np.load(W/'v20_fixture_capture.npz');r19=f19['stage'];r20=f20['stage']
parents=list(itertools.product((-1,0,1),repeat=2));cases=[]
for m in range(2,10):
    for i,j in enumerate(np.linspace(0,len(r19[0])-1,24,dtype=int)):
        origin=m*100000+i*10;dt=1767225600000+i*3001;parent=np.array(parents[i%9],'i4')
        for k in range(3):
            args=(m,origin,origin+k,k,dt,dt+k*500+(i%3)*100,dt+k*700+50,i%4,i%2,parent)
            cases.append(((*args,r19[k,j]['x']),(*args,r20[k,j]['x'],f20['reg'][j],f20['passage'][j] if k==0 else np.full(104,np.nan,'f4'))))
def run(owners,direct):
    a,b=owners;h=hashlib.sha256();elapsed=0.
    dest_a=(np.empty(854,'f8'),np.empty(48,'i4'),np.empty(48,'f4'));dest_b=(np.empty(696,'f8'),np.empty(40,'i4'),np.empty(40,'f4'))
    for aa,bb in cases:
        t=time.perf_counter()
        if direct:F.frame_into(a,aa,dest_a);F.frame_into(b,bb,dest_b);x,y=dest_a,dest_b
        else:x,y=a.stage(*aa),b.stage(*bb)
        elapsed+=time.perf_counter()-t
        for h1 in (*x,*y):h.update(h1.tobytes())
    assert not a.origin and not b.wait
    return dict(seconds=elapsed,packet_count=2*len(cases),packets_per_s=2*len(cases)/elapsed,sha256=h.hexdigest())
runs=[]
for tag,owners,direct in [('reference',p,False),('native',q,F.DIRECT),('native',q,F.DIRECT),('reference',p,False)]:
    res=run(owners,direct);runs.append(dict(mode=tag,**res));print(runs[-1],flush=True)
assert len({x['sha256'] for x in runs})==1
reference=sum(x['seconds'] for x in runs if x['mode']=='reference');candidate=sum(x['seconds'] for x in runs if x['mode']=='native')
r=dict(scope='Warm frozen source packets only, captured features across bundles 2–9, original model heads and all three stages. Timings exclude initialization and checksum calculation; not quote or trade throughput.',runs=runs,reference_seconds=reference,candidate_seconds=candidate,speedup=reference/candidate,exact_packets=True,native=F.receipt())
(D/('warm_packet_bench.json' if F.DIRECT else 'warm_allocated_packet_bench.json')).write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
