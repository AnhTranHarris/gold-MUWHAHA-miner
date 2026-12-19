"""WU36: causal upstream packet/state handoff and independent original specialist callbacks."""
import hashlib,json,os,bisect
from collections import Counter,OrderedDict
from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from .downstream_owner_checkpoint import enc,dec,line
from .contract_recovery import digest as base_digest

ORDINALS={'fill','event','ready','maturity'}
def normalize(v,offset=0):
 if isinstance(v,Mapping):
  d={}
  for k,x in v.items():
   if k in ORDINALS and isinstance(x,(int,np.integer)) and int(x)>=0:d[k]=int(x)+offset
   else:d[k]=normalize(x,offset)
  return d
 if isinstance(v,(tuple,list)):return tuple(normalize(x,offset) for x in v)
 return v
def digest(v,offset=0):return hashlib.sha256(line(normalize(v,offset))).hexdigest()
def contract_obs(u,t,s,offset=0):
 return digest((u.obs[t,s],u.ledger_obs[t,s],{b:u.memory_obs[t,b,s] for b in range(3) if (t,b,s) in u.memory_obs},u.routes[t,s]),offset)
def contract_res(u,t,s,offset=0):
 return digest((u.res[t,s],u.ledger_res[t,s],u.native_res[t,s],{b:u.memory_res[t,b,s] for b in range(3) if (t,b,s) in u.memory_res}),offset)
def mature_out(u,t,b,s,prev,offset=0):
 return digest((u.memory_mature.get((t,b,s)),dict(u.memory_rejected-prev)),offset)
def hazard_obs(b,t,s,j,offset=0):return digest((b.events[t,s,j],b.surface_events[t,s,j]),offset)
def hazard_res(b,t,s,j,a,offset=0):
 typ,cash,off,settle=b.res[t,s,j,a];return digest((typ,cash,off,settle+offset))
def n_obs(n,t,mask,offset=0):
 return digest(tuple((s,a,n.events[t,s,a]) for s in (0,1) for a in range(10) if mask&(1<<a)),offset)
def atlas_obs(e,t,s,ai,offset=0):return digest(e.events[t,s,ai],offset)
def memory_snapshot(u,now):
 # Original book-specific 2m and 30m aggregate windows. The latter is an
 # inherited specialist horizon, NOT an unbounded ledger history.
 out={}
 for k,m in u.memory_streams.items():
  cut=bisect.bisect_left(m.t,now-1800000)
  out[k]=(m.t[cut:],m.cs[cut:])
 return out
def state(pipeline,base,end,now):
 u=pipeline.u;b=pipeline.b;n=pipeline.n;e=pipeline.e
 # Do not substitute frozen source coefficients for a fitted native lane.
 if u.native_banks or u.ledger_banks or u.memory_banks or n.banks or any(x.banks for x in b.states.values()) or any(x.banks for x in b.surface_states.values()) or any(x is not None for x in e.native_banks.values()):raise RuntimeError('WU36 requires typed binding for nonempty learned state')
 keys={k for k,v in u.obs.items() if int(v['fill'])>=base}
 mkeys={(t,l,s) for t,s in keys for l in range(3)}
 d={}
 for key in ('obs','res','routes','ledger_obs','ledger_res','native_res'):
  d[key]={k:v for k,v in getattr(u,key).items() if k in keys}
 for key in ('memory_obs','memory_res','memory_mature'):
  d[key]={k:v for k,v in getattr(u,key).items() if k in mkeys}
 return dict(frontier=end,base=base,month=u.source.month,contract=d,streams=memory_snapshot(u,now),
             memory_rejected=u.memory_rejected,memory_deliveries=u.memory_deliveries,requests_checked=u.requests_checked,
             hazard_keys=[k for k,v in b.events.items() if int(v['fill'])>=base],
             hazard_res_keys=[k for k in b.res if k[:3] in b.events and int(b.events[k[:3]]['fill'])>=base])
