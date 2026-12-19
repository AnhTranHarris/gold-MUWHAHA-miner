"""WU37 independent original R99/R61 and 4R/4S/4T handoff.
Only received offer inputs and causal boundary state are admitted to worker;
reference projections and specialist outputs are comparison-only after dispatch.
"""
import bisect, hashlib, os
from collections import Counter,OrderedDict
from collections.abc import Mapping
from pathlib import Path
import numpy as np
from . import cooperative_recovery as coop
from .downstream_owner_checkpoint import line
from .received_trace import ReceivedTracePair

def canonical(x,offset=0,k=None):
    if isinstance(x,Mapping):
        return {key:canonical(v,offset,key) for key,v in x.items()}
    if isinstance(x,(tuple,list)):return tuple(canonical(v,offset) for v in x)
    if isinstance(k,str) and k in ('fill','event','decision','ready','received_frontier','cutoff') and isinstance(x,(int,np.integer)):
        return int(x)+offset if x>=0 else int(x)
    if k in ('events','f') and isinstance(x,np.ndarray):
        a=x+offset;a.flags.writeable=x.flags.writeable;return a
    return x
def digest(x,offset=0):return hashlib.sha256(line(canonical(x,offset))).hexdigest()
def rpacket(r,s,t,j,offset=0):
    # Both direction packets and every own/peer delivery, not an aggregate vote.
    rr={k:v for k,v in r.last_packet.items() if v is not None and v['trade']==t and v['event']==j}
    ss={k:v for k,v in s.last.items() if v is not None and v['trade']==t and v['event']==j}
    return digest((rr,ss),offset)
def tpacket(t,trade,f,offset=0):
    # Observations and recipient directions retain original immutable identities.
    a,side,routes=t.trades[trade];return digest((t.records[f],t.observations[trade],{'fill':a,'side':side,'routes':routes}),offset)

class Recorder:
    def __init__(self,out):self.out=Path(out);self.inputs=None;self.events=None
    def close(self):
        if self.inputs:
            for f in (self.inputs,self.events):f.flush();os.fsync(f.fileno());f.close()
            self.inputs=self.events=None
    def begin(self,end):
        self.close();self.inputs=(self.out/f'wu37_offers_{end}.jsonl').open('wb');self.events=(self.out/f'wu37_packets_{end}.jsonl').open('wb')
    def offer(self,p,d):
        if not self.inputs:return
        v=p.v16.rows[-1];a=p.r61.v12.rows.get(d)
        x={k:v[k] for k in ('d','dt','t','mask','p','x')}
        # V12 publisher features and parent routing only; no output direction
        # or later label is captured as an inference input.
        z=None if a is None else {k:a[k] for k in ('month','g','dt','t','decision','x','parent')}
        self.inputs.write(line((x,z)))
    def record(self,key,val):
        if self.events:self.events.write(line((key,val)))
REC=None
def setup(out):
    global REC
    REC=Recorder(out)
    from h06r4r_event_consumer import EventConsumer
    from h06r4t_event_connection import R61FillConsumer
    old_offer=ReceivedTracePair.offer
    def offer(self,d):
        REC.offer(self,d);ok=old_offer(self,d)
        if REC.events:REC.record(('r99',d+1),digest(self.r99.rows.get(d+1)))
        return ok
    ReceivedTracePair.offer=offer
    old_r=EventConsumer._callback
    def observe(self,t,f,s,j,mask,opened):
        ok=old_r(self,t,f,s,j,mask,opened)
        if ok and REC.events:REC.record(('r4r',t,j),rpacket(self,self.sink.__self__,t,j))
        return ok
    EventConsumer._callback=observe
    old_t=R61FillConsumer._fill
    def fill(self,t,f,s):
        ok=old_t(self,t,f,s)
        if ok and REC.events:REC.record(('r4t',t,f),tpacket(self,t,f))
        return ok
    R61FillConsumer._fill=fill

def state(p,base,end):
    pair=p.received;v=pair.v16;r=pair.r99
    if p.r.banks:raise RuntimeError('typed learned 4R binding required')
    # Capture accepted router state, not historical offer arrays; reservations
    # are the small original capacity state. Active R99/R61 packets predate the
    # boundary and are already observed causal inputs.
    return dict(base=base,frontier=end,month=r.month,slots=r.slots,last=r.last,
                r99_rows={f:row for f,row in r.rows.items() if f>=base},
                r61_rows={f:row for f,row in p.t.records.items() if f>=base},
                v16=dict(slots=v.slots,fixed=v.fixed,pc=v.pc,month=v.month),
                r61_scanner_coordinates=p.t.coordinates,r_order=list(p.r.last_packet),s_order=list(p.s.last))
def save(out,p,base,end,terminal):
    REC.close();d=state(p,base,end);path=Path(out)/f'wu37_owner_{end}.json';tmp=path.with_suffix('.tmp')
    with tmp.open('wb') as f:f.write(line(d));f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)
    if end<terminal:REC.begin(end)
    return dict(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),prior_r99_packets=len(d['r99_rows']),prior_r61_packets=len(d['r61_rows']))

