"""Native V13 pending queue and causally retired V12/14/15 source records."""
from collections import deque, Counter
from array import array
from pathlib import Path
import ctypes as C
import numpy as np
import bisect
from frozen_math_bridge import Bridge

D=Path(__file__).resolve().parent
F=D.parent/"finite_adaptation"
class MemoryBridge(Bridge):
    def __init__(self,ns,check=False):
        self.memory=Counter()
        self.ns=ns
        super().__init__(ns,check)
        self.bind_v16(ns['v16'])
        self.bind_offer_audit()

    def bind_v12(self,v):
        self.v12=v;old_policy=v.policy;old_teach=v.teach
        # New library with an explicit source timestamp; never infer origin from arrival.
        self.lib=C.CDLL(str(F/'r62_finite.so'))
        P=C.c_void_p;I=C.c_int;L=C.c_int64
        for n,args,ret in [('new',[],P),('free',[P],None),('observe_finite',[P,L,L,I,I,P,P,I],I),
                            ('decide',[P,L,I,I,C.c_float,C.c_float],I),('read',[P,L,I,P],I),
                            ('stat',[P,I],C.c_size_t)]:
            f=getattr(self.lib,'v12_stream_'+n);f.argtypes=args;f.restype=ret
        if self.check:
            import sys
            sys.path.insert(0,str(F))
            from reference import R62Reference
            self.r62_oracles={}
        else:self.r62_oracles=None
        family=None;last=-1;last_dt=-1
        def policy(*args):
            nonlocal family,last,last_dt
            m,g,dt,t,d=args[:5]
            if family is None:family=m
            if m!=family or d<=last or dt<last_dt:raise RuntimeError('V12 single-family chronological authorization violated')
            if v.rows and dt-next(iter(v.rows.values()))['t']>120000:raise RuntimeError('V12 teacher overdue')
            last=d;last_dt=dt
            result=old_policy(*args)
            self.memory['v12_created']+=1
            self.memory['v12_peak']=max(self.memory['v12_peak'],len(v.rows))
            return result
        def teach(*args):
            d=args[4];r=v.rows[d];out=old_teach(*args)
            # The native event graph is the owner of projected output. R62 needs
            # only a compact maturity ticket after source-teacher identity validation.
            for k in ('x','parent','out'):r.pop(k)
            del v.rows[d];self.memory['v12_retired']+=1
            return out
        def previous(m,mode,years=1):
            if m!=family:raise RuntimeError('V12 historical model-family transition not authorized')
            return []
        def stream(m,mode,r,base):
            key=(m,mode)
            if key not in self.streams:
                handle=self.lib.v12_stream_new()
                if not handle:raise RuntimeError('R62 finite state allocation')
                self.streams[key]=[handle,deque(),-1,deque()]
                if self.r62_oracles is not None:self.r62_oracles[key]=R62Reference()
            oracle=self.r62_oracles[key] if self.r62_oracles is not None else None
            st=self.streams[key];dt=r['dt'];pending=st[1];delayed=st[3]
            if dt<st[2]:raise RuntimeError('R62 chronological event reversal')
            def consume(ticket):
                a,s,p=ticket
                y=np.ascontiguousarray(a['label'][1:3],dtype='i4')
                status=self.lib.v12_stream_observe_finite(st[0],dt,a['t'],a['g'],s,p.ctypes.data,y.ctypes.data,int(a['label'][0]))
                if status not in (1,2):raise RuntimeError('R62 finite evidence rejection')
                if oracle is not None:oracle.observe(dt,a['t'],a['g'],s,p,y,int(a['label'][0]))
                if status==2:self.memory['r62_expired_on_arrival']+=1
                self.calls['r62_mature']+=1
            def known(a):return a['label'] is not None and a['teacher']<=r['decision']
            for _ in range(len(delayed)):
                ticket=delayed.popleft()
                if known(ticket[0]):consume(ticket);self.memory['r62_delayed_consumed']+=1
                else:delayed.append(ticket)
            while pending and pending[0][0]['t']+32000<=dt:
                ticket=pending.popleft();a=ticket[0]
                if known(a):consume(ticket)
                else:delayed.append(ticket);self.memory['r62_late']+=1
            # Fail closed on an unresolved stale ticket: no historical reconstruction.
            if delayed and dt-delayed[0][0]['t']>120000:raise RuntimeError('R62 unfulfilled teacher maturity beyond causal bound')
            sc,pr,_=v.fields(r['x'],mode);tb=v.cal[mode,m]['R61_competing'][r['g'],base]
            out=self.lib.v12_stream_decide(st[0],dt,r['g'],base,sc[int(tb[0])],tb[1])
            pending.append((r,out,np.ascontiguousarray(pr,'f4')));st[2]=dt;self.calls['r62']+=1
            self.memory['r62_peak']=max(self.memory['r62_peak'],sum(len(s[1])+len(s[3]) for s in self.streams.values()))
            if out not in (0,1):raise RuntimeError('R62 finite decision failed')
            if oracle is not None:
                got=np.empty(6,'f8')
                assert self.lib.v12_stream_read(st[0],dt,r['g'],got.ctypes.data)
                np.testing.assert_allclose(got,oracle.read(dt,r['g']),rtol=2e-10,atol=1e-10)
                if oracle.decide(dt,r['g'],base,sc[int(tb[0])],tb[1])!=out:
                    raise RuntimeError('R62 finite oracle disagreement')
                self.calls['r62_finite_checked']+=1
            return out
        v.policy=policy;v.teach=teach;v.prev_rows=previous;v.streaming=stream

    def bind_v13(self,v):
        if v.stream:raise RuntimeError('V13 native migration requires fresh state')
        v.streamlib=C.CDLL(str(F/'v13_finite.so'));v._bind_stream()
        lib=v.streamlib;P=C.c_void_p;I=C.c_int;L=C.c_int64
        self.v13_lib=lib
        for n,args,ret in [('new',[],P),('free',[P],None),('step',[P,L,L,I,I,I,P,P,P,P,P],I),
                           ('mature',[P,I,I,I,I],I),('stat',[P,I],C.c_size_t)]:
            f=getattr(lib,'v13_finite_batch_'+n);f.argtypes=args;f.restype=ret
        orig=v.incremental
        state={'handle':None,'shadow':[],'m':None};self.v13_state=state
        def reset_stream(m):
            if state['handle']:lib.v13_finite_batch_free(state['handle'])
            for h in state['shadow']:lib.v13_router_free(h)
            state.update(handle=None,shadow=[],m=m)
            if m>=3:
                state['handle']=lib.v13_finite_batch_new();assert state['handle']
                if self.check:
                    state['shadow']=[lib.v13_router_new(int(k==5)) for mode in range(2) for k in range(11)]
                    assert all(state['shadow'])
            state['th']=np.ascontiguousarray([v.th[mode,m] for mode in range(2)],dtype='f8')
            state['ft']=np.ascontiguousarray([v.ft[mode,m] for mode in range(2)],dtype='f8')
        def incremental(m,pop,mask,dt,t,d,f,x,p):
            xx=np.ascontiguousarray(x,'f4');pp=np.ascontiguousarray(p,'i4');out=np.empty(22,'i4')
            assert state['m']==m and state['handle']
            assert lib.v13_finite_batch_step(state['handle'],dt,t,f,pop,mask,xx.ctypes.data,pp.ctypes.data,state['th'].ctypes.data,state['ft'].ctypes.data,out.ctypes.data)
            self.calls['v13_batched']+=1
            if self.check:
                current=v.stream;v.stream=state['shadow']
                try:ref=orig(m,pop,mask,dt,t,d,f,x,p)
                finally:v.stream=current
                np.testing.assert_array_equal(ref,out);self.calls['v13_checked']+=1
            return out
        def teacher(m,pop,mask,dt,t,d,ordinal,x,o,y,near):
            r=v.byid[d]
            assert r['m']==m and r['dt']==dt and r['t']==t and np.array_equal(o,r['o'])
            if r['y'] is None and v.month==m and state['handle']:
                assert lib.v13_finite_batch_mature(state['handle'],r['f'],int(y[0]),int(y[1]),int(y[2]))
                if self.check:
                    for h in state['shadow']:assert lib.v13_router_mature(h,r['f'],int(y[0]),int(y[1]),int(y[2]))
                self.calls['v13_mature_batched']+=1
            r['y']=y.copy();r['teacher']=ordinal
            return v.targets(pop,mask,y,near,o)
        v.reset_stream=reset_stream;v.incremental=incremental;v.teach=teacher
        policy=v.policy;teacher=v.teach
        last=-1
        def p(*args):
            nonlocal last
            d=args[5]
            if d<=last:raise RuntimeError('V13 reversed offer identity')
            if v.byid and args[3]-next(iter(v.byid.values()))['t']>120000:raise RuntimeError('V13 two-stage teacher overdue')
            last=d;out=policy(*args)
            v.rows[:]=[v.byid[d]]
            self.memory['v13_created']+=1;self.memory['v13_peak']=max(self.memory['v13_peak'],len(v.byid))
            return out
        def t(*args):
            d=args[5];r=v.byid[d];second=r['y'] is not None;out=teacher(*args)
            if second:del v.byid[d];self.memory['v13_retired']+=1
            else:r.pop('x',None);r.pop('p',None);self.memory['v13_early_teacher']+=1
            return out
        v.policy=p;v.teach=t

    def bind_v16(self,v):
        import inspect,textwrap
        reset=v.reset;policy=v.policy;original_teach=v.teach
        state={'last':-1,'dt':-1,'pending':deque(),'flags':{}}
        def init(m):
            if state['last']>=0:raise RuntimeError('V16 unauthorized family transition')
            reset(m);v.rows=Window();v.times=Window()
        def p(*args):
            d,dt=args[1:3]
            if d<=state['last'] or dt<state['dt']:raise RuntimeError('V16 chronological order')
            if state['pending']:
                oldest=v.rows[v.ids[state['pending'][0]]]
                if dt>max(oldest['t']+37000,oldest['dt']+130000):raise RuntimeError('V16 branch teacher overdue')
            out=policy(*args);state['last']=d;state['dt']=dt
            state['pending'].append(d);state['flags'][d]=0
            self.memory['v16_created']+=1;self.memory['v16_peak']=max(self.memory['v16_peak'],len(v.ids))
            return out
        src=textwrap.dedent(inspect.getsource(type(v).teach))
        before="bisect.bisect_right(self.times,r['dt']+90000)"
        assert src.count(before)==1
        src=src.replace(before,"bisect.bisect_right(self.times,r['dt']+90000,lo=self.times.base)")
        env=dict(type(v).teach.__globals__);exec(compile(src,'v16_bounded_teacher','exec'),env)
        bounded=env['teach']
        def t(m,d,kind,y):
            flags=state['flags'];mask=1<<kind
            if d not in flags or flags[d]&mask:raise RuntimeError('V16 duplicate/unknown teacher')
            out=bounded(v,m,d,kind,y)
            flags[d]|=mask
            if kind==0:
                r=v.rows[v.ids[d]];r.pop('x',None);r.pop('original_policy_out',None)
            q=state['pending']
            while q and flags[q[0]]==3:
                old=q.popleft();idx=v.ids.pop(old);del flags[old]
                v.rows.retire(idx+1);v.times.retire(idx+1);self.memory['v16_retired']+=1
            return out
        v.reset=init;v.policy=p;v.teach=t

    def bind_offer_audit(self):
        # The original replay verification needs only the decision ordinal.
        # Never retain a V16 feature/teacher dictionary through the audit port.
        from inherited_dual_entry.forward_entry import ForwardOperationalR99Port
        original=ForwardOperationalR99Port.__init__
        def initialize(port,*args,**kwargs):
            original(port,*args,**kwargs)
            import os
            if os.getenv('TL_OPERATIONAL_REPLAY')=='1':
                import sys
                sys.path.insert(0,str(D.parent/'operational_retirement'))
                from source_operational import CountedOfferJournal
                port.offer_history=CountedOfferJournal()
            else:port.offer_history=OfferIdentityJournal()
            self.offer_audit=port.offer_history
        ForwardOperationalR99Port.__init__=initialize

    def receipt(self):
        r=super().receipt()
        r['bounded_memory']=dict(self.memory,v12_active=len(self.v12.rows),v13_active=len(self.ns['v13'].byid),v16_active=len(self.ns['v16'].ids),
            r62_pending=sum(len(s[1])+len(s[3]) for s in self.streams.values()),
            v13_native_pending=self.v13_stat(0),
            v13_native_peak_sum=self.v13_stat(1),
            v13_native_retired=self.v13_stat(2),qc_offer_identities=len(getattr(self,'offer_audit',())),qc_offer_bytes=getattr(getattr(self,'offer_audit',()),'retained_bytes',4*len(getattr(self,'offer_audit',()))))
        labels=('resident','peak_sum','expired','stale_on_arrival','accepted','capacity_bytes')
        r['finite_adaptation']=dict(horizon_ms=3600000,
            source_age='fill_timestamp',half_life_ms=1800000,
            r62={name:sum(self.lib.v12_stream_stat(x[0],k) for x in self.streams.values()) for k,name in enumerate(labels)},
            v13={name:self.v13_stat(k+3) for k,name in enumerate(labels)},
            v13_late_received=self.v13_stat(10),v13_shared_identity_pending=self.v13_stat(11),
            v13_teacher_identity_consumed=self.v13_stat(12),v13_avoided_fixed_identity_inserts=self.v13_stat(13),
            r62_impulse_bytes=self.lib.v12_stream_stat(next(iter(self.streams.values()))[0],6) if self.streams else 0,
            v13_impulse_bytes=self.v13_stat(9))
        return r

    def v13_stat(self,k):
        return self.v13_lib.v13_finite_batch_stat(self.v13_state['handle'],k) if self.v13_state['handle'] else 0
    def close(self):
        if self.v13_state['handle']:
            self.v13_lib.v13_finite_batch_free(self.v13_state['handle'])
            self.v13_state['handle']=None
        super().close()