class Recorder:
 def __init__(self,out):self.out=Path(out);self.events=None;self.inputs=None;self.start=None
 def close(self):
  if self.events:
   for f in (self.events,self.inputs):f.flush();os.fsync(f.fileno());f.close()
   self.events=self.inputs=None
 def begin(self,end):
  self.close();self.start=end
  self.events=(self.out/f'wu36_events_{end}.jsonl').open('wb')
  self.inputs=(self.out/f'wu36_upstream_{end}.jsonl').open('wb')
 def record(self,key,value):
  if self.events:self.events.write(line((key,value)))
 def upstream(self,u,t,f,s,j):
  if self.inputs:self.inputs.write(line(((t,f,s,j),u.r99.rows.get(f),u.trace.records[f])))
REC=None
def setup(out):
 global REC
 REC=Recorder(out)
 from h06r4w_runtime_connection import CompleteMemoryConsumer
 from h06r4d_event_connection import SurfaceEvent
 from h06r4n_event_connection import HypothesisEvent
 from h06r4e_event_connection import AtlasEvent
 # Setup after WU33 installs its original bounded observer adapters.
 old=CompleteMemoryConsumer.observe
 def co(self,t,f,s,j,a,o,bar):
  REC.upstream(self,t,f,s,j);ok=old_co(self,t,f,s,j,a,o,bar)
  if ok and REC.events:REC.record(('uobs',t,s,j),contract_obs(self,t,s))
  return ok
 old_co=old;CompleteMemoryConsumer.observe=co
 old_cr=CompleteMemoryConsumer.resolve
 def cr(self,t,f,s,j,now,req):
  ok=old_cr(self,t,f,s,j,now,req)
  if ok and REC.events:REC.record(('ures',t,s,now),contract_res(self,t,s))
  return ok
 CompleteMemoryConsumer.resolve=cr
 old_cm=CompleteMemoryConsumer.mature
 def cm(self,t,f,b,s,j,r,p):
  prev=self.memory_rejected.copy() if REC.events else None;ok=old_cm(self,t,f,b,s,j,r,p)
  if ok and REC.events:REC.record(('mature',t,b,s,j),mature_out(self,t,b,s,prev))
  return ok
 CompleteMemoryConsumer.mature=cm
 old_b=SurfaceEvent.observe
 def bo(self,*a):
  ok=old_b(self,*a)
  if ok and REC.events:REC.record(('bobs',a[0],a[2],a[3]),hazard_obs(self,a[0],a[2],a[3]))
  return ok
 SurfaceEvent.observe=bo
 old_br=SurfaceEvent.resolve
 def br(self,*a):
  ok=old_br(self,*a)
  if ok and REC.events:REC.record(('bres',a[0],a[2],a[3],a[4],a[6]),hazard_res(self,a[0],a[2],a[3],a[4]))
  return ok
 SurfaceEvent.resolve=br
 old_n=HypothesisEvent.observe
 def no(self,t,f,a,j,m,o):
  ok=old_n(self,t,f,a,j,m,o)
  if ok and REC.events:REC.record(('nobs',t,j,m),n_obs(self,t,m))
  return ok
 HypothesisEvent.observe=no
 old_e=AtlasEvent.observe
 def eo(self,*a):
  ok=old_e(self,*a)
  if ok and REC.events:REC.record(('eobs',a[0],a[2],a[3],a[6]),atlas_obs(self,a[0],a[2],a[6]))
  return ok
 AtlasEvent.observe=eo
def save_state(out,pipeline,base,end,now,terminal):
 REC.close();d=state(pipeline,base,end,now);p=Path(out)/f'wu36_cooperative_{end}.json';tmp=p.with_suffix('.tmp')
 with tmp.open('wb') as f:f.write(line(d));f.flush();os.fsync(f.fileno())
 os.replace(tmp,p)
 if end<terminal:REC.begin(end)
 return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),streams=len(d['streams']),active_contract_observations=len(d['contract']['obs']))
