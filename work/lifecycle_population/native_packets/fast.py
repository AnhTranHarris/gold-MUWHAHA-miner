"""Native full V19/V20 stage packets, exact original head graph and stage state.

Frozen coefficient arrays are passed by reference and validated once. Original
origin/wait lifetime stays on its real owner; native kernel retains no history.
All unsupported features fall back to existing stage; every other failure
raises, never silently omits an intelligence path.
"""
from pathlib import Path
import copy, hashlib, os, types
from collections import Counter
import numpy as np
DIRECT=os.getenv('TL_PACKET_TRANSPORT')=='direct'
if DIRECT:from . import _transport as native
else:from . import _packets as native
from speed9 import stage_exact
D=Path(__file__).resolve().parent
STATS=Counter()
PARITY=os.getenv('TL_PACKET_PARITY')=='1'
native.configure(np.tanh,np.cos,np.sin)
def check_array(a,shape):
    assert type(a) is np.ndarray and a.dtype==np.float32 and a.shape==shape and a.flags.c_contiguous and a.dtype.isnative and a.flags.aligned,(a.shape,shape,a.dtype)
    assert np.isfinite(a).all(),'nonfinite frozen model'
    return a
def params(model,n,nc,width):
    mu,sd,A,ph,W=model
    b=tuple(check_array(a,sh) for a,sh in zip(model,((n,),(n,),(n,nc),(nc,),(1+2*n+nc,width))))
    assert (sd>0).all()
    return b
def basis19(h,n,A,phase,nB,heads):
    mu,sd=h['mu'],h['sd'];assert (sd>0).all()
    return (check_array(mu,(n,)),check_array(sd,(n,)),check_array(A,(n,24)),check_array(phase,(24,)),*(check_array(h[key],(nB,w)) for key,w in heads))
def domain(x,width,typ='f4'):
    return type(x) is np.ndarray and x.shape==(width,) and x.dtype==np.dtype(typ) and x.flags.c_contiguous and x.flags.aligned and x.dtype.isnative
def eq(a,b,label):
    for idx,(x,y) in enumerate(zip(a,b)):
        if x.dtype!=y.dtype or x.shape!=y.shape or x.tobytes()!=y.tobytes():
            diff=np.flatnonzero(x.ravel().view('u'+str(x.itemsize))!=y.ravel().view('u'+str(y.itemsize))) if x.dtype==y.dtype and x.shape==y.shape else []
            j=int(diff[0]) if len(diff) else -1
            raise AssertionError((label,idx,j,x.ravel()[j] if j>=0 else x.shape,y.ravel()[j] if j>=0 else y.shape,len(diff)))
def native_call(fn,owner,*args):
    return fn(*args,getattr(owner,'_tl_packet_dest',None)) if DIRECT else fn(*args)
