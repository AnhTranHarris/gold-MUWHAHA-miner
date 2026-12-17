"""Controlled original R74 residual and fill-expiry paths. No market performance or fit."""
import numpy as np,json
from pathlib import Path
from v13_source import OriginalV13,D
v=OriginalV13();L=v.streamlib;ptr=lambda a:a.ctypes.data;cases=[]
for side in (0,1):
 for good in (False,True):
  a=np.zeros(2,D);a['dt']=[1769904000000,1769904033000];a['t']=a['dt']+100;a['f']=[1,2];a['pop']=2;a['mask']=1<<(3*side);a['valid']=1;a['y'][0]=[-500,-500];a['y'][0,side]=500 if good else -500;a['y'][1]=0
  p=np.full(2,-1,'i1');score=np.zeros((2,2),'f4');score[0,side]=1;score[1,side]=.497 if good else .502;win=np.zeros((2,2),'f4');win[0,side]=0 if good else 1;cash=np.zeros((2,2),'f4');th=np.array([.5,.5],'f8')
  ref=v.r['route'](a,p,score,win,cash,th,3,1);plain=v.r['route'](a,p,score,win,cash,th,3,0);assert ref[0]==side and ref[1]!=plain[1],(side,good,ref,plain)
  h=L.v13_router_new(1);got=[]
  for i in range(2):
   if i:assert L.v13_router_mature(h,1,1,int(a['y'][0,0]),int(a['y'][0,1]))
   got.append(L.v13_router_step(h,int(a['dt'][i]),int(a['t'][i]),int(a['f'][i]),-1,int(a['mask'][i]),ptr(score[i]),ptr(win[i]),ptr(cash[i]),ptr(th),3))
  L.v13_router_free(h);np.testing.assert_array_equal(got,ref);cases.append(dict(side=side,positive=good,adaptive=got,unadapted=plain.tolist()))
a=np.fromfile('v13_expected.rows',D);degenerate=[]
for s in range(2):
 t=a['dt'][(a['pop']==2)&(((a['mask']>>(3*s))&7)>0)];degenerate.append(dict(side=s,candidates=len(t),min_same_side_gap_ms=int(np.diff(t).min()),pairs_within_3000ms=int(np.sum(np.diff(t)<=3000))))
assert all(d['pairs_within_3000ms']==0 for d in degenerate);assert all(np.all(h[k]==0) for h in v.H.values() for k in ('0_neighbor','1_neighbor'))
r=dict(status='PASS',controlled_adaptive_cases=cases,original_R73_zero_weight_heads=32,source_R73_neighbor_degenerate=degenerate,fit_called=False);Path('v13_nondefault_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
