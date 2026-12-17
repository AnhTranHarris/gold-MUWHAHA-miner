"""Independent incremental scan vs original full selected scanner, all months.
Frozen inference compared at sampled original switched, unchanged, native/event
and disabled/cold-start rows; no training and no invented source membership.
"""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from h06r4t_event_connection import Scanner,observed_reference,R61TraceSource,W,scan,np
import json
raw=W.parent/'tl_range05_scratch/raw';result=[]
for month in range(1,10):
    tape=raw/f'month{month:02}.bin';n=tape.stat().st_size//16
    s=R61TraceSource(tape,month,n)
    z=s.z;take=[]
    for pop in (0,1):
        for sw in (False,True):
            ix=np.flatnonzero((z['population']==pop)&((z['base']!=z['side'])==sw))
            if len(ix):take.extend(ix[np.linspace(0,len(ix)-1,min(12,len(ix)),dtype=int)])
    fills=np.unique(z['f'][take]);d,x,g=scan(s.q,fills);sc=Scanner();decisions=coords=0
    try:
        for i,f in enumerate(fills):
            f=int(f);dd,xx,gg=sc.observed(s.q[:f+1],f)
            np.testing.assert_array_equal(dd[0],d[i]);np.testing.assert_array_equal(xx[0],x[i]);assert gg[0]==g[i]
            v=observed_reference(s,dd,xx,gg,f);assert v is not None
            coords+=220+322;decisions+=1
        # A duplicated same-fill callback must not advance the observed state.
        dd,xx,gg=sc.observed(s.q[:int(fills[-1])+1],int(fills[-1]));np.testing.assert_array_equal(dd[0],d[-1]);np.testing.assert_array_equal(xx[0],x[-1]);assert gg[0]==g[-1]
    finally:sc.close()
    r=dict(month=month,selected=len(z['f']),compared=decisions,coordinates=coords,switched=int((z['base'][np.searchsorted(z['f'],fills)]!=z['side'][np.searchsorted(z['f'],fills)]).sum()),cold_start=month==1,switch_disabled=month<=2);result.append(r);print(r,flush=True)
    del s,sc,d,x,g
(W/'h06r4t_event_source_receipt.json').write_text(json.dumps(dict(status='PASS_ORIGINAL_INCREMENTAL_TRACE',months=result,fit_called=False,authority_changed=False),indent=2)+'\n')