def install_one(owner,parity=PARITY):
    name=type(owner).__name__;source=Path(__import__('inspect').getfile(type(owner)))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=stage_exact.PINS[name]:raise RuntimeError('unqualified native packet source '+name)
    old=owner.stage;typ=name[-2:];stat='v'+typ;state_name='origin' if typ=='19' else 'wait'
    if parity:
        oracle=copy.copy(owner);setattr(oracle,state_name,copy.deepcopy(getattr(owner,state_name)))
        ref=types.MethodType(old.__func__,oracle)
    if typ=='19':
        cal=stage_exact.table(owner.cal,stage_exact.V19_MAIN);pc=stage_exact.table(owner.pc,stage_exact.V19_PAIR)
        main={key:basis19(h,78,owner.A,owner.phase,122,[(f'{key}{s}',w) for s in (0,1) for key,w in [('W',8),('Ac',2),('Vi',1),('Co',1)]]) for key,h in owner.h.items()}
        pair={key:basis19(h,216,owner.AR,owner.PH,294,[(f'{tag}{s}',4) for s in (0,1) for tag in ('cor','all')]) for key,h in owner.ph.items()}
        gates={m:tuple(basis19(owner.g[m,mode,j,tag],78,owner.A,owner.phase,122,[('W',2)]) for mode in (0,1) for j in (1,2) for tag in ('main','pair')) for m in range(3,10)}
        empty_delay=(np.full((2,2,2),np.inf,'f8'),np.zeros((2,2),'i4'))
        def stage(m,origin,d,k,dt,decision,t,pop,eligible,p,x):
            args=(m,origin,d,k,dt,decision,t,pop,eligible,p,x)
            supported=1<=m<=9 and 0<=k<=2 and 0<=pop<=3 and domain(p,2,'i4') and domain(x,72)
            if supported:
                x0,gate=(x.copy(),np.full((2,2,2,2),np.nan,'f4')) if k==0 else owner.origin[origin]
                if m>=3:
                    delay,present=empty_delay
                    # Re-read causally updated delays if they changed; no cached adaptive thresholds.
                    for mode in (0,1):
                        for j in (1,2):
                            v=owner.delay.get((m,mode,j));present[mode,j-1]=v is not None;delay[mode,j-1]=np.inf if v is None else v
                got=native_call(native.v19,owner,m,k,dt,pop,p,x,x0,gate,main.get((m,k)),pair.get((m,k)),gates.get(m),cal[m],pc[m],empty_delay)
                if got is not None:
                    if k==0:owner.origin[origin]=(x0,gate)
                    if k==2:del owner.origin[origin]
                    STATS[stat+'/native']+=1
                else:supported=False
            if not supported:got=old(*args);STATS[stat+'/fallback']+=1
            if parity:
                want=ref(*args);eq(got,want,(stat,m,origin,k));assert owner.origin.keys()==oracle.origin.keys()
                if origin in owner.origin:eq(owner.origin[origin],oracle.origin[origin],(stat,'state',m,origin,k))
                STATS[stat+'/parity']+=1
            return got
    else:
        assert typ=='20'
        cal=stage_exact.table(owner.c,stage_exact.V20_MAIN);pc=stage_exact.table(owner.pc,stage_exact.V20_PAIR)
        main={(m,k):tuple(params(h[f'{k}_{c}_{s}'],(36,36,156)[c],32,5) for c in range(3) for s in (0,1)) for m,h in owner.h.items() for k in range(3)}
        pair={m:tuple(params(h[f'score_{c}_{s}'],(72,116,188)[c],32,5) for c in range(3) for s in (0,1))+tuple(params(h[f'direct_{mode}_{s}'],188,32,2) for mode in (0,1) for s in (0,1)) for m,h in owner.ph.items()}
        gates={(m,k):tuple(params(g[f'{mode}_{k}'],156,32,2) for mode in (0,1)) for m,g in owner.g.items() for k in (0,1)}
        def stage(m,origin,d,k,dt,decision,t,pop,eligible,p,x,reg,px):
            args=(m,origin,d,k,dt,decision,t,pop,eligible,p,x,reg,px)
            supported=1<=m<=9 and 0<=k<=2 and domain(p,2,'i4') and domain(x,72) and domain(reg,84) and domain(px,104)
            if supported:
                state=np.zeros(2,'i4') if k==0 else owner.wait[origin]
                got=native_call(native.v20,owner,m,k,d,origin,decision,dt,p,x,reg,px,state,main.get((m,k)),pair.get(m),gates.get((m,k)),cal[m],pc[m])
                if got is not None:
                    if k==0:owner.wait[origin]=state
                    if k==2:del owner.wait[origin]
                    STATS[stat+'/native']+=1
                else:supported=False
            if not supported:got=old(*args);STATS[stat+'/fallback']+=1
            if parity:
                want=ref(*args);eq(got,want,(stat,m,origin,k));assert owner.wait.keys()==oracle.wait.keys()
                if origin in owner.wait:eq((owner.wait[origin],),(oracle.wait[origin],),(stat,'state',m,origin,k))
                STATS[stat+'/parity']+=1
            return got
    owner.stage=stage
def frame_into(owner,args,dest):
    # The pre-existing receiver buffers are borrowed only for this synchronous
    # callback. No reference to market/output data is retained after return.
    if hasattr(owner,'_tl_packet_dest'):raise RuntimeError('nested packet destination')
    owner._tl_packet_dest=dest
    try:
        got=owner.stage(*args)
        if all(x is y for x,y in zip(got,dest)):
            STATS['direct_transport']+=1
        else:
            for src,dst in zip(got,dest):
                if src is not dst:dst[:]=src
            STATS['original_transport_fallback']+=1
    finally:del owner._tl_packet_dest
