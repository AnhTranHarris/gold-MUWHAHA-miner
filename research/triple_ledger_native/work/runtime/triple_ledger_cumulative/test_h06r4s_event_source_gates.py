"""Original 4S changed-request branches on exact source prefixes.
Archive decisions identify the diagnostic population only; no outcomes are
passed to the live inference. No native account trade claim.
"""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from pathlib import Path
from types import SimpleNamespace
import gc,json,numpy as np
from h06r4r_pretraining import EconomicSource,RaceSource,CONFIGS
from h06r4r_observed_consumer import ObservedDispatch
from h06r4s_pretraining import S4
from h06r4s_event_connection import selected_requests
from r99_r61_ordinary_consumers import LANES
W=Path(__file__).resolve().parent;raw=W.parent/'tl_range05_scratch/raw';rows=[]
for month in range(1,10):
    src=EconomicSource(RaceSource(raw/f'month{month:02}.bin',month));disp=ObservedDispatch(SimpleNamespace(source=src,histories={k:() for k in LANES}));f,s,r,_,_=src.race.population(CONFIGS[0]);report=dict(month=month,profit=0,loss=0,cooperation=0,prior_prefix_checks=0,absent_trace=0,cold_start=0)
    with np.load(S4/f'changes_{month}.npz',allow_pickle=False) as changes:
        for name,field in [('ledger_race_profit','profit'),('trace_race_loss','loss'),('cooperation','cooperation')]:
            p=CONFIGS[0]+'_'+name
            if p+'_index' not in changes.files:continue
            idx,req=changes[p+'_index'],changes[p+'_request']
            for side in (0,1):
                picks=np.flatnonzero(s[idx]==side)[:4]
                for k in picks:
                    j=int(idx[k]);off=int(req[k]);fill=int(f[j]);assert 0<off<r[j]
                    out=disp.observed((1,side,-1,0),fill,fill+off+1);a=selected_requests(out['reference'],True);assert a[name]==off,(month,side,name,fill,a,off);report[field]+=1
                    if fill+off>fill+1:
                        earlier=disp.observed((1,side,-1,0),fill,fill+off)
                        if earlier['reference'] is not None:
                            b=selected_requests(earlier['reference'],True);assert b[name]==-1,(month,name,fill,b);report['prior_prefix_checks']+=1
    if month==1:
        j=0;fill=int(f[j]);side=int(s[j]);cut=int(np.searchsorted(src.q['t'],src.q['t'][fill]+1000))+1;out=disp.observed((1,side,-1,0),fill,cut);assert out['reference'] is None and dict(selected_requests(None,True))==dict(reference=-1,ledger_race_profit=-1,trace_race_loss=-1,cooperation=-1);report['cold_start']=1
    # Other original schedules have no trace-loss authority. Select actual
    # source identities absent from R99 broad and verify explicit unavailability.
    ff,ss,rr,_,_=src.race.population(CONFIGS[1]);keep=~np.isin(ff,f)
    for k in np.flatnonzero(keep)[:12]:
        fill=int(ff[k]);side=int(ss[k]);cut=int(np.searchsorted(src.q['t'],src.q['t'][fill]+1000))+1
        if cut>len(src.q):continue
        out=disp.observed((1,side,-1,0),fill,cut)
        if not len(out['events']):continue
        a=selected_requests(out['reference'],False);assert a['trace_race_loss'] is None and a['cooperation'] is None;report['absent_trace']+=1;break
    rows.append(report);print(report,flush=True);del src,disp;gc.collect()
assert sum(x['profit'] for x in rows)>0 and sum(x['loss'] for x in rows)>0 and sum(x['cooperation'] for x in rows)>0
(W/'h06r4s_event_source_gates_receipt.json').write_text(json.dumps(dict(status='PASS_SOURCE_GATE_PREFIXES',rows=rows,fit_called=False,authority_changed=False,scope='source archived changed request diagnostics; no native active-month replay'),indent=2)+'\n')
