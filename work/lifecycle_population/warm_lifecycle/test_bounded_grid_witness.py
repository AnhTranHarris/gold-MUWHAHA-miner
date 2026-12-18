"""Mature causal prefix observer qualification, not trading-performance replay.

Use original H06R4B observe body on real chronological quote trajectories near
1/3, 2/3 and end of each complete month. Independent fresh observer owners;
same original every-71st-event witness schedule. Fixture fills are engineering
anchors, not actual executed trades or policy-selected entries.
"""
import os,sys,json,hashlib,time
from pathlib import Path
from collections import Counter
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
BASE=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(BASE/'runtime/triple_ledger_cumulative'),str(BASE/'lifecycle_population')]
import numpy as np
from h02_reference_connection import freeze
import h06r4b_event_connection as m
from warm_lifecycle.incremental_grid import STATS,exact,ptr,witness
from warm_lifecycle.bounded_grid_witness import install
original=m.HazardEvent.observe;install(False);fast=m.HazardEvent.observe
pins=json.loads((BASE/'native_profit_baseline/nine_month_tapes.json').read_text())
def build(q,month,bank):
    h=m.HazardEvent.__new__(m.HazardEvent);h.month=month;h.q=q;h.cutoff=len(q)
    h.bank=bank;h.e=m.OBS_GRID.make(ptr(q),len(q));assert h.e
    h.events={};h.res={};h.trades={};h.routes=Counter();h.error=None;h.calls=0;h.last=-1;h.prefix_checks=0
    return h
def anchors(q):
    ts=q['t'];n=len(q);events=[]
    for tid,target in enumerate((n//3,2*n//3,n-4000)):
        f=int(target)
        for _ in range(1000):
            end=min(n-1,int(np.searchsorted(ts,int(ts[f])+30000,'right'))-1)
            gap=np.flatnonzero(np.diff(ts[f:end+1])>2000)
            if gap.size:end=f+int(gap[0])
            if end-f>=36:break
            f=max(f+1,end+1)
            if f>=n-37:raise AssertionError(('no valid fixture trajectory',target))
        else:raise AssertionError(('no valid fixture window',target))
        jj=np.unique(np.linspace(f+1,end,36,dtype='i4'))
        assert len(jj)==36
        for j in jj:
            for s in (0,1):
                marks=(q['b'][f:j+1]-q['a'][f]-2 if s==0 else q['b'][f]-q['a'][f:j+1]-2)
                events.append((tid,f,s,int(j),tid%2,1,0,int(marks.max()),int(marks.min())))
    assert len(events)==216 and all(a[3]<=b[3] for a,b in zip(events,events[1:]))
    return events
def run(fn,q,mo,bank,events):
    h=build(q,mo,bank)
    try:
        t=time.perf_counter()
        for args in events:assert fn(h,*args),h.error
        elapsed=time.perf_counter()-t
        assert h.calls==len(events) and h.error is None
        return h,elapsed
    except BaseException:h.close();raise
def compare(a,b):
    assert a.events.keys()==b.events.keys() and a.routes==b.routes and a.trades==b.trades and a.prefix_checks==b.prefix_checks and a.calls==b.calls
    fields=0
    for k,e in a.events.items():
        other=b.events[k];assert e.keys()==other.keys()
        for key,v in e.items():
            w=other[key]
            if key=='x':exact((v,),(w,));fields+=v.size
            elif key=='forecasts':
                assert v.keys()==w.keys()
                for name,arrs in v.items():exact(arrs,w[name]);fields+=sum(x.size for x in arrs)
            else:assert v==w,(k,key)
    return fields
rows=[];direct=[]
for mo in range(1,10):
    p=max(BASE.rglob(f'month{mo:02}.bin'),key=lambda p:p.stat().st_size)
    assert p.stat().st_size==16*pins[str(mo)]['quotes']
    with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==pins[str(mo)]['sha256']
    q=np.memmap(p,freeze.Q,'r');events=anchors(q)
    # Neither receiver is even given access beyond the last test frontier.
    q=q[:events[-1][3]+1];bank=m.immutable_npz(m.D/f'models_{mo}.npz')
    for repeat in range(2):
        STATS.clear()
        first,second=(original,fast) if (mo+repeat)%2==0 else (fast,original)
        a,at=run(first,q,mo,bank,events);b,bt=run(second,q,mo,bank,events)
        try:
            c,z,ct,zt=(a,b,at,bt) if first is original else (b,a,bt,at)
            fields=compare(c,z);stats=dict(STATS)
            assert stats['witness_calls']==4 and stats['original_prefix_quote_records_reconstructed']==sum(events[k][3]+1 for k in range(0,len(events),71))
            rows.append(dict(month=mo,repeat=repeat,events=len(events),coordinates_exact=fields,control_s=ct,candidate_s=zt,speedup=ct/zt,stats=stats))
        finally:a.close();b.close()
    # The two timings use identical witness ordinals. Directly compare every
    # unique mature physical-prefix witness byte-for-byte once, outside timing.
    STATS.clear()
    for k in range(0,len(events),71):
        _,f,side,j,*_=events[k]
        witness(q,f,side,j,m.grid,m.grid_scan,verify=True)
    assert STATS['witness_full_prefix_exact']==4
    direct.append(dict(month=mo,stats=dict(STATS)))
print(json.dumps(dict(pairs=rows,direct_unique_witnesses=direct,summary=dict(events=sum(a['events'] for a in rows),coordinates_exact=sum(a['coordinates_exact'] for a in rows),witness_calls=sum(a['stats']['witness_calls'] for a in rows),unique_witnesses_exact=sum(a['stats']['witness_full_prefix_exact'] for a in direct),full_prefix_rows=sum(a['stats']['original_prefix_quote_records_reconstructed'] for a in rows),bounded_prefix_rows=sum(a['stats']['bounded_prefix_quote_records_reconstructed'] for a in rows),control_s=sum(a['control_s'] for a in rows),candidate_s=sum(a['candidate_s'] for a in rows),faster_pairs=sum(a['speedup']>1 for a in rows),median_speedup=float(np.median([a['speedup'] for a in rows])))),indent=2))
