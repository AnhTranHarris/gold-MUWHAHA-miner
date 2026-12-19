"""4B read-only native event observer. Original frozen policy state is separate
from native learning. Unobserved reference endpoint probes are not invented.
"""
from collections import Counter
from types import MappingProxyType,SimpleNamespace
from inspect import signature
from dataclasses import dataclass
import ctypes as C
import numpy as np
from h06r4b_source import W,D,B,H,O,grid,grid_scan,scan,ptr,ro,immutable_npz,gaps,NA,INF
from h06r4n_event_connection import lane_teacher,LANES
from h06r4r_event_consumer import api
from h02_reference_connection import freeze
P=C.c_void_p;I=C.c_int;CB=C.CFUNCTYPE(I,*([I]*9))
OBS_GRID=C.CDLL(str(W/'h06r4b_observed_grid.so'))
OBS_GRID.make.argtypes=[P,I];OBS_GRID.make.restype=P
OBS_GRID.destroy.argtypes=[P];OBS_GRID.destroy.restype=None
OBS_GRID.observed_grid.argtypes=[P,I,C.c_int8,I,P,P,P];OBS_GRID.observed_grid.restype=I
MODES=('cost','reanchor');ROLES=('harvest','survive','runner','recover','joint');LAT=(0,250)
GATE_NAMES=tuple(m+'_'+r+suffix for m in MODES for r in ROLES for suffix in (('','_memory') if m=='reanchor' else ('',)))

