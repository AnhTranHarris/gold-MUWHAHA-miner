"""Fused native observer transport; all original recipient/native learned paths
continue to execute. Only frozen event-local work shares one compiled packet.
"""
import ctypes as C
import os
from types import MappingProxyType
from pathlib import Path
from collections import Counter
import numpy as np
from . import observer_packet as op, observer_forecasts as of
STATS=Counter()
P=C.c_void_p
lib=C.CDLL(str(Path(__file__).with_name('_wu44_observer_event.so')))
fn=lib.tl_wu44_event
fn.argtypes=[P,P,C.c_int,C.c_int]+[P]*12
fn.restype=C.c_int

def install():
    import h06r4b_policy_runtime as hp
    import h06r4b_native_folds as nf
    import h06r4b_probability_runtime as pr
    import h06r4d_event_connection as se
    from h06r4b_source import B
    from h06r4d_source import E
    from . import observer_context as ctx
    oldb,oldd=B['predict'],E['predict']
    oldh,olds=hp.choices,se.choices
    parent=se.SurfaceEvent.observe
    # The owner has already been patched for causal audit, recovery hooks and
    # native policy math. Preserve that call chain and native learned states.
    cur=None
    def bind(obj):
        b,d=obj.bank,obj.surface_bank
        keys=('cost','reanchor')
        if not all(k in b for k in keys) or not all(k in d for k in ('tick_surface','tick_early','structural_surface','structural_early')):return None
        banks=(b['cost'],b['reanchor'],d['tick_surface'],d['tick_early'],d['structural_surface'],d['structural_early'])
        shapes=((6,45,31),(6,157,31),(6,30,7,2,6),(6,30,2),(6,72,7,2,6),(6,72,2))
        if not all(op.matches(a,s) and a.flags.c_contiguous and not a.flags.writeable for a,s in zip(banks,shapes)):return None
        mem=obj.memory
        if mem is not None and (mem.shape!=(6,6,6) or mem.dtype!=np.float64 or not mem.flags.c_contiguous or mem.flags.writeable):return None
        def gates(g,keys):return np.asarray([v for k in keys for v in (g.get(k,1e9),25)],'f8')
        roles=hp.ROLES
        hb=gates(obj.gates,[m+'_'+r+('_memory' if use else '') for m,use in (('cost',False),('reanchor',False),('reanchor',True)) for r in roles])
        sd=gates(obj.surface_gates,[m+'_'+r for m in se.MODES for r in se.ROLES])
        ptrs=tuple(tuple(a[g].ctypes.data for a in banks) for g in range(6))
        return banks,hb,sd,mem,ptrs
    def event(d,bank,mode,typ):
        original=oldb if typ==0 else oldd
        if cur is None or cur[1] is None:return original(d,bank,mode)
        obj,bound,cache=cur
        banks,hb,sd,mem,pointers=bound
        if typ==0:
            if mode not in ('cost','reanchor') or bank is not obj.bank[mode]:return original(d,bank,mode)
            ix=('cost','reanchor').index(mode)
        else:
            if mode not in ('tick','structural') or bank[0] is not obj.surface_bank[mode+'_surface'] or bank[1] is not obj.surface_bank[mode+'_early']:return original(d,bank,mode)
            ix=2+('tick','structural').index(mode)
        if not op.valid(d,mode,('cost','reanchor') if typ==0 else ('tick','structural')):return original(d,bank,mode)
        x,o,g,*_=d;grp=int(g[0,0]);off=int(o[0,0]);key=(grp,off,x.tobytes())
        if 'key' not in cache:
            cache['key']=key
            out=np.empty(234,'f4');haz=np.empty((len(hp.NAMES),2),'i1');surf=np.empty((len(se.NAMES),3),'i1')
            if 0<=grp<6 and fn(of.gemv,x.ctypes.data,off,grp,*pointers[grp],hb.ctypes.data,sd.ctypes.data,None if mem is None else mem.ctypes.data,out.ctypes.data,haz.ctypes.data,surf.ctypes.data):
                def h(v):return v[:1].reshape(1,1),v[1:25].reshape(1,1,6,4),v[25:31].reshape(1,1,6)
                def s(v):return v[:84].reshape(1,1,7,2,6),v[84:86].reshape(1,1,2)
                haz.setflags(write=False)
                cache['values']=(h(out[:31]),h(out[31:62]),s(out[62:148]),s(out[148:]))
                cache['haz']=haz;cache['surf']=surf
                STATS['cooperative_packets']+=1
        if cache['key']!=key or 'values' not in cache:return original(d,bank,mode)
        STATS['original_bank_predictions']+=1
        return cache['values'][ix]
    def hazard(e,gates,mem):
        if cur and gates is cur[0].gates and mem is cur[0].memory and 'haz' in cur[2]:
            # A fitted recipient may coincidentally use the same gates; check
            # exact bank identity (frozen forecasts were copied by HazardEvent).
            if e is cur[0].events.get((cur[2]['trade'],cur[2]['side'],cur[2]['event'])):
                STATS['hazard_policy_packets']+=1;return cur[2]['haz']
        return oldh(e,gates,mem)
    def surface(q,f,d,pred,gates):
        if cur and gates is cur[0].surface_gates and 'surf' in cur[2]:
            v=cur[2]['values']
            if all(pred.get(m) is v[2+i] for i,m in enumerate(('tick','structural'))):
                STATS['surface_policy_packets']+=1;return cur[2]['surf']
        return olds(q,f,d,pred,gates)
    def direct(self,bound,a):
        # Same original observer state transitions, one fused native packet.
        # The generic inherited chain remains mandatory for native fitted
        # recipients or recovery-recording intervals; it is never disabled.
        import h06r4b_event_connection as he
        from . import cooperative_recovery as recovery
        if (bound is None or recovery.REC.events is not None or
            any(st.banks for st in self.states.values()) or
            any(st.banks for st in self.surface_states.values())):
            return None
        trade,f,side,j,actual,actual_open,flags,hi,lo=a
        banks,hb,sd,mem,pointers=bound
        k=(trade,side,j)
        assert self.last<=j<self.cutoff and f<j and k not in self.events
        # Reuse scanner scratch storage; no record retains these arrays.
        if not hasattr(self,'_wu44_scratch'):
            self._wu44_scratch=(np.empty((1,64,40),'f4'),np.empty((1,64),'i4'),np.empty((1,64),'i1'))
        x,o,g=self._wu44_scratch
        x.fill(0);o.fill(-1);g.fill(-1)
        assert he.OBS_GRID.observed_grid(self.e,f,side,j,x.ctypes.data,o.ctypes.data,g.ctypes.data)
        idx=np.flatnonzero(o[0]==j-f);assert len(idx)==1,('missing forced grid',trade,side,j)
        l=int(idx[0]);group=int(g[0,l]);feature=x[0,l].copy()
        out=np.empty(234,'f4');haz=np.empty((len(hp.NAMES),2),'i1');surf=np.empty((len(se.NAMES),3),'i1')
        if not 0<=group<6 or not fn(of.gemv,feature.ctypes.data,j-f,group,*pointers[group],hb.ctypes.data,sd.ctypes.data,None if mem is None else mem.ctypes.data,out.ctypes.data,haz.ctypes.data,surf.ctypes.data):
            # A scanner has already consumed this exact frontier. Fail
            # closed rather than attempting to replay a mutable scanner.
            raise RuntimeError('unqualified fused event after causal scan')
        v=ctx.OWNER.ctx.cash(f,j,side)
        if self.calls%71==0:
            ctx.OWNER.witness(f,side,j,x,o,g);self.prefix_checks+=x.size+o.size+g.size
        out.setflags(write=False);haz.setflags(write=False);feature.setflags(write=False)
        def h(v):return v[:1].reshape(1,1),v[1:25].reshape(1,1,6,4),v[25:31].reshape(1,1,6)
        def sp(v):return v[:84].reshape(1,1,7,2,6),v[84:86].reshape(1,1,2)
        teachers={(1,side),(2,side)}
        if actual==side and (actual_open or flags&4):teachers.add((0,side))
        # Immutable route/state-domain index: never collapses distinct books.
        key=(side,actual==side and bool(actual_open or flags&4))
        if not hasattr(self,'_wu44_routes'):self._wu44_routes={}
        routes=self._wu44_routes.get(key)
        if routes is None:
            routes=frozenset((lane,origin) for lane in he.LANES for origin in ('own','peer') if (lane[:2] if origin=='own' else lane[2:]) in teachers)
            self._wu44_routes[key]=routes
        self.routes.update(routes)
        self.events[k]=dict(fill=f,side=side,event=j,actual=actual,actual_open=bool(actual_open),flags=flags,x=feature,g=group,mark=v,hi=hi,lo=lo,forecasts=MappingProxyType({'cost':h(out[:31]),'reanchor':h(out[31:62])}),routes=routes,choices=haz)
        self.trades.setdefault((trade,side),(f,actual))
        self.calls+=1;self.last=j
        self.state_reads+=len(routes&self.states.keys())
        self.surface_events[k]=({'tick':sp(out[62:148]),'structural':sp(out[148:])},surf)
        self.surface_state_reads+=sum(st.identity.teacher[1]==side and (st.identity.teacher[0]!=0 or actual==side) and recipient in routes for recipient,st in self.surface_states.items())
        STATS['direct_event_packets']+=1;STATS['original_bank_predictions']+=4
        STATS['hazard_policy_packets']+=1;STATS['surface_policy_packets']+=1
        return 1
    def observe(self,*a):
        nonlocal cur
        old=cur
        if not hasattr(self,'_wu44_binding'):self._wu44_binding=bind(self)
        if os.getenv('TL_WU44_DIRECT')=='1':
            try:
                done=direct(self,self._wu44_binding,a)
                if done is not None:return done
            except Exception as exc:
                self.error=repr(exc);self.surface_error=self.error;return 0
        cur=(self,self._wu44_binding,dict(trade=a[0],side=a[2],event=a[3]))
        try:return parent(self,*a)
        finally:cur=old
    B['predict']=lambda d,c,m:event(d,c,m,0)
    E['predict']=lambda d,c,m:event(d,c,m,1)
    hp.choices=hazard
    for m in (nf,pr):
        if m.choices is oldh:m.choices=hazard
    se.choices=surface
    se.SurfaceEvent.observe=observe
    # Remove duplicate rolling-buffer construction when the received tape is
    # immutable and the retained prefix is still physically attached. Mutable
    # sources and detached checkpoints retain the original copying path.
    oldadvance=ctx.Context.advance
    def advance(self,j):
        end=j+1
        if end<=self.next:return
        if self.source.flags.writeable or self.base<self.offset:return oldadvance(self,j)
        if not self.offset<=self.next<=end<=self.offset+len(self.source):raise ValueError('observer suffix frontier')
        while self.next<end:
            n=min(end,self.next+4096);part=self.source[self.next-self.offset:n-self.offset]
            if len(part)==0 or (len(self.q) and part['t'][0]<self.q['t'][-1]) or np.any(part['a']<part['b']) or np.any(np.diff(part['t'])<0):raise ValueError('observer noncausal quote stream')
            # Only received rows, never a future quote. The trim still checks
            # exactly the original window and active fill contexts.
            self.q=self.source[self.base-self.offset:n-self.offset];self.next=n
            self._trim();STATS['attached_prefix_views']+=1
    oldtrim=ctx.Context._trim
    def trim(self):
        if self.source.flags.writeable or self.base<self.offset:return oldtrim(self)
        q=self.q
        if not len(q):return
        now=int(q['t'][-1]);self.active={f:p for f,p in self.active.items() if now-self.time(f)<=32000}
        pre=int(q['t'][-2] if len(q)>1 else q['t'][-1]);t=min(now-120000,pre-30000)
        keep=self.base+int(np.searchsorted(q['t'],t,'left'))
        if self.active:keep=min(keep,min(self.active.values()))
        self.q=q[keep-self.base:];self.base=keep
        self.peak=max(self.peak,len(self.q));self.max_span=max(self.max_span,int(self.q['t'][-1])-int(self.q['t'][0]))
    ctx.Context.advance=advance
    ctx.Context._trim=trim
