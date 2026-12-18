"""Exact geometry, ownership, static outputs, all frozen folds; no market training."""
import os,sys,json,time
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
D=Path(__file__).resolve().parent;L=D.parent;R=L.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(R),str(L)]
import numpy as np
from v12_source import OriginalV12
from v13_source import OriginalV13
from v14_source import OriginalV14
from v16_source import OriginalV16
from warm_lifecycle.feature_packet_reuse import install_one,STATS,eq,native
from warm_lifecycle import formation_reuse as form
from native_dispatch.fast import install_stack
import native_dispatch.fast as nd
from native_dispatch import _deep
nd.native=_deep;install_stack();_deep.configure_clip(nd.ORIGINAL_CLIP);np.clip=_deep.clip
rng=np.random.default_rng(169221);owners={n:t() for n,t in ((12,OriginalV12),(13,OriginalV13),(14,OriginalV14),(16,OriginalV16))}
def event(n,m,k,rows=1):
    def a(w):
        x=rng.normal(size=(rows,w)).astype('f4')
        if k%5==0:x.flat[::7]=-0.;x.flat[1::11]=np.nextafter(np.float32(0),np.float32(-1))
        if k%7==0:x.flat[::13]=np.float32(9)
        return x
    pop=rng.integers(0,4,rows,dtype='i4')
    if n==12:return m,pop,a(160).reshape(rows,2,80),a(60)
    if n==13:return m,pop,rng.integers(0,64,rows,dtype='i4'),a(52)
    if n==14:return m,pop,rng.integers(0,4096,rows,dtype='i4'),a(72)
    return m,a(140),rng.integers(0,512,(rows,2),dtype='i4'),rng.integers(-1,2,(rows,2),dtype='i1')
def run(o,events):
    t=time.perf_counter()
    for x in events:o.static(*x)
    return time.perf_counter()-t
benchmark={}; mode=sys.argv[1] if len(sys.argv)>1 else 'test'
for n,o in owners.items():
    original=o.static
    if n in (13,14):
        os.environ['TL_FEATURE_PACKET_REUSE']='0'
        getattr(form,'install'+str(n))(o,False)
        parent=o.static
        o.static=original
        if n==13:o.incremental=type(o).incremental.__get__(o,type(o))
    else:parent=original
    def candidate_install(verify):
        if n in (13,14):
            os.environ['TL_FEATURE_PACKET_REUSE']='1'
            getattr(form,'install'+str(n))(o,verify)
        else:install_one(o,n,verify)
    events=[event(n,m,k) for m in range(1,10) for k in range(36 if mode=='test' else 48)]
    if mode=='test':
        candidate_install(True)
        for x in events:o.static(*x)
        for m in (1,3,8):
            x=event(n,m,0,3);eq(o.static(*x),parent(*x),(n,'multirow'))
        # Outputs own their own memory: a later call cannot mutate old output.
        x=events[0];first=o.static(*x);saved=first.tobytes();o.static(*events[-1]);assert first.tobytes()==saved
        print(n,'all frozen folds, multirow fallback, independent ownership passed',flush=True)
    else:
        candidate_install(False);candidate=o.static
        for x in events:eq(candidate(*x),parent(*x),(n,'bench'))
        times=[]
        for i in range(4):
            if i%2==0:o.static=parent;p=run(o,events);o.static=candidate;q=run(o,events)
            else:o.static=candidate;q=run(o,events);o.static=parent;p=run(o,events)
            times.append(dict(control_s=p,candidate_s=q,gain_pct=100*(p/q-1),events=len(events)))
        benchmark[str(n)]=dict(pairs=times,median_gain_pct=float(np.median([a['gain_pct'] for a in times])))
if mode=='test':print(json.dumps(dict(feature=dict(STATS),formation=dict(form.STATS)),indent=2))
else:print(json.dumps(benchmark,indent=2))
