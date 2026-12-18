"""Exact natural/forced grid replay and independent bounded reconstruction
at early and late real quote frontiers in every pinned decision month.
"""
from pathlib import Path
import sys,json,hashlib,time
import numpy as np
BASE=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(BASE/'runtime/triple_ledger_cumulative'))
sys.path.insert(0,str(BASE/'lifecycle_population'))
from h02_reference_connection import freeze
import h06r4b_event_connection as m
import h06r4d_source as surface
from warm_lifecycle.incremental_grid import State,exact,initialized,ptr,witness,receipt,build_surface
pins=json.loads((BASE/'native_profit_baseline/nine_month_tapes.json').read_text())
out=[];global_fast=build_surface(surface.E['predict'])
for month in range(1,10):
    p=max(BASE.rglob(f'month{month:02}.bin'),key=lambda p:p.stat().st_size)
    assert p.stat().st_size==16*pins[str(month)]['quotes']
    with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==pins[str(month)]['sha256']
    q=np.memmap(p,freeze.Q,'r');ts=q['t'];n=len(q)
    e=m.OBS_GRID.make(ptr(q),len(q));assert e
    state=State(e)
    calls=forecasts=prefix_checks=0;oa=ob=wa=wb=0.
    frozen=surface.immutable_npz(surface.D/f'models_{month}.npz')
    try:
        for sequence,target in enumerate((100,n//2,n-4000)):
            # Choose a physically available 30s contiguous trajectory.
            f=int(target)
            for _ in range(200):
                end=int(np.searchsorted(ts,int(ts[f])+30000,'right'))-1
                end=min(end,n-1)
                gap=np.flatnonzero(np.diff(ts[f:end+1])>2000)
                if gap.size:end=f+int(gap[0])
                if end-f>=16:break
                f=max(f+1,end+1)
                if f>=n-20:raise AssertionError(('no valid window',month,target))
            else:raise AssertionError(('no valid window',month,target))
            frontiers=np.unique(np.linspace(f+1,end,min(16,end-f),dtype='i4'))
            for j in frontiers:
                for side in (0,1):
                    ref=initialized()
                    t=time.perf_counter();assert m.OBS_GRID.observed_grid(e,f,side,int(j),*map(ptr,ref));oa+=time.perf_counter()-t
                    t=time.perf_counter();got=state.read(sequence,f,side,int(j));ob+=time.perf_counter()-t
                    exact(got,ref);calls+=1
                    ix=np.flatnonzero(got[1][0]==j-f);assert len(ix)==1
                    l=int(ix[0])
                    if j==frontiers[-1]:
                        t=time.perf_counter();old=m.grid.make(ptr(q),int(j)+1);assert old
                        try:expected=m.grid_scan(old,[f],[side],[int(j)-f],False)[:3]
                        finally:m.grid.destroy(old)
                        wa+=time.perf_counter()-t
                        t=time.perf_counter();actual=witness(q,f,side,int(j),m.grid,m.grid_scan);wb+=time.perf_counter()-t
                        exact(actual,expected);exact(actual,got);prefix_checks+=1
                        d=(got[0][:,l:l+1],got[1][:,l:l+1],got[2][:,l:l+1],None,None,None,None)
                        for mode in surface.MODES:
                            if mode+'_surface' not in frozen:continue
                            model=(frozen[mode+'_surface'],frozen[mode+'_early'])
                            exact(global_fast(d,model,mode),surface.E['predict'](d,model,mode));forecasts+=1
        stats=state.stats()
        assert stats['calls']==calls and stats['maximum_age_ms']<=30000 and stats['peak_states']<=2
        assert stats['expired_states']>=4
        out.append(dict(month=month,calls=calls,full_prefix_witnesses=prefix_checks,surface_forecasts=forecasts,original_grid_seconds=oa,incremental_grid_seconds=ob,full_prefix_witness_seconds=wa,bounded_witness_seconds=wb,stats=stats))
    finally:state.close();m.OBS_GRID.destroy(e)
print(json.dumps(dict(folds=out,aggregate=receipt()),indent=2))