class OfferIdentityJournal:
    """Diagnostic identity proof, no trading inputs/labels/feature references."""
    def __init__(self):self.ids=array('i')
    def append(self,row):
        d=int(row['d'])
        if self.ids and d<=self.ids[-1]:raise RuntimeError('nonchronological offer audit')
        self.ids.append(d)
    def __len__(self):return len(self.ids)
    def __iter__(self):return ({'d':d} for d in self.ids)

class Window:
    """Absolute offer ordinal, bounded retained suffix, amortized compaction."""
    def __init__(self):self.data=[];self.base=0;self.head=0
    def __len__(self):return self.base+len(self.data)-self.head
    def __bool__(self):return len(self.data)>self.head
    def append(self,x):self.data.append(x)
    def __getitem__(self,i):
        if isinstance(i,slice):
            start=self.base if i.start is None else i.start;end=len(self) if i.stop is None else min(i.stop,len(self))
            if start<self.base:raise RuntimeError('expired offer ordinal')
            return self.data[self.head+start-self.base:self.head+end-self.base:i.step]
        if i<0:i+=len(self)
        if i<self.base or i>=len(self):raise IndexError(i)
        return self.data[self.head+i-self.base]
    def retire(self,n):
        if not self.base<=n<=len(self):raise RuntimeError('offer watermark reversal')
        new_head=self.head+n-self.base
        for j in range(self.head,new_head):self.data[j]=None
        self.head=new_head;self.base=n
        if self.head>=256 and self.head*2>=len(self.data):self.data=self.data[self.head:];self.head=0
    def __eq__(self,other):
        return len(self)==len(other) and self[self.base:]==other[self.base:]

