"""Source-schedule event-policy witness with exact original single-event inputs."""
import ctypes as C,json
import numpy as np
from h06r4d_event_connection import SurfaceEvent,W,P,ptr,api,H,L,K,NA,E,MODES
from h06r4d_runtime_connection import original_requests
from h06r4c_pretraining import H06R4CSource,lib as grid
import sys
from h06r4d_source import sample,CONFIGS,D,h as source_api
month=int(sys.argv[1]);active={6:'tick_cooperative',8:'structural_harvest'}[month];raw=W.parent/f'tl_range05_scratch/raw/month{month:02}.bin';archive=np.load(D/f'decisions_{month}.npz');full=source_api.raw(month);selected=[];seen=set()
for c in CONFIGS:
 ix,ff,ss,rr=sample(month,c);np.testing.assert_array_equal(ix,archive[c+'_sample_index']);changed=np.flatnonzero(archive[c+'_'+active]!=rr)
 for i in changed[:2]:
  key=int(ff[i])
  if key in seen:continue
  seen.add(key);selected.append((key,int(ss[i]),int(rr[i]),c,int(i),int(archive[c+'_'+active][i])))
selected.sort();f,s,r=[np.ascontiguousarray([row[j] for row in selected],dtype=d) for j,d in enumerate(('i4','i1','i4'))];cutoff=int(np.searchsorted(full['t'],full['t'][f[-1]]+32000,side='right'))+1
lib=C.CDLL(str(W/'h06r4d_observer_probe.so'));h=api(lib,'create_probe',[],P)();live=SurfaceEvent(lib,h,raw,month,cutoff);active_checks=0
try:
 assert api(lib,'run_probe',[P,P,C.c_int,P,P,P,C.c_int])(h,ptr(live.q),cutoff,ptr(f),ptr(s),ptr(r),len(f)),live.error
 surface=live.verify_surface();checks=0;coords=0;changed=0;e=grid.make(ptr(live.q),len(live.q))
 try:
  for (trade,side),(fill,actual) in live.trades.items():
   ref=int(r[trade]) if s[trade]==side else -1;d=E['data'](live.q,live.gap,e,[fill],[side],[ref],False);x,o,g,mk,*_=d;pred={};events=[]
   for j in np.flatnonzero(o[0]>0):
    key=(trade,side,int(fill+o[0,j]));ev=live.events[key];np.testing.assert_array_equal(ev['x'],x[0,j]);assert ev['g']==g[0,j] and ev['mark']==mk[0,j];pp,ch=live.surface_events[key];events.append((int(j),ch))
    for mode,(a,b) in pp.items():
     single=(x[:,j:j+1],o[:,j:j+1],g[:,j:j+1],mk[:,j:j+1],None,None,None);expected=E['predict'](single,(live.surface_bank[mode+'_surface'],live.surface_bank[mode+'_early']),mode);np.testing.assert_array_equal(a,expected[0]);np.testing.assert_array_equal(b,expected[1]);coords+=a.size+b.size
     if mode not in pred:pred[mode]=(np.zeros((*o.shape,H,L,K),'f4'),np.full((*o.shape,L),-1e4,'f4'))
     pred[mode][0][0,j]=a[0,0];pred[mode][1][0,j]=b[0,0]
   got=original_requests(live.q,fill,ref,d,pred,live.surface_gates,events)
   if side==s[trade]:
    assert got[active]==selected[trade][5] and got[active]!=ref,(selected[trade],got[active]);active_checks+=1
   checks+=len(got)-1;changed+=sum(v!=ref for n,v in got.items() if n.startswith('shadow_'))
 finally:grid.destroy(e)
 assert active_checks==len(f) and active_checks>0
 result=dict(status='PASS_4D_SOURCE_EVENT_REQUESTS',month=month,active_policy=active,active_archived_changes=active_checks,source_paths=len(f),source_selection='first two changed archived paths per population; purposive, not representative',surface=surface,policy_request_checks=checks,forecast_coordinate_checks=coords,shadow_changes=changed,native_empty_state_reads=live.surface_state_reads,fit_called=False,scope='isolated original quote-schedule test, not protected account execution');print(json.dumps(result),flush=True);(W/f'h06r4d_active_policy_probe_m{month}_receipt.json').write_text(json.dumps(result,indent=2))
finally:live.close();api(lib,'free_probe',[P],None)(h)
