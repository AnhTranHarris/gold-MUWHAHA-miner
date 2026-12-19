"""WU33 causal shared Python observer transport. Original native feature and
policy mathematics are retained; only the quote addressing/diagnostic path changes."""
import ctypes as C
import hashlib
import inspect
import json
import os
import struct
import textwrap
from pathlib import Path
import numpy as np
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
HEADER=struct.Struct('<8sQQQ')
MAGIC=b'TL33CTX1'
class Context:
    def __init__(self,source,offset=0,audit=None):
        if source.dtype!=QT or source.ndim!=1 or not source.flags.c_contiguous:raise ValueError('quote transport dtype')
        self.source=source;self.offset=offset;self.next=offset;self.base=offset;self.q=np.empty(0,QT);self.active={}
        self.count=0;self.peak=0;self.max_span=0;self.audit=audit
    def _trim(self):
        q=self.q
        if not len(q):return
        now=int(q['t'][-1]);self.active={f:p for f,p in self.active.items() if now-self.time(f)<=32000}
        # Retain the actual predecessor even at a session gap. 4N uses the
        # 30s window *before that predecessor*, not a fabricated open.
        pre=int(q['t'][-2] if len(q)>1 else q['t'][-1])
        t=min(now-120000,pre-30000)
        keep=self.base+int(np.searchsorted(q['t'],t,'left'))
        if self.active:keep=min(keep,min(self.active.values()))
        self.q=q[keep-self.base:].copy();self.base=keep
        self.peak=max(self.peak,len(self.q));self.max_span=max(self.max_span,int(self.q['t'][-1])-int(self.q['t'][0]))
    def advance(self,j):
        end=j+1
        if end<self.next:return
        if not self.offset<=self.next<=end<=self.offset+len(self.source):raise ValueError('observer suffix frontier')
        while self.next<end:
            n=min(end,self.next+4096);part=self.source[self.next-self.offset:n-self.offset]
            if len(part)==0 or (len(self.q) and part['t'][0]<self.q['t'][-1]) or np.any(part['a']<part['b']) or np.any(np.diff(part['t'])<0):raise ValueError('observer noncausal quote stream')
            self.q=np.concatenate((self.q,part));self.next=n;self._trim()
    def idx(self,i):
        if not self.base<=i<self.next:raise ValueError(('observer quote outside retained context',i,self.base,self.next))
        return i-self.base
    def time(self,i):return int(self.q['t'][self.idx(i)])
    def capture(self,f):
        self.advance(f)
        p=max(0,f-1);t=self.time(p)-30000
        start=self.base+int(np.searchsorted(self.q['t'],t,'left'))
        if f in self.active and self.active[f]!=start:raise RuntimeError('fill context disagreement')
        self.active[f]=start
        self.record('fill',f,f,0,str(start))
    def cash(self,f,j,s,record=True):
        self.advance(j);a,b=self.idx(f),self.idx(j);q=self.q
        v=int(q['b'][a]-q['a'][b]-2 if s else q['b'][b]-q['a'][a]-2)
        if record:self.record('cash',f,j,s,str(v))
        return v
    def feature(self,f,j,s,record=True):
        from h06r4n_source import N
        self.advance(j)
        if f not in self.active:raise RuntimeError(('missing 4N causal fill context',f,j))
        start=self.active[f];q=self.q[self.idx(start):self.idx(j)+1]
        z,full=N['feature'](q,np.array([f-start],'i4'),np.array([s],'i1'),np.array([-1],'i4'),False)
        z['f']=z['f']+start
        if record:self.record('feature',f,j,s,feature_hash(z,full))
        return z,full
    def atlas(self,f,j,s,ai,record=True):
        from h06r4e_event_connection import scalar_key
        self.advance(j);q=self.q[self.idx(f):self.idx(j)+1]
        v=scalar_key(q,0,s,len(q)-1,ai)
        if record:self.record('atlas',f,j,s,tuple_digest(v),ai)
        return v
    def record(self,op,f,j,s,value,ai=None):
        if self.audit is not None:
            self.audit.write(json.dumps([op,f,j,s,value,ai],separators=(',',':'))+'\n')
        self.count+=1
    def state(self):
        pairs=sorted(self.active.items())
        return HEADER.pack(MAGIC,self.next,self.base,len(pairs))+b''.join(struct.pack('<QQ',f,p) for f,p in pairs)+self.q.tobytes()
    @classmethod
    def restore(cls,raw,source,offset=0,audit=None):
        if len(raw)<HEADER.size:raise ValueError('short observer state')
        magic,n,b,k=HEADER.unpack_from(raw);off=HEADER.size+16*k
        if magic!=MAGIC or b>n or k>100000 or off>len(raw) or len(raw)-off!=(n-b)*QT.itemsize:raise ValueError('observer state shape')
        a=cls(source,offset,audit);a.next=n;a.base=b;a.q=np.frombuffer(raw,dtype=QT,offset=off).copy()
        if not offset<=n<=offset+len(source):raise ValueError('observer attachment frontier')
        if len(a.q) and (np.any(np.diff(a.q['t'])<0) or np.any(a.q['a']<a.q['b'])):raise ValueError('observer state quotes')
        for i in range(k):
            f,p=struct.unpack_from('<QQ',raw,HEADER.size+16*i)
            if f in a.active or not b<=p<=f<n:raise ValueError('observer active fill coordinates')
            a.active[f]=p
        if a.state()!=raw:raise ValueError('noncanonical observer state')
        return a