class Retention:
    """Two separate teacher obligations; retire FIFO only with both complete."""
    def __init__(self,v,version,counter):
        self.v=v;self.version=version;self.c=counter;self.active={};self.order=deque();self.last=-1;self.dt=-1;self.cutoff=-1
        self.maturity_bound=70000 if version==14 else 130000
    def offer(self,d,dt):
        if d<=self.last or dt<self.dt:raise RuntimeError('nonchronological specialist offer')
        if self.order:
            oldest=self.v.byid[self.order[0][0]]
            deadline=oldest['t']+70000 if self.version==14 else max(oldest['t']+37000,oldest['dt']+130000)
            if dt>deadline:raise RuntimeError('specialist teacher overdue at received frontier')
        self.last=d;self.dt=dt;self.active[d]=0;self.order.append((d,dt))
        self.c[f'v{self.version}_created']+=1
        self.c[f'v{self.version}_peak']=max(self.c[f'v{self.version}_peak'],len(self.v.byid))
        if self.version==15:self.prune_offers()
        else:self.offer_peak()
    def taught(self,d,kind):
        mask=1<<kind
        if d not in self.active or self.active[d]&mask:raise RuntimeError('duplicate/unknown specialist teacher')
        self.active[d]|=mask
        if self.active[d]!=3 or d!=self.order[0][0]:return
        while self.order and self.active[self.order[0][0]]==3:
            old,dt=self.order.popleft();del self.active[old];del self.v.byid[old]
            self.c[f'v{self.version}_retired']+=1
        self.prune_offers()
    def offer_peak(self):
        times=self.v.full_dt if self.version==14 else self.v.offer_dt
        self.c[f'v{self.version}_offer_peak']=max(self.c[f'v{self.version}_offer_peak'],sum(len(x)-x.base for x in times))
    def prune_offers(self):
        dtmin=self.order[0][1] if self.order else self.dt+1
        cutoff=dtmin if self.version==14 else min(dtmin,self.dt-90000)
        if cutoff>self.cutoff:
            times=self.v.full_dt if self.version==14 else self.v.offer_dt
            ids=self.v.full if self.version==14 else self.v.offer_ids
            for ts,ix in zip(times,ids):
                n=bisect.bisect_left(ts,cutoff,lo=ts.base)
                ts.retire(n);ix.retire(n)
            self.cutoff=cutoff
        self.offer_peak()
