"""Isolated original schedule; does not claim protected account execution."""
import ctypes as C,json
import numpy as np
from h06r4e_event_connection import *
from h06r4e_source import population
q=raw(2);f,s=population(2,'R99 broad',q);cutoff=60000;ix=np.flatnonzero((f>22474)&(f<55000));ix=ix[np.linspace(0,len(ix)-1,16,dtype=int)];f=np.ascontiguousarray(f[ix],'i4');s=np.ascontiguousarray(s[ix],'i1');r=np.full(len(f),-1,'i4')
lib=C.CDLL(str(W/'h06r4e_observer_probe.so'));h=api(lib,'create_probe',[],P)();dummy=C.CFUNCTYPE(I,*([I]*9))(lambda *a:1)
assert api(lib,'hg_h06r4b_bind',[P,type(dummy),type(dummy)])(h,dummy,dummy)
live=AtlasEvent(lib,h,2,cutoff)
try:
 assert api(lib,'run_probe',[P,P,I,P,P,P,I])(h,ptr(live.q),cutoff,ptr(f),ptr(s),ptr(r),len(f)),live.error
 report=live.finish([(i,side,int(fill)) for i,fill in enumerate(f) for side in (0,1)])
 # Original prediction formula and event-to-score handoff checked independently
 # on every event row; this does not fit any native statistic bank.
 prev=pd.read_csv(D/'atlas_1.csv');p0=prev[prev.config=='R99 broad'];p1=prev[prev.config=='source'];checks=0
 for ev in live.events.values():
  keys=[KEY_INDEX[(*ev['key'],hz,lat)] for hz,lat in ev['eligible']];x=BASE.iloc[keys].copy()
  for c in COL:x[c]=np.nan
  x=T['predict'](p0,x,'actual');x=T['predict'](p1,x,'ledger');want=np.stack([np.column_stack([challenger(x,m,t).to_numpy() for t in TARGETS]) for m in MODELS],axis=1);np.testing.assert_array_equal(want,ev['forecast']);checks+=want.size;assert all(z is None for z in ev['native'].values())
 report.update(status='PASS_ISOLATED_4E_OBSERVER',source_paths=len(f),forecast_coordinates=checks,scope='original schedule; no protected account replay');print(json.dumps(report));(W/'h06r4e_observer_probe_receipt.json').write_text(json.dumps(report,indent=2))
finally:api(lib,'free_probe',[P],None)(h)
