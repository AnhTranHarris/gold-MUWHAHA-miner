"""Original H06R native event chain on actual forward admissions, with separate
Actual, Maximum-Profit and Maximum-Loss own/peer routing."""
from collections import Counter
import ctypes as C
from h06r4r_event_consumer import EventConsumer,EconomicSource,RaceSource,api
from h06r4s_event_connection import TransferEventConsumer
from h06r4t_event_connection import R61FillConsumer
from h06r4w_runtime_connection import CompleteMemoryConsumer
from h06r4n_event_connection import HypothesisEvent
P=C.c_void_p;I=C.c_int;L=C.c_int64
class HoldPipeline:
 def __init__(self,lib,h,path,m,n,extended=False,reference_cutoff=None,received=None):
  self.lib=lib;self.h=h;self.received=received
  self.r=EventConsumer(lib,h,EconomicSource(RaceSource(path,m,trace=None if received is None else received.r99)))
  self.s=TransferEventConsumer(self.r.source,self.r.journal);self.r.sink=self.s.receive
  self.t=R61FillConsumer(lib,h,path,m,n if reference_cutoff is None else reference_cutoff,received=None if received is None else received.r61)
  self.u=CompleteMemoryConsumer(lib,h,path,m,n,self.t,self.r.source.race.trace)
  self.n=HypothesisEvent(lib,h,path,m,n)
  self.extended=extended
  if extended:
   from h06r4d_event_connection import SurfaceEvent
   from h06r4b_native_folds import untrained_states
   from h06r4e_runtime_connection import CompleteAtlasEvent
   from h06r4f_sequence_connection import SequenceEvent,FrozenSequence
   self.b=SurfaceEvent(lib,h,path,m,n,states=tuple(untrained_states(m)))
   from received_quote_input import ReceivedQuoteInput
   self.e=CompleteAtlasEvent(lib,h,m,n,received=path if isinstance(path,ReceivedQuoteInput) else None)
   self.f=SequenceEvent(lib,h,self.e.q,m,n)
   self.fsrc=FrozenSequence(m)
 def receipt(self):
  for c in (self.r,self.t,self.u,self.n):
   assert getattr(c,'error',None) is None,(type(c),getattr(c,'error',None))
  count=lambda name,*args:api(self.lib,name,[P]+[I]*len(args),L)(self.h,*args)
  r=self.r.receipt()
  out=dict(h06r4r=r,h06r4s=dict(source_events=self.s.source_events,recipient_deliveries=sum(self.s.counts.values()),native_bank_reads=self.s.native_reads),
   h06r4t=dict(native_fills=count('hg_h06r4t_fill_count'),actual_fill_count=len(self.t.trades),recipient_deliveries=sum(self.t.lanes.values()),source_matched=sum(v is not None for v in self.t.records.values())),
   h06r4u=dict(native_observations=count('hg_h06r4u_count',0),native_resolutions=count('hg_h06r4u_count',1),recipient_origin_deliveries=sum(len(v) for v in self.u.routes.values())),
   h06r4v=dict(ledger_observations=len(self.u.ledger_obs),ledger_resolutions=len(self.u.ledger_res),native_bank_reads=self.u.ledger_bank_reads),
   h06r4w=dict(native_maturity=count('hg_h06r4w_count'),memory_observations=len(self.u.memory_obs),memory_matured=len(self.u.memory_mature),native_bank_reads=self.u.memory_bank_reads),
   h06r4n=dict(native_landmarks=count('hg_h06r4n_count'),native_bank_reads=self.n.state_reads))
  if self.extended:
   assert self.b.error is None,self.b.error
   assert self.b.surface_error is None,self.b.surface_error
   assert self.e.error is None,self.e.error
   out['h06r4b']=dict(events=count('hg_h06r4b_count',0),resolutions=count('hg_h06r4b_count',1),recipient_lanes=len({k for k,o in self.b.routes}),recipient_origins=len(self.b.routes),frozen_policy_observations=len(self.b.events))
   out['h06r4d']=self.b.verify_surface()
   out['h06r4e']=self.e.finish(sorted((int(t),int(s),int(f)) for (t,s),f in self.e.trades.items()))
   out['h06r4f']=self.f.finish()
   # Source-exact frozen 4F forecasts on each received event row (no labels input).
   coords=0;rows=0
   for paths in self.f.rows.values():
    for ids,x in paths:
     for mode in ('tick','structural','ledger','dual'):
      v=self.fsrc.forecast(x,int(ids[6]),int(ids[5]),mode)
      if v is not None:coords+=v.size;rows+=1
   out['h06r4f'].update(frozen_reference_forecasts=rows,forecast_coordinates=coords,source_gates_closed=True)
   self.b.close()
  if self.received is not None:out["received_trace"]=self.received.receipt()
  self.r.journal.commit();self.r.close();self.t.scan.close()
  return out
