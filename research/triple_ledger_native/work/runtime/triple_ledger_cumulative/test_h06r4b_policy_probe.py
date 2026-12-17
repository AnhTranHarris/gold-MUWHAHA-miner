"""Exact original quote input; source-only schedule, no simulated actual cash."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import ctypes as C,json
import numpy as np
from h06r4b_event_connection import W,P,I,ptr,api
from h06r4b_policy_runtime import PolicyEvent as HazardEvent,recorded_path
from h06r4c_pretraining import H06R4CSource
raw=W.parent/'tl_range05_scratch/raw/month02.bin';src=H06R4CSource(raw,2);_,f,s,r=src.sample();cutoff=60000;eligible=np.flatnonzero((f>22474)&(f<55000));print('eligible original schedule paths',len(eligible),flush=True);assert len(eligible)>0
idx=eligible[np.linspace(0,len(eligible)-1,min(16,len(eligible)),dtype=int)];f,s,r=[np.ascontiguousarray(a[idx],dtype=d) for a,d in zip((f,s,r),('i4','i1','i4'))];lib=C.CDLL(str(W/'h06r4b_observer_probe.so'));h=api(lib,'create_probe',[],P)();live=HazardEvent(lib,h,raw,2,cutoff)
try:
 assert api(lib,'run_probe',[P,P,I,P,P,P,I])(h,ptr(live.q),cutoff,ptr(f),ptr(s),ptr(r),len(f)),live.error
 result=live.verify_natural();
 checks=0
 for i,(trade,side) in enumerate(live.trades):
  fill=live.trades[trade,side][0];assert f[trade]==fill;d,rows,req,p=recorded_path(live,trade,side,fill,int(r[trade]) if s[trade]==side else -1);checks+=len(req)-1
 result['policy_checks']=checks;result.update(status='PASS_4B_ISOLATED_SOURCE_CLOCK_AND_CONTRACT_RESOLUTION',source_paths=len(f),scope='isolated observer loop on original source schedule, not native protected execution or complete connection')
 print(json.dumps(result),flush=True);(W/'h06r4b_policy_probe_receipt.json').write_text(json.dumps(result,indent=2))
finally:live.close();api(lib,'free_probe',[P],None)(h)
