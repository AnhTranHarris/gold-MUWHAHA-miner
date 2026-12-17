"""Native historical transport measurement, no model inference or trading."""
import json,time,sys,gc
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'speed7'))
from maturity_online import Prefix
from local_transport import CompactLocal

rows=[]
for n in (1000,10000,50000,100000):
    raw=np.full((n,30),.123,'f8');seq=np.full((n,210),.456,'f8');meta=np.empty((n,3),'i8');meta[:,0]=np.arange(n);meta[:,1]=meta[:,0]+2;meta[:,2]=meta[:,0]+1
    prior=(raw,seq,meta);last=tuple(a[-1:].copy() for a in prior)
    old=Prefix();old.append(prior,n)
    new=CompactLocal(None,None);new.prefix.append(prior,n);new.n=n
    t0=t1=0.;count=30
    for k in range(count):
        st=time.perf_counter()
        full=tuple(np.vstack((a,b)) for a,b in zip(prior,last))
        assert old.matches(full);old.append(full,n)
        t0+=time.perf_counter()-st;del full
        st=time.perf_counter()
        assert new.changes(prior,n)==[]
        t1+=time.perf_counter()-st
    # One source change near the beginning and one near the end.
    raw[1,2]=.876;seq[-2,8]=.987
    changed=new.changes(prior,n);assert changed==[(1,2),(n-2,n-1)]
    assert new.changes(prior,n)==[]
    prior_bytes=sum(a.nbytes for a in prior)
    rows.append(dict(rows=n,queries=count,prior_seconds=t0,candidate_seconds=t1,speedup=t0/t1,avoided_historical_concat_bytes=prior_bytes*count,avoided_per_callback_bytes=prior_bytes))
    del old,new,raw,seq,meta,prior,last;gc.collect()
print(json.dumps(dict(scope='isolated prior native raw/sequence/meta chronological concatenation and prefix validation; generated immutable arrays',results=rows),indent=2))
