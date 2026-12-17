"""Native route-only acceleration of pinned V19/V20; retain every model and source clock.
Original stages still compute all model geometry, scores, gates and state. The
original source is the oracle; optional live stage packet parity never changes
the causal ordering. V21 uses the same two-row table reduction on one state.
"""
import ctypes as C
from pathlib import Path
import hashlib,inspect,textwrap,types,os,ast
from collections import Counter
import numpy as np
D=Path(__file__).resolve().parent
P=C.c_void_p; I=C.c_int; L=C.c_int64
lib=C.CDLL(str(D/'stage_routes.so'))
lib.tl_v19_route.argtypes=[I,I]+[P]*10
lib.tl_v19_route.restype=I
lib.tl_v20_route.argtypes=[I,I,L,L,L,L]+[P]*11
lib.tl_v20_route.restype=I
PINS={'OriginalV19':'ec136ee2ca0d308bb3864b9b2b50b5fb2057e725658766d0280439370fd87e27',
      'OriginalV20':'94443649121079976a22b56de84f9426327ffb4955746b9345a5c71a18199352',
      'OriginalV21':'327df708bab90417fead8c213f0da41f31d68baf4e62618653dc84fd3b196219'}
V19_MAIN=('R121_proxy','R122_innovation','R123_contrastive','R123_dualbook','R124_selective1','R124_selective2','R125_quality','R125_volume')
V19_PAIR=('R126_update1','R126_update2','R127_quality','R128_cash','R128_accuracy')
V20_MAIN=('R129_hazard','R130_liquidity','R131_joint','R132_serial_wait','R134_quality','R134_volume')
V20_PAIR=('R133_passage','R133_indicator','R133_cooperative','R135_direct')
STATS=Counter()
def table(bank,names):
    return {m:np.ascontiguousarray([bank[m,s].loc[list(names)].to_numpy(dtype='f8') for s in (0,1)]) for m in range(1,10)}
def ptr(a,dtype,shape):
    if a.dtype!=np.dtype(dtype) or a.shape!=shape or not a.flags.c_contiguous:raise ValueError(f'Native stage ABI {a.dtype}/{a.shape}, expected {dtype}/{shape}')
    return a.ctypes.data
