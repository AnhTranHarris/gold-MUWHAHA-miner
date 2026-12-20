"""Native V13 pending queue and causally retired V12/14/15 source records."""
from collections import deque, Counter
from array import array
from pathlib import Path
import ctypes as C
import numpy as np
import bisect
from frozen_math_bridge import Bridge

D=Path(__file__).resolve().parent
class MemoryBridge(Bridge):
    def __init__(self,ns,check=False):
        self.memory=Counter()
        self.ns=ns
        super().__init__(ns,check)
        self.bind_v16(ns['v16'])
        self.bind_offer_audit()

    def bind_v12(self,v):
        self.v12=v;reference=v.streaming;old_policy=v.policy;old_teach=v.teach
        archive={} if self.check else None
        family=None;last=-1;last_dt=-1
        def policy(*args):
            nonlocal family,last,last_dt
            m,g,dt,t,d=args[:5]
            if family is None:family=m
            if m!=family or d<=last or dt<last_dt:raise RuntimeError('V12 single-family chronological authorization violated')
            if v.rows and dt-next(iter(v.rows.values()))['t']>120000:raise RuntimeError('V12 teacher overdue')
            last=d;last_dt=dt
            result=old_policy(*args)
            if archive is not None:archive[d]=v.rows[d].copy()
            self.memory['v12_created']+=1
            self.memory['v12_peak']=max(self.memory['v12_peak'],len(v.rows))
            return result
        def teach(*args):
            d=args[4];r=v.rows[d];out=old_teach(*args)
            if archive is not None:archive[d].update(label=r['label'],teacher=r['teacher'])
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
            if key not in self.streams:self.streams[key]=[self.lib.v12_stream_new(),deque(),-1,deque()]
            st=self.streams[key];dt=r['dt'];pending=st[1];delayed=st[3]
            if dt<st[2]:raise RuntimeError('R62 chronological event reversal')
            def consume(ticket):
                a,s,p=ticket
                y=np.ascontiguousarray(a['label'][1:3],dtype='i4')
                self.lib.v12_stream_observe(st[0],dt,a['g'],s,p.ctypes.data,y.ctypes.data,int(a['label'][0]))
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
            if archive is not None and not self.memory['r62_late']:
                live=v.rows;v.rows=archive
                try:ref=reference(m,mode,r,base)
                finally:v.rows=live
                if ref!=out:raise RuntimeError('R62 exact causal stream disagreement')
                self.calls['r62_checked']+=1
            return out
        v.policy=policy;v.teach=teach;v.prev_rows=previous;v.streaming=stream

    def bind_v13(self,v):
        if v.stream:raise RuntimeError('V13 native migration requires fresh state')
        v.streamlib=C.CDLL(str(D/'v13_compact.so'));v._bind_stream()
        v.streamlib.v13_router_stat.argtypes=[C.c_void_p,C.c_int];v.streamlib.v13_router_stat.restype=C.c_size_t
        super().bind_v13(v)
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
            port.offer_history=OfferIdentityJournal()
            self.offer_audit=port.offer_history
        ForwardOperationalR99Port.__init__=initialize

    def receipt(self):
        r=super().receipt()
        r['bounded_memory']=dict(self.memory,v12_active=len(self.v12.rows),v13_active=len(self.ns['v13'].byid),v16_active=len(self.ns['v16'].ids),
            r62_pending=sum(len(s[1])+len(s[3]) for s in self.streams.values()),
            v13_native_pending=sum(self.v13_lib.v13_router_stat(h,0) for h in self.ns['v13'].stream),
            v13_native_peak_sum=sum(self.v13_lib.v13_router_stat(h,1) for h in self.ns['v13'].stream),
            v13_native_retired=sum(self.v13_lib.v13_router_stat(h,2) for h in self.ns['v13'].stream),qc_offer_identities=len(getattr(self,'offer_audit',())),qc_offer_bytes=4*len(getattr(self,'offer_audit',())))
        return r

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