class HazardEvent:
 def __init__(self,lib,h,raw,month,cutoff):
  from received_quote_input import ReceivedQuoteInput
  self.lib=lib;self.h=h;self.month=month;self.q=raw.view(month,cutoff) if isinstance(raw,ReceivedQuoteInput) else np.memmap(raw,freeze.Q,'r')[:cutoff];self.cutoff=cutoff;self.gap=gaps(self.q);self.bank=immutable_npz(D/f'models_{month}.npz');import json
  self.gates=json.loads((D/f'gates_{month}.json').read_text());self.memory=ro(np.load(D/f'memory_{month-2}.npy')) if month>2 else None
  self.e=OBS_GRID.make(ptr(self.q),len(self.q));assert self.e
  self.events={};self.res={};self.trades={};self.routes=Counter();self.error=None;self.calls=0;self.last=-1;self.prefix_checks=0
  self.cb=CB(self.observe);self.rcb=CB(self.resolve);assert api(lib,'hg_h06r4b_bind',[P,CB,CB])(h,self.cb,self.rcb)
 def close(self):
  if self.e:OBS_GRID.destroy(self.e);self.e=None
 def __del__(self):self.close()
 def observe(self,trade,f,s,j,actual,actual_open,flags,hi,lo):
  try:
   assert self.last<=j<self.cutoff and f<j;self.last=j;k=(trade,s,j);assert k not in self.events
   x=np.zeros((1,64,40),'f4');o=np.full((1,64),-1,'i4');g=np.full((1,64),-1,'i1')
   assert OBS_GRID.observed_grid(self.e,f,s,j,ptr(x),ptr(o),ptr(g));idx=np.flatnonzero(o[0]==j-f);assert len(idx)==1,('missing forced grid',trade,s,j)
   l=int(idx[0]);v=int(self.q['b'][j]-self.q['a'][f]-2 if s==0 else self.q['b'][f]-self.q['a'][j]-2)
   # Physically truncated original scanner is an independent witness for a
   # deterministic sample; original bar cache only addresses completed bars.
   if self.calls%71==0:
    e=grid.make(ptr(self.q),j+1)
    try:xx,oo,gg,*_=grid_scan(e,[f],[s],[j-f],False)
    finally:grid.destroy(e)
    np.testing.assert_array_equal(x,xx);np.testing.assert_array_equal(o,oo);np.testing.assert_array_equal(g,gg);self.prefix_checks+=x.size+o.size+g.size
   # Original frozen model inference on current observation only.
   xx=x[:,l:l+1].copy();oo=o[:,l:l+1].copy();gg=g[:,l:l+1].copy();im=np.full((1,1),NA,'i4');ty=np.full((1,1,6),3,'i1');cash=np.full((1,1,6),NA,'i4');req=np.full((1,1,6),-1,'i4');mk=np.array([[v]],'i4');dd=(xx,oo,gg,im,ty,cash,req,mk)
   forecast={m:tuple(ro(z.copy()) for z in B['predict'](dd,self.bank[m],m)) for m in MODES if m in self.bank}
   teachers={(1,s),(2,s)}
   if actual==s and (actual_open or flags&4):teachers.add((0,s))
   routes=frozenset((lane,origin) for lane in LANES for origin in ('own','peer') if (lane[:2] if origin=='own' else lane[2:]) in teachers)
   self.routes.update(routes);self.events[k]=dict(fill=f,side=s,event=j,actual=actual,actual_open=bool(actual_open),flags=flags,x=ro(xx[0,0]),g=int(gg[0,0]),mark=v,hi=hi,lo=lo,forecasts=MappingProxyType(forecast),routes=routes);self.trades.setdefault((trade,s),(f,actual));self.calls+=1;return 1
  except Exception as exc:self.error=repr(exc);return 0
 def resolve(self,trade,f,s,j,a,trigger,settle,typ,cash):
  try:
   assert self.last<=settle<self.cutoff and settle==trigger+1 and (j<trigger if a<6 else j==trigger) and 0<=a<=6 and 0<=typ<3
   k=(trade,s,j,a);assert k not in self.res and (trade,s,j) in self.events
   v=int(self.q['b'][settle]-self.q['a'][f]-2 if s==0 else self.q['b'][f]-self.q['a'][settle]-2);assert v==cash
   self.res[k]=(typ,cash,trigger-f,settle);return 1
  except Exception as exc:self.error=repr(exc);return 0
 def verify_natural(self):
  assert self.error is None,self.error
  count=api(self.lib,'hg_h06r4b_count',[P,I],C.c_int64);assert count(self.h,0)==len(self.events) and count(self.h,1)==len(self.res)
  # All natural events and contract resolutions must agree with original
  # unchanged 4A/4B scanners on the physically available quote prefix.
  f=np.array([v[0] for v in self.trades.values()],'i4');s=np.array([k[1] for k in self.trades],'i1');r=np.full(len(f),-1,'i4');d=scan(self.q,f,s,r);x,o,g,im,ty,ca,rr,mk=d;checks=Counter();seen=set()
  for i,(trade,side) in enumerate(self.trades):
   rows=[(key,e) for key,e in self.events.items() if key[:2]==(trade,side) and e['flags']&1]
   want=np.flatnonzero(o[i]>0);assert len(want)==len(rows),('natural clock mismatch',trade,side,len(want),len(rows))
   for slot,(key,e) in zip(want,rows):
    j=int(f[i]+o[i,slot]);assert key==(trade,side,j) and e['g']==g[i,slot] and e['mark']==mk[i,slot];np.testing.assert_array_equal(e['x'],x[i,slot]);checks['natural_events']+=1;checks['feature_coordinates']+=40
    immediate=self.res.get((*key,6),(3,NA,-1,-1));assert immediate[1]==im[i,slot];checks['immediate_checks']+=1;seen.add((*key,6))
    for a in range(6):
     k=(trade,side,j,a);actual=self.res.get(k,(3,NA,-1,-1));assert tuple(actual[:3])==(ty[i,slot,a],ca[i,slot,a],rr[i,slot,a]),('natural hazard mismatch',k,actual,(ty[i,slot,a],ca[i,slot,a],rr[i,slot,a]));checks['contract_checks']+=1;checks['known_contracts']+=int(actual[0]!=3);seen.add(k)
  # Independently compare every endpoint branch to the exact original forced
  # reference scan and contract resolver; no endpoint is fed into live clock.
  extra=[(key,e) for key,e in self.events.items() if not e['flags']&1]
  for start in range(0,len(extra),256):
   block=extra[start:start+256];ff=np.array([e['fill'] for _,e in block],'i4');ss=np.array([k[1] for k,_ in block],'i1');ref=np.array([k[2]-e['fill'] for k,e in block],'i4');xx,oo,gg,ii,tt,cc,rq,mm=scan(self.q,ff,ss,ref)
   for i,(key,e) in enumerate(block):
    j=int(np.flatnonzero(oo[i]==ref[i])[0]);np.testing.assert_array_equal(e['x'],xx[i,j]);assert e['g']==gg[i,j] and e['mark']==mm[i,j];checks['endpoint_events']+=1;checks['feature_coordinates']+=40
    immediate=self.res.get((*key,6),(3,NA,-1,-1));assert immediate[1]==ii[i,j];checks['immediate_checks']+=1;seen.add((*key,6))
    for a in range(6):
     k=(*key,a);actual=self.res.get(k,(3,NA,-1,-1));assert tuple(actual[:3])==(tt[i,j,a],cc[i,j,a],rq[i,j,a]),('endpoint hazard mismatch',k,actual,(tt[i,j,a],cc[i,j,a],rq[i,j,a]));checks['contract_checks']+=1;checks['known_contracts']+=int(actual[0]!=3);seen.add(k)
  assert set(self.res)<=seen
  return dict(checks,callbacks=len(self.events),resolved=len(self.res),physical_prefix_coordinates=self.prefix_checks,lanes=len({k for k,o in self.routes}),recipient_origins=len(self.routes),fit_called=False,authority_changed=False)