def load(path):return dec(json.loads(Path(path).read_bytes()))
def readlines(path):
 with Path(path).open('rb') as f:
  for b in f:yield dec(json.loads(b))
def fresh(q,month,base,start,d):
 from h06r4u_pretraining import ContractSource
 from h06r4v_pretraining import LedgerContractSource
 from h06r4w_pretraining import MemoryContractSource
 from h06r4w_event_connection import MatureMemory
 from h06r4w_runtime_connection import CompleteMemoryConsumer
 from h06r4n_event_connection import HypothesisEvent
 from h06r4e_runtime_connection import CompleteAtlasEvent
 from h06r4d_event_connection import SurfaceEvent
 from h06r4b_native_folds import untrained_states
 from received_quote_input import ReceivedQuoteInput
 from warm_lifecycle.received_trace import ReceivedR99
 import h06r4b_event_connection as hb,h06r4d_event_connection as sd,h06r4n_event_connection as hn,h06r4e_event_connection as ae
 q.flags.writeable=False;received=ReceivedQuoteInput(q,month)
 u=CompleteMemoryConsumer.__new__(CompleteMemoryConsumer)
 u.source=ContractSource(received,month);u.ledger_source=LedgerContractSource(received,month);u.memory_source=MemoryContractSource(received,month)
 u.q=u.source.q;u.gap=u.source.gap;u.cutoff=len(q);u.r99=ReceivedR99(q,month);u.trace=SimpleNamespace(source=SimpleNamespace(received_only=True,month=month),records={})
 for k,v in d['contract'].items():setattr(u,k,{ident:normalize(x,-base) for ident,x in v.items()})
 # normalizing mapping proxies into ordinary dict is safe: methods only read past packets.
 u.native_banks={};u.ledger_banks={};u.memory_banks={};u.native_bank_reads=0;u.ledger_bank_reads=0;u.memory_bank_reads=0
 u.policy_streams={};u.policy_obs={};u.policy_mature={};u.policy_res={}
 u.memory_streams={}
 for k,(t,cs) in d['streams'].items():
  m=MatureMemory();m.t=list(t);m.cs=list(cs);u.memory_streams[k]=m
 u.memory_rejected=Counter(d['memory_rejected']);u.memory_deliveries=d['memory_deliveries'];u.requests_checked=d['requests_checked'];u.memory_last=u.last=start-base-1;u.error=None;u.lanes=Counter()
 # Run the original constructors, except their callback registration (the
 # reconstructed native engine binds the real pointers itself).
 mods=(hb,sd,hn,ae);saved=[m.api for m in mods]
 def bind_only(lib,name,*args):
  if name not in ('hg_h06r4b_bind','hg_h06r4d_enable','hg_h06r4n_bind','hg_h06r4e_bind'):raise RuntimeError('unexpected constructor API '+name)
  return lambda *x:1
 try:
  for m in mods:m.api=bind_only
  b=SurfaceEvent(None,None,received,month,len(q),states=tuple(untrained_states(month)))
  n=HypothesisEvent(None,None,received,month,len(q))
  e=CompleteAtlasEvent(None,None,month,len(q),received=received)
 finally:
  for m,f in zip(mods,saved):m.api=f
 b.last=n.last=e.last=start-base-1
 b.events={(t,s,j-base):{} for t,s,j in d['hazard_keys']}
 b.res={(t,s,j-base,a):None for t,s,j,a in d['hazard_res_keys']}
 return u,b,n,e
def attach_upstream(u,rec,base):
 key,r99,r61=rec;t,f,s,j=key;local=f-base
 if r99 is not None:
  tm,z=r99;z=dict(z);a=np.array(z['f'],copy=True)-base;a.flags.writeable=False;z['f']=a;u.r99.rows[local]=(tm,z)
 u.trace.records[local]=r61
