"""Real event identities only as QC stimuli, calculate each forecast from received quotes."""
from pathlib import Path
import os,sys,time,json,hashlib
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
D=Path(__file__).resolve().parent; W=D.parent.parent;R=W/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(R),str(W/'hold_wu01'),str(W/'hold_wu03'),str(D)]
import numpy as np
from protected_port import Prefix,FastHoldPort
from hold_port import A,M
from shared_hold import SharedSource,STATS,tail_extract
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
def owner(q,m,prefix):
    h=FastHoldPort.__new__(FastHoldPort);h.q=q;h.m=m;h.prefix=prefix;h.last=-1;h.pre=None
    h.mod=dict(np.load(A.D/f'model_{m}.npz'));h.pm=dict(np.load(A.D/f'persist_model_{m}.npz'));h.m9=dict(np.load(M.D/f'model_{m}.npz'))
    return h
def hash_packet(z):
    h=hashlib.sha256()
    for k,v in sorted(z.items()):
        h.update(k.encode());h.update(str(v.dtype).encode());h.update(str(v.shape).encode());h.update(v.tobytes())
    return h.digest()
def fixture(m):
    ref=json.loads((W/'hold_wu03'/f'm{m:02}_60000_protected_1024.json').read_text())['ln']
    q=np.memmap(R.parent/'tl_range05_scratch/raw'/f'month{m:02}.bin',QT,'r')[:60000]
    events=sorted((r[4],t,r[2],r[3],r[0]) for t,n in enumerate(('hold','corrective_hold')) for r in ref[n]['rows'])
    def run(opt,expected=None):
        prefix=Prefix(len(q));owners=[owner(q,m,prefix) for _ in range(2)]
        shared=SharedSource()
        if opt:
            for o in owners:shared.register(o)
        st=time.perf_counter();out=[]
        for j,t,f,s,family in events:
            z=shared.forecast(owners[t],f,s,j,family) if opt else owners[t].forecast(f,s,j,family)
            d=hash_packet(z)
            if expected is not None and d!=expected[len(out)]:raise AssertionError((m,j,t,f,s,family))
            out.append(d)
        return out,time.perf_counter()-st
    STATS.clear();old,ta=run(False);new,tb=run(True,old)
    assert old==new
    return {'month':m,'events':len(events),'buy':sum(e[3]==0 for e in events),'sell':sum(e[3]==1 for e in events),'hft9':sum(e[4]==9 for e in events),'reference_s':ta,'candidate_s':tb,'speedup':ta/tb,'packets_exact':True,'stats':dict(STATS),'digest':hashlib.sha256(b''.join(old)).hexdigest()}
def geometry():
    q=np.memmap(R.parent/'tl_range05_scratch/raw/month08.bin',QT,'r')[:60000]
    rng=np.random.default_rng(20261218);checks=0
    for f in rng.integers(100,59500,size=180):
        for s in (0,1):
            for j in (int(f)+1,int(f)+20,int(f)+300):
                ff=np.array([f],'i4');ss=np.array([s],'i1')
                a=A.P.H.extract(q[:j+1],ff,ss,False);b=tail_extract(q[:j+1],ff,ss)
                valid=len(a['o']) and a['o'][-1]==j-f
                assert bool(len(b['o']))==bool(valid),(f,s,j)
                if valid:assert a['x'][-1:].tobytes()==b['x'].tobytes(),(f,s,j)
                checks+=1
    return checks
if __name__=='__main__':
    result={'geometry_checks':geometry(),'months':[fixture(m) for m in (2,8)]}
    print(json.dumps(result,indent=2),flush=True)