def checkpoint_projections(q,active,end):
    """Freeze only original already-observed raw feature coordinates at the
    boundary, not old forecast decisions or historical raw tick records."""
    from h06r4q_pretraining import AGES
    from h06r4r_pretraining import R
    from .resident_hold import build_projection
    from .observer_context import QT
    assert q.dtype==QT and len(q)==end
    ds=sorted({int(j) for f in active for j in np.searchsorted(q['t'],int(q['t'][f])+np.array(AGES),'left') if f<j<end})
    if not ds:return {}
    a=build_projection(R['native_trace'].__globals__['rawproj'])(q,np.array(ds,'i4'))
    return {j:a[i].copy() for i,j in enumerate(ds)}

def restored(q,d,proj,base,start):
    """Original source/router, original fill and race/transfer consumers.
    No recorded suffix R99/R61 forecast, selection or 4R output is read."""
    import ctypes as C
    from types import SimpleNamespace
    from v16_stream_exact import StreamingV16
    from v12_source import OriginalV12,ROOT as VR
    from h06r4t_event_connection import R61FillConsumer,F
    from h06r4r_event_consumer import EventConsumer
    from h06r4s_event_connection import TransferEventConsumer
    from h06r4r_pretraining import EconomicSource,RaceSource
    from received_quote_input import ReceivedQuoteInput
    import h06r4r_event_consumer as er,h06r4t_event_connection as et
    from .received_trace import ReceivedR99,ReceivedR61
    from . import resident_hold as rh
    month=d['month'];r99=ReceivedR99(q,month);r61=ReceivedR61(q,month)
    r99.slots=d['slots'].copy();r99.last=d['last']-base
    for f,(tm,v) in d['r99_rows'].items():
        z=dict(v);a=z['f']-base;a.flags.writeable=z['f'].flags.writeable;z['f']=a;r99.rows[f-base]=(tm,z)
    # Only current frozen fold assets are required; the original methods
    # still implement every original V16 route (32 separate policy outputs).
    v16=StreamingV16();v16.rows=[];v16.ids={};v16.times=[]
    for k,v in d['v16'].items():setattr(v16,k,v.copy() if isinstance(v,np.ndarray) else v)
    v12=OriginalV12.__new__(OriginalV12);v12.rows={}
    v12.head={(1,month):dict(np.load(VR/'original_v12'/f'heads_1_{month}.npz'))}
    v12.cal={(1,month):dict(np.load(VR/'original_v12'/f'cal_1_{month}.npz'))} if month>=3 else {}
    r61.v12=v12
    # Reuse only causal projections for old landmarks from the checkpoint;
    # every new projection is evaluated by the existing native feature kernel.
    old_build=rh.build_projection
    def bounded_project(original,verify=False):
        compute=old_build(original,verify)
        def call(raw,ds):
            ds=np.asarray(ds,'i4');a=np.empty((len(ds),140),'f4');old=ds+base<start
            for i in np.flatnonzero(old):
                a[i]=proj[int(ds[i])+base]
            if (~old).any():a[~old]=compute(raw,ds[~old])
            return a
        return call
    rh.build_projection=bounded_project;os.environ['TL_RESIDENT_HOLD_NATIVE']='1'
    try:rh.install()
    finally:rh.build_projection=old_build
    api_r,api_t=er.api,et.api
    def bind_only(lib,name,*args):
        if name not in ('hg_h06r4r_observed_bind','hg_h06r4t_fill_bind'):raise RuntimeError('unexpected constructor ABI '+name)
        return lambda *x:1
    er.api=et.api=bind_only
    try:
        h=EventConsumer(None,None,EconomicSource(RaceSource(ReceivedQuoteInput(q,month),month,trace=r99)))
        s=TransferEventConsumer(h.source,h.journal);h.sink=s.receive
        t=R61FillConsumer(None,None,None,month,len(q),received=r61)
    finally:er.api,et.api=api_r,api_t
    t.records={f-base:v for f,v in d['r61_rows'].items()}
    t.coordinates=d['r61_scanner_coordinates'];t.last=h.last=start-base-1
    h.last_packet={tuple(k):None for k in d.get('r_order',())};s.last={tuple(k):None for k in d.get('s_order',())}
    return r99,r61,v16,v12,h,s,t

def offer_received(r99,r61,v16,v12,packet,base):
    from h06r4t_event_connection import F
    v,z=packet;local=v['d']-base
    if z is not None:
        z=dict(z);z['decision']-=base;sc,_,_=v12.fields(z['x'],1);g=np.array([z['g']],'i4');p=v12.parent_side(z['parent'],1)
        selected=p
        if p>=0 and z['month']>=3:
            selected=int(F['apply'](np.array([p],'i1'),sc[None,:],g,v12.cal[1,z['month']]['R61_competing'])[0])
        z['out']=np.full(28,-1,'i4');z['out'][19]=selected;v12.rows[local]=z
    # Original streaming V16 policy on the exact already-published static
    # native input; captured rows do not contain any router result.
    output=v16.step_legacy(r99.month,local,v['dt'],v['t'],v['mask'],v['p'],v['x'])
    row=v16.rows[-1];row['original_policy_out']=output
    r99.publish(row,v16)
    return local+1