def bind_callback19(ns):
    owner=ns['v19'];arr=ns['arr']
    @ns['V19CB']
    def cb(m,origin,d,k,dt,decision,t,pop,eligible,p,x,out,pol,pr):
        try:
            frame_into(owner,(m,origin,d,k,dt,decision,t,pop,eligible,arr(p,'i4',2),arr(x,'f4',72)),
                       (arr(out,'f8',854),arr(pol,'i4',48),arr(pr,'f4',48)))
            return 1
        except BaseException:
            import traceback;ns['errors'].append(traceback.format_exc());return 0
    ns['v19_cb']=cb
def cb20(owner,CB,view,errors,ordinary=False):
    @CB
    def cb(m,origin,d,k,dt,decision,t,pop,eligible,p,x,reg,px,out,pol,pr):
        try:
            frame_into(owner,(m,origin,d,k,dt,decision,t,pop,eligible,view(p,'i4',2),view(x,'f4',72),view(reg,'f4',84),view(px,'f4',104)),
                       (view(out,'f8',696),view(pol,'i4',40),view(pr,'f4',40)))
            return 1
        except BaseException as e:
            import traceback
            errors.append(traceback.format_exc() if ordinary else repr(e));return 0
    return cb
def prepare_bound_transport():
    # Install the direct destination callback in the original R132 constructor
    # BEFORE the earlier stage adapters wrap it. Native initialization binds
    # exactly once. A second bind is deliberately prohibited by the engine.
    if not DIRECT:return
    import inspect,textwrap
    from r132_native_connection import R132Runtime
    fn=R132Runtime.__init__
    path=Path(inspect.getfile(R132Runtime))
    if hashlib.sha256(path.read_bytes()).hexdigest()!='0015c461ebcd5b97879a19749c225f67e5f203914e06ac08aa6a5795902c25c4':
        raise RuntimeError('unqualified R132 callback source')
    text=textwrap.dedent(inspect.getsource(fn))
    prior="a,o,v=self.ref.stage(m,origin,d,k,dt,decision,t,pop,eligible,view(p,'i4',2),view(x,'f4',72),view(reg,'f4',84),view(px,'f4',104));view(out,'f8',WIDTH)[:]=a;view(pol,'i4',40)[:]=o;view(pr,'f4',40)[:]=v;return 1"
    replacement="frame_into(self.ref,(m,origin,d,k,dt,decision,t,pop,eligible,view(p,'i4',2),view(x,'f4',72),view(reg,'f4',84),view(px,'f4',104)),(view(out,'f8',WIDTH),view(pol,'i4',40),view(pr,'f4',40)));return 1"
    if text.count(prior)!=1:raise RuntimeError('R132 exact callback hook unavailable')
    g=dict(fn.__globals__,frame_into=frame_into)
    exec(compile(text.replace(prior,replacement),'<native packets original R132 bind>','exec'),g)
    R132Runtime.__init__=g['__init__']
def install(ns):
    mode=os.getenv('TL_PACKET_STAGE','both')
    if mode not in ('v19','v20','both'):raise ValueError(mode)
    if mode in ('v19','both'):
        install_one(ns['v19'])
        if DIRECT:bind_callback19(ns)
    if mode in ('v20','both'):
        install_one(ns['v20'])
        from r132_native_connection import R132Runtime,CB,view,api,P
        if DIRECT:ns['v20_cb']=cb20(ns['v20'],ns['V20CB'],ns['arr'],ns['errors'],True)
        init=R132Runtime.__init__
        def wrap(self,*a,**kw):
            init(self,*a,**kw);install_one(self.ref);STATS['v20/bound_owner']+=1
            if DIRECT:STATS['v20/direct_bound_owner']+=1
        R132Runtime.__init__=wrap
def receipt():
    return dict(native=native.stats(),calls=dict(STATS),stage=os.getenv('TL_PACKET_STAGE','both'),transport='direct' if DIRECT else 'allocated')
