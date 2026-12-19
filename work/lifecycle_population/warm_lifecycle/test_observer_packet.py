"""Nine frozen model folds; real causal quote geometry plus exact edge cases."""
import os,sys,json,hashlib,time
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
BASE=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(BASE/'runtime/triple_ledger_cumulative'),str(BASE/'lifecycle_population')]
import numpy as np
from h02_reference_connection import freeze
from h06r4b_source import B,D as BD
from h06r4d_source import E,D as SD
from h06r4b_event_connection import grid,grid_scan
from warm_lifecycle.incremental_grid import witness
from warm_lifecycle.state_reuse import exact,install_hazard_prediction
from warm_lifecycle.observer_packet import Packet,predictors,STATS
from warm_lifecycle.mature_codec import Cache,STATS as CS
original_b,oldb=install_hazard_prediction(False);oldd=E['predict'];origbasis=original_b.__globals__['a'].basis
rng=np.random.default_rng(46221)
pins=json.loads((BASE/'native_profit_baseline/nine_month_tapes.json').read_text())
rows=[];total=0
for mo in range(1,10):
    p=max(BASE.rglob(f'month{mo:02}.bin'),key=lambda p:p.stat().st_size)
    assert p.stat().st_size==16*pins[str(mo)]['quotes']
    with p.open('rb') as stream:assert hashlib.file_digest(stream,'sha256').hexdigest()==pins[str(mo)]['sha256']
    q=np.memmap(p,freeze.Q,'r');xrows=[]
    for anchor in (len(q)//3,2*len(q)//3,len(q)-4000):
        f=anchor
        for _ in range(1000):
            end=min(len(q)-1,int(np.searchsorted(q['t'],int(q['t'][f])+30000,'right'))-1)
            gap=np.flatnonzero(np.diff(q['t'][f:end+1])>2000)
            if gap.size:end=f+int(gap[0])
            if end-f>=12:break
            f=max(f+1,end+1)
        else:raise AssertionError('no real causal fixture')
        for j in np.linspace(f+1,end,12,dtype='i4'):
            for side in (0,1):
                x,o,g=witness(q,f,side,int(j),grid,grid_scan,False)
                idx=np.flatnonzero(o[0]==j-f);assert idx.size==1
                k=int(idx[0]);xrows.append((x[:,k:k+1].copy(),int(g[0,k])))
    real=len(xrows)
    for g in range(6):
        for i in range(12):
            x=rng.normal(size=(1,1,40)).astype('f4')
            if i%3==0:x[0,0,:4]=[0.,-0.,1.,-1.]
            xrows.append((x,g))
    with np.load(BD/f'models_{mo}.npz') as bm,np.load(SD/f'models_{mo}.npz') as dm:
        models_b=dict(bm.items());models_d={m:(dm[m+'_surface'],dm[m+'_early']) for m in ('tick','structural') if m+'_surface' in dm}
    assert (bool(models_b),bool(models_d))==(mo>1,mo>1)
    start=STATS.copy();checks=0;ref_s=fast_s=0.
    for x,g in xrows:
        packet=Packet();b,d=predictors(oldb,oldd,lambda:packet,False)
        for i,(fn,mode) in enumerate(((origbasis,'uniform'),(origbasis,'joint'),(E['basis'],'tick'),(E['basis'],'structural'))):
            a=packet.get(x,i);v=fn(x.reshape(1,40),mode);exact(a,v,'shared geometry');checks+=a.size
        o=np.ones((1,1),'i4');gr=np.array([[g]],'i1')
        db=(x,o,gr,None,None,None,None,None);dd=(x,o,gr,None,None,None,None)
        # time independent event forecasts, including geometry creation; alternate order.
        packet=Packet()
        def ref():
            return [oldb(db,co,m) for m,co in models_b.items()]+[oldd(dd,co,m) for m,co in models_d.items()]
        def fast():
            return [b(db,co,m) for m,co in models_b.items()]+[d(dd,co,m) for m,co in models_d.items()]
        def timed(fn):
            t=time.perf_counter();out=fn();return out,time.perf_counter()-t
        if total%2:aa,at=timed(ref);bb,bt=timed(fast)
        else:bb,bt=timed(fast);aa,at=timed(ref)
        ref_s+=at;fast_s+=bt
        for a,v in zip(aa,bb):
            for p0,p1 in zip(a,v):exact(p0,p1,'independent forecast');checks+=p0.size
        total+=1
    if mo>1:
        for mode,co in models_b.items():
            for g in (np.array([[-1]],'i1'),np.array([[0,4]],'i1')):
                db=(rng.normal(size=(*g.shape,40)).astype('f4'),np.ones(g.shape,'i4'),g,None,None,None,None,None)
                for p0,p1 in zip(b(db,co,mode),oldb(db,co,mode)):exact(p0,p1,'B fallback')
        for mode,co in models_d.items():
            for g in (np.array([[-1]],'i1'),np.array([[0,4]],'i1')):
                dd=(rng.normal(size=(*g.shape,40)).astype('f4'),np.ones(g.shape,'i4'),g,None,None,None,None)
                for p0,p1 in zip(d(dd,co,mode),oldd(dd,co,mode)):exact(p0,p1,'D fallback')
    row=dict(month=mo,real_rows=real,edge_rows=len(xrows)-real,checked_fields=checks,reference_s=ref_s,candidate_s=fast_s,counters=dict(STATS-start));rows.append(row)
    print(json.dumps(row),flush=True)
# Codec exact key equality, expiry, hard limit, evictions and unchanged compressed output.
import zlib
cache=Cache(True,limit=8192,entries=16,interval=8)
for i in range(32):
    for j in range(32):
        raw=bytes([j%7])*((j%15)+1)*17
        assert cache.compress(raw,1)==zlib.compress(raw,1)
        assert cache.compress(raw,1)==zlib.compress(raw,1)
    cache.advance()
    assert cache.nbytes<=8192 and len(cache.data)<=16
assert not cache.data and CS["verified_hits"]==1024
print(json.dumps(dict(summary=dict(real_rows=sum(r['real_rows'] for r in rows),edge_rows=sum(r['edge_rows'] for r in rows),checked_fields=sum(r['checked_fields'] for r in rows),reference_s=sum(r['reference_s'] for r in rows),candidate_s=sum(r['candidate_s'] for r in rows),counters=dict(STATS),codec=dict(CS))),indent=None))
