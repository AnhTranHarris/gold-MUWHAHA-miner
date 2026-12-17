"""Original source schedule witness only, not a protected account replay."""
import ctypes as C,json
import numpy as np
from h06r4d_event_connection import SurfaceEvent,W,P,ptr,api
from h06r4c_pretraining import H06R4CSource
raw=W.parent/'tl_range05_scratch/raw/month02.bin';src=H06R4CSource(raw,2);_,f,s,r=src.sample();cutoff=60000;eligible=np.flatnonzero((f>22474)&(f<55000));idx=eligible[np.linspace(0,len(eligible)-1,min(8,len(eligible)),dtype=int)];f,s,r=[np.ascontiguousarray(a[idx],dtype=d) for a,d in zip((f,s,r),('i4','i1','i4'))];print('selected original schedule paths',len(f),flush=True);lib=C.CDLL(str(W/'h06r4d_observer_probe.so'));h=api(lib,'create_probe',[],P)();live=SurfaceEvent(lib,h,raw,2,cutoff)
try:
 assert api(lib,'run_probe',[P,P,C.c_int,P,P,P,C.c_int])(h,ptr(live.q),cutoff,ptr(f),ptr(s),ptr(r),len(f)),live.error
 parent=live.verify_natural();surface=live.verify_surface();result=dict(status='PASS_4D_ISOLATED_SURFACE_EVENT_RESOLVER',source_paths=len(f),parent=parent,surface=surface,fit_called=False,scope='isolated original schedule; protected execution not tested');print(json.dumps(result),flush=True);(W/'h06r4d_surface_probe_receipt.json').write_text(json.dumps(result,indent=2))
finally:live.close();api(lib,'free_probe',[P],None)(h)