def feature_hash(z,full):
    h=hashlib.sha256()
    for k in sorted(z):
        a=np.asarray(z[k]);h.update(k.encode());h.update(a.dtype.str.encode());h.update(str(a.shape).encode());h.update(a.tobytes())
    for a in full:h.update(a.tobytes())
    return h.hexdigest()
def tuple_digest(v):return hashlib.sha256(repr(v).encode()).hexdigest()
def packet_digest(*arrays):
    h=hashlib.sha256()
    for a in arrays:h.update(a.tobytes())
    return h.hexdigest()
def replace_method(cls,name,changes,env):
    f=getattr(cls,name);s=textwrap.dedent(inspect.getsource(f))
    for a,b in changes:
        if s.count(a)!=1:raise RuntimeError((cls.__name__,name,a,s.count(a)))
        s=s.replace(a,b,1)
    g=dict(f.__globals__,**env)
    exec(compile(s,f.__code__.co_filename,'exec'),g)
    setattr(cls,name,g[name])
class Owner:
    def __init__(self,source,out):
        self.out=Path(out);self.audit=(self.out/'wu33_observer_events.jsonl').open('w')
        self.ctx=Context(source,audit=self.audit);self.witness_file=(self.out/'wu33_grid_witnesses.jsonl').open('w');self.witness_count=0;self.version=1;self.verified=0
    def witness(self,f,s,j,x,o,g):
        self.witness_file.write(json.dumps([f,s,j,packet_digest(x,o,g)],separators=(',',':'))+'\n');self.witness_count+=1
    def verify(self,q):
        # Original 4A grid owner, constructed ONCE, with strict frontier
        # bounded queries. Sample physical truncation remains independent.
        from h06r4b_event_connection import grid,grid_scan,ptr,W
        lib=C.CDLL(str(W/'h06r4b_observed_grid.so'))
        lib.make.argtypes=[C.c_void_p,C.c_int];lib.make.restype=C.c_void_p
        lib.destroy.argtypes=[C.c_void_p];lib.destroy.restype=None
        lib.observed_grid.argtypes=[C.c_void_p,C.c_int,C.c_int8,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p];lib.observed_grid.restype=C.c_int
        self.witness_file.flush();os.fsync(self.witness_file.fileno());self.witness_file.close()
        h=lib.make(ptr(q),len(q));assert h
        try:
            for i,(f,s,j,digest) in enumerate(map(json.loads,(self.out/'wu33_grid_witnesses.jsonl').open())):
                x=np.zeros((1,64,40),'f4');o=np.full((1,64),-1,'i4');g=np.full((1,64),-1,'i1')
                assert lib.observed_grid(h,f,s,j,ptr(x),ptr(o),ptr(g))
                assert packet_digest(x,o,g)==digest,('4B frozen witness mismatch',f,s,j)
                if i in (0,self.witness_count-1):
                    old=grid.make(ptr(q),j+1)
                    try:xx,oo,gg,*_=grid_scan(old,[f],[s],[j-f],False)
                    finally:grid.destroy(old)
                    assert packet_digest(xx,oo,gg)==digest
                self.verified+=1
        finally:lib.destroy(h)
        self.audit.flush();os.fsync(self.audit.fileno());self.audit.close()
        return dict(witness_packets=self.verified,physical_truncation_retests=min(2,self.witness_count),original_full_index_constructions=1,callback_full_index_constructions=0,
                    callbacks=self.ctx.count,peak_context_rows=self.ctx.peak,maximum_context_span_ms=self.ctx.max_span)
