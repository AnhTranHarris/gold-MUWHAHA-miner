"""Exact original source-side observed-prefix contracts for every source month.
Not a claim of full native-month or MT5 qualification. No fitting.
"""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from pathlib import Path
from types import SimpleNamespace
import gc,json,numpy as np
from h06r4r_pretraining import EconomicSource,RaceSource,R,CONFIGS
from h06r4q_pretraining import scan,NA
from h06r4r_observed_consumer import ObservedDispatch
from h06r4r_complete_calibration import _ORIGINAL,original_requests
from r99_r61_ordinary_consumers import LANES
W=Path(__file__).resolve().parent;raw=W.parent/'tl_range05_scratch/raw'
rows=[]
for month in range(1,10):
    src=EconomicSource(RaceSource(raw/f'month{month:02}.bin',month));q=src.q;gap=src.gap
    disp=ObservedDispatch(SimpleNamespace(source=src,histories={k:() for k in LANES}));f,s,r,_,_=src.race.population(CONFIGS[0]);counts=dict(month=month,active_trace=not src.race.trace.fallback,paths=0,prefixes=0,coordinates=0,requests=0,cold_start_reference_absent=0)
    for side in (0,1):
        candidates=np.flatnonzero(s==side)[:128];xx,oo,yy=scan(q,gap,f[candidates],s[candidates],r[candidates],False);assert np.all(yy==NA)
        use=np.flatnonzero((oo>0).sum(axis=1)>=3)[:2];assert len(use)==2
        for j in use:
            ix=candidates[j];fill=int(f[ix]);full=oo[j,oo[j]>0];x=xx[j,oo[j]>0];counts['paths']+=1
            for end in (0,len(full)-1):
                off=full[:end+1];prefix=q[:fill+int(off[-1])+1];n=len(off);out=disp.observed((1,side,-1,0),fill,len(prefix));np.testing.assert_array_equal(out['events'],fill+off)
                basis=R['design'](x[:n]);np.testing.assert_array_equal(out['basis'],basis);counts['coordinates']+=basis.size;counts['prefixes']+=1
                z=dict(f=f[ix:ix+1],s=s[ix:ix+1],ix=np.array([ix],'i4'),i=np.zeros(n,'i4'),off=off,r=np.array([-1],'i4'),g=(side*3+x[:n,11]).astype('i1'),basis=basis)
                z['trace'],_=R['trace'](prefix,z,month) # original selected-side assertion intact
                if month==1:
                    assert out['reference'] is None;counts['cold_start_reference_absent']+=1;continue
                ap,sp=src.forecasts(z)
                for key,a in [('actual_hazard',ap),('source_hazard',sp)]:np.testing.assert_array_equal(out['reference'][key],a);counts['coordinates']+=a.size
                for mode,v in out['reference']['modes'].items():
                    feature=_ORIGINAL['feats'](z,mode,ap,sp);score=_ORIGINAL['policy'](z,mode,ap,sp,src.bank.get(mode,{}));np.testing.assert_array_equal(v['features'],feature);np.testing.assert_array_equal(v['scores'],score);counts['coordinates']+=feature.size+score.size
                    for role,val in original_requests(z,score,src.gates,mode).items():np.testing.assert_array_equal(v['requests'][role],val);counts['requests']+=len(val)
    rows.append(counts);print(counts,flush=True);del src,q,gap,disp;gc.collect()
result=dict(status='PASS_SOURCE_OBSERVED_PREFIX_9_MONTHS',rows=rows,fit_called=False,authority_changed=False,scope='four original selected R99 source paths per month; direct original prefix source comparisons, not native event runs')
(W/'h06r4r_event_source_months_receipt.json').write_text(json.dumps(result,indent=2)+'\n')