def install_one(owner,parity=False):
    name=type(owner).__name__;source=Path(inspect.getfile(type(owner)))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=PINS[name]:raise RuntimeError(f'Unqualified source {source}')
    old=owner.stage;original=type(owner).stage
    cached_mean=name=='OriginalV21' and original.__code__.co_filename=='<V21 cached frozen mean>'
    if cached_mean:
        # Preserve the installed WU10 precomputed immutable mean exactly.
        # Reconstruct its single pinned source edit before applying our packing edit.
        cls=next(x for x in ast.parse(source.read_text()).body if isinstance(x,ast.ClassDef) and x.name==name)
        node=next(x for x in cls.body if isinstance(x,ast.FunctionDef) and x.name=='stage')
        s=textwrap.dedent(''.join(source.read_text().splitlines(True)[node.lineno-1:node.end_lineno]))
        s=s.replace('tab.mean(0)[state]','self._tl_mean[m][state]')
        check_scope=dict(original.__globals__);exec(compile(s,'<verified WU10 cached mean>','exec'),check_scope)
        check=check_scope['stage'].__code__
        if (check.co_code,check.co_consts,check.co_names)!=(original.__code__.co_code,original.__code__.co_consts,original.__code__.co_names):raise RuntimeError('Unqualified installed V21 acceleration')
    else:s=textwrap.dedent(inspect.getsource(old))
    if name=='OriginalV19':
        main=table(owner.cal,V19_MAIN);pair=table(owner.pc,V19_PAIR)
        delay=np.empty((2,2,2),'f8');present=np.empty((2,2),'i4')
        def route(self,m,k,p,sc,ps,gate):
            for mode in (0,1):
                for j in (1,2):
                    v=self.delay.get((m,mode,j))
                    present[mode,j-1]=v is not None
                    delay[mode,j-1]=np.inf if v is None else v
            o=np.empty(48,'i4');pr=np.empty(48,'f4')
            assert lib.tl_v19_route(m,k,ptr(p,'i4',(2,)),ptr(sc,'f4',(6,2)),ptr(ps,'f4',(2,2)),ptr(gate,'f4',(2,2,2,2)),main[m].ctypes.data,pair[m].ctypes.data,delay.ctypes.data,present.ctypes.data,o.ctypes.data,pr.ctypes.data)
            STATS['v19_native']+=1;return o,pr
        begin=s.index(' o=np.full(POLICIES');end=s.index(' a=np.r_[x,raw',begin)
        s=s[:begin]+' o,pr=tl_route(self,m,k,p,sc,ps,gate)\n'+s[end:]
        s=s.replace('np.r_[x,raw,b,hd,sc.ravel(),fx,pb,ph,ps.ravel(),gate.ravel()].astype(\'f8\')','np.concatenate((x,raw,b,hd,sc.ravel(),fx,pb,ph,ps.ravel(),gate.ravel()),dtype=\'f8\')')
        state_name='origin'
    elif name=='OriginalV20':
        main=table(owner.c,V20_MAIN);pair=table(owner.pc,V20_PAIR)
        def route(self,m,k,d,origin,decision,dt,p,sc,full,gate,ps,ds,state):
            o=np.empty(40,'i4');pr=np.empty(40,'f4')
            assert lib.tl_v20_route(m,k,d,origin,decision,dt,ptr(p,'i4',(2,)),ptr(sc,'f4',(3,2)),ptr(full,'f4',(2,)),ptr(gate,'f4',(2,2)),ptr(ps,'f4',(3,2)),ptr(ds,'f4',(2,2)),main[m].ctypes.data,pair[m].ctypes.data,ptr(state,'i4',(2,)),o.ctypes.data,pr.ctypes.data)
            STATS['v20_native']+=1;return o,pr
        begin=s.index(';o=np.full(40');end=s.index(' a=np.r_[x,reg',begin)
        s=s[:begin]+'\n o,pr=tl_route(self,m,k,d,origin,decision,dt,p,sc,full,gate,ps,ds,state)\n'+s[end:]
        s=s.replace('np.r_[x,reg,raw,head.ravel(),sc.ravel(),full,gate.ravel(),px,p_raw,ph.ravel(),ps.ravel(),pd.ravel(),ds.ravel(),state].astype(\'f8\')','np.concatenate((x,reg,raw,head.ravel(),sc.ravel(),full,gate.ravel(),px,p_raw,ph.ravel(),ps.ravel(),pd.ravel(),ds.ravel(),state),dtype=\'f8\')')
        state_name='wait'
    else:
        route=None;state_name='wait'
        if not cached_mean:
            assert s.count('tab.mean(0)[state]')==1
            s=s.replace('tab.mean(0)[state]','tab[:,state].mean(0)')
        s=s.replace('np.r_[du,reg,morph,basis,pred.ravel(),sc.ravel(),dist.ravel(),a.ravel(),state,gates].astype(\'f8\')','np.concatenate((du,reg,morph,basis,pred.ravel(),sc.ravel(),dist.ravel(),a.ravel(),np.array([state]),gates),dtype=\'f8\')')
    scope=dict(original.__globals__,tl_route=route);exec(compile(s,f'<speed9 {name}>','exec'),scope);fast=types.MethodType(scope['stage'],owner)
    if parity:
        import copy
        oracle=copy.copy(owner);setattr(oracle,state_name,copy.deepcopy(getattr(owner,state_name)))
        def check(*a,**kw):
            # Same immutable predictors, independent causal stage state.
            got=fast(*a,**kw);ref=original(oracle,*a,**kw)
            for x,y in zip(got,ref):
                if x.dtype!=y.dtype or x.shape!=y.shape or x.tobytes()!=y.tobytes():raise AssertionError(f'{name} packet mismatch at {a[:4]}')
            u=getattr(owner,state_name);v=getattr(oracle,state_name)
            assert u.keys()==v.keys()
            # Origin entries carry arrays; compare state at the active origin.
            origin=a[1]
            if origin in u:
                for x,y in zip(np.atleast_1d(u[origin]).tolist(),np.atleast_1d(v[origin]).tolist()) if name!='OriginalV19' else zip(u[origin],v[origin]):
                    np.testing.assert_equal(x,y)
            STATS[name+'_parity']+=1;return got
        owner.stage=check
    else:owner.stage=fast
def install(ns):
    parity=os.getenv('TL_SPEED9_STAGE_PARITY')=='1'
    for k in ('v19','v20','v21'):install_one(ns[k],parity)
    # R132 binds a separate original V20 owner after callbacks() / ACCEL.
    # Its callback reads self.ref at each event; accelerate that same owner,
    # not a replacement receiver or an unused preview model.
    from r132_native_connection import R132Runtime
    original_init=R132Runtime.__init__
    def init(self,*a,**kw):
        original_init(self,*a,**kw)
        install_one(self.ref,parity)
        STATS['r132_bound_owner']+=1
    R132Runtime.__init__=init
    return STATS