OWNER=None
def setup(source,out):
    global OWNER
    if OWNER is not None:raise RuntimeError('observer owner already installed')
    OWNER=Owner(source,out)
    from h06r4t_event_connection import R61FillConsumer
    from h06r4b_event_connection import HazardEvent
    from h06r4d_event_connection import SurfaceEvent,event_policy
    from h06r4n_event_connection import HypothesisEvent
    from h06r4e_event_connection import AtlasEvent
    import ast
    # 4D event-local policy is the inherited AST cropped before the historical
    # target search. Its quote and fill input parameters are never read.
    import dis
    assert not any(i.opname=='LOAD_FAST' and i.argval in ('q','f') for i in dis.get_instructions(event_policy))
    original=R61FillConsumer._fill
    def fill(self,trade,f,actual):
        OWNER.ctx.capture(f)
        return original(self,trade,f,actual)
    R61FillConsumer._fill=fill
    env={'_owner':OWNER}
    replace_method(HazardEvent,'observe',[
        ("v=int(self.q['b'][j]-self.q['a'][f]-2 if s==0 else self.q['b'][f]-self.q['a'][j]-2)","v=_owner.ctx.cash(f,j,s)"),
        ("   e=grid.make(ptr(self.q),j+1)\n   try:xx,oo,gg,*_=grid_scan(e,[f],[s],[j-f],False)\n   finally:grid.destroy(e)\n   np.testing.assert_array_equal(x,xx);np.testing.assert_array_equal(o,oo);np.testing.assert_array_equal(g,gg);self.prefix_checks+=x.size+o.size+g.size","   _owner.witness(f,s,j,x,o,g);self.prefix_checks+=x.size+o.size+g.size")
    ],env)
    replace_method(HazardEvent,'resolve',[("v=int(self.q['b'][settle]-self.q['a'][f]-2 if s==0 else self.q['b'][f]-self.q['a'][settle]-2)","v=_owner.ctx.cash(f,settle,s)")],env)
    replace_method(SurfaceEvent,'observe',[("super().observe(*args)","super(SurfaceEvent,self).observe(*args)"),("prefix=self.q[:ev['event']+1];self.surface_events[key]=(pred,choices(prefix,ev['fill'],d,pred,self.surface_gates))","self.surface_events[key]=(pred,choices(None,ev['fill'],d,pred,self.surface_gates))")],dict(env,SurfaceEvent=SurfaceEvent))
    replace_method(HypothesisEvent,'observe',[("N['feature'](self.q[:j+1],np.array([f],'i4'),np.array([side],'i1'),np.array([-1],'i4'),False)","_owner.ctx.feature(f,j,side)")],env)
    replace_method(AtlasEvent,'observe',[
        ("scalar_key(self.q[:j+1],f,s,j,ai)","_owner.ctx.atlas(f,j,s,ai)"),
        ("self.q['t'][j]+hz<=self.q['t'][f]+29000","_owner.ctx.time(j)+hz<=_owner.ctx.time(f)+29000")
    ],env)
    # Full-tape gap flags are verifier-only. Build once when finalizing;
    # no inference uses precomputed labels or future gap indicators.
    replace_method(AtlasEvent,'__init__',[("self.gap=gaps(self.q)","self.gap=None")],env)
    old=AtlasEvent.finish
    def finish(self,*a,**kw):
        from h06r4e_event_connection import gaps
        self.gap=gaps(self.q)
        return old(self,*a,**kw)
    AtlasEvent.finish=finish
    from pipeline import HoldPipeline
    old_receipt=HoldPipeline.receipt
    def receipt(self):
        from run_control import atomic_json
        result=old_receipt(self)
        atomic_json(OWNER.out/'observer_verification_receipt.json',OWNER.verify(source))
        return result
    HoldPipeline.receipt=receipt
