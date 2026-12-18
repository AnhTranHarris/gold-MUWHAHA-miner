"""Per-event feature ownership. No cached prediction, causal state or model output."""
import os,inspect,hashlib,textwrap,types
from collections import Counter
from pathlib import Path
import numpy as np
from . import _feature_packet as native
native.configure(np.tanh)
STATS=Counter()
PINS={
12:('8956b6568db4d0c44d4b7aecb4e87c6e35f95cdd111461e2dab34f0d07ca2439','925732672c40c3ee81c250d0460be00856117c55bde43eec3ff81f872a8fcb96'),
13:('218e93e1f6fe4c4e8d2b1b840188bd2ae9d2e8af5de26b5be9e3666f4ff5e99a','68ab0eac47639db01dd3956f5abe98580ec36394d56c1118dcafbae241b3a0d7'),
14:('932a4d3763c2fbe56daff7099ce3b5932c3227a322c6eff414e753e728a20a95','3c4fd2303c4a2b4b54fa394df5f4929d1ef87187264578a7cf072753f506810f'),
16:('8c12240b41fa6f16914bf944b0a29a7221b8d108b7ec08b02238d979c55bad14','e0d4097d99a3c9c0714b173a531d92c958489e90316ae3ea54ea8735e004d52a')}
def pin(path,expected):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=expected:raise RuntimeError('unqualified feature source '+str(path))
def eq(a,b,label):
    if a.dtype!=b.dtype or a.shape!=b.shape or a.tobytes()!=b.tobytes():
        j=np.flatnonzero(a.ravel().view('u4')!=b.ravel().view('u4')) if a.dtype==b.dtype==np.float32 and a.shape==b.shape else []
        raise AssertionError((label,len(j),[(int(k),a.ravel()[k].item(),b.ravel()[k].item()) for k in j[:8]]))
def install_one(v,number,verify=False):
    old=v.static;f=old.__func__;mask_adapter=None
    if number==16 and f.__module__=='v16_frozen_domain':
        # Actual R99 operational owner inherits this pinned provenance adapter.
        # Compile only the inner original frozen method; preserve its signed
        # historical mask conversion, not the corrected native nine-source mask.
        pin(inspect.getfile(f),'3a942562867c69dba963946bcc8f60934edf88beaef42eda2087c9f422012978')
        from v16_source import OriginalV16
        mask_adapter=f.__globals__['original_frozen_mask'];f=OriginalV16.static
    pin(inspect.getfile(f),PINS[number][0])
    basis=v.r['basis'];pin(basis.__code__.co_filename,PINS[number][1])
    src=textwrap.dedent(inspect.getsource(f))
    def sub(a,b):
        nonlocal src
        if src.count(a)!=1:raise RuntimeError((number,'feature source hook',a,src.count(a)))
        src=src.replace(a,b,1)
    if number==12:
        def geometry(x,y,g):
            result=native.v12(x,y,int(g[0])) if len(g)==1 and 0<=g[0]<=3 else None
            if result is None:return [basis(x,y,g,s) for s in (0,1)]
            if verify:
                ref=[basis(x,y,g,s) for s in (0,1)]
                for a,b in zip(result,ref):eq(a,b,(number,'geometry'))
                STATS['v12_geometry_fields_verified']+=sum(a.size for a in result)
            STATS['v12_geometry_packets']+=1
            return result
        sub("Z=[self.r['basis'](dc,x,g,s) for s in (0,1)]","Z=_feature_geometry(dc,x,g)")
        sub("out.append(np.column_stack([*pred[0],*pred[1],sc,prob]))","out.extend([*pred[0],*pred[1],sc,prob])")
        sub("out.append(np.column_stack([p[0],e[0],p[1],e[1],s0,s1,.65*s0+.35*s1]))","out.extend([p[0],e[0],p[1],e[1],s0,s1,.65*s0+.35*s1])")
    else:
        statefeat=v.r['statefeat'];pin(statefeat.__code__.co_filename,PINS[number][1])
        def geometry(B):
            result=[native.states(b) for b in B]
            if any(z is None for z in result):return None
            if verify:
                for s in (0,1):
                    for st in range(7):eq(result[s][st:st+1],statefeat(B[s],st),(16,s,st))
                STATS['v16_state_fields_verified']+=sum(a.size for a in result)
            STATS['v16_state_packets']+=1;STATS['v16_duplicate_state_builds_avoided']+=14
            return result
        sub("out=[a['x'],*B]","out=[a['x'],*B];_state_rows=_feature_geometry(B) if n==1 and m>1 else None")
        sub("F=self.r['statefeat'](b,st);g=F[j]@H[f'direct{s}']","F=_state_rows[s][st:st+1] if _state_rows is not None else self.r['statefeat'](b,st);Fj=F[j];g=Fj@H[f'direct{s}']")
        sub("predict(F[j],num_threads=1)","predict(Fj,num_threads=1)")
        # These Actual/virtual terms are independent of the state index and are
        # still calculated separately per side and schedule, in original order.
        sub("vp=np.clip((b@J[f'virtual{s}'])[:,0],0,1)","vp=np.clip((b@J[f'virtual{s}'])[:,0],0,1);ac1=.30*(np.clip(ac[j,1],0,1)-rt);ac0=.12*np.clip(ac[j,0],-2,8);v0=.25*(vi[j]-.5);ap1=.25*(np.clip(ap[:,1],0,1)-rt);ap0=.10*np.clip(ap[:,0],-2,8);vp0=.20*(vp-.5)")
        sub("quality+.30*(np.clip(ac[j,1],0,1)-rt)+.12*np.clip(ac[j,0],-2,8)+.25*(vi[j]-.5)","quality+ac1+ac0+v0")
        sub("quality+.25*(np.clip(ap[:,1],0,1)-rt)+.10*np.clip(ap[:,0],-2,8)+.20*(vp-.5)","quality+ap1+ap0+vp0")
    g=dict(f.__globals__,_feature_geometry=geometry)
    exec(compile(src,f'<V{number} exact feature packet>','exec'),g)
    fast=types.MethodType(g['static'],v)
    def static(*args,**kwargs):
        if kwargs:return old(*args,**kwargs)
        # Route all non-singleton layouts through the exact original method;
        # no changes to historical batch calculations.
        rows=np.size(args[-1])//({12:60,16:2}[number])
        if rows!=1:
            STATS[f'v{number}_multirow_fallback']+=1
            return old(*args)
        result=fast(args[0],args[1],mask_adapter(args[2]),args[3]) if mask_adapter is not None else fast(*args)
        if verify:
            eq(result,old(*args),(number,'complete static'))
            STATS[f'v{number}_static_fields_verified']+=result.size
        STATS[f'v{number}_static_packets']+=1
        return result
    v.static=static
def install(ns):
    verify=os.getenv('TL_FEATURE_PACKET_VERIFY')=='1'
    for n in (12,16):install_one(ns[f'v{n}'],n,verify)
def install_route13(v):
    """Original 22 route owners, delivered through a single native boundary."""
    import ctypes as C
    pin(inspect.getfile(type(v)),PINS[13][0])
    pin(v.streamlib._name,'ddcd8568775b3676e09f4f9efdc007dd563c002d49f1b0763d54b6bcd36ef8dc')
    assert tuple((x[1],x[2]) for x in type(v).incremental.__globals__['CONFIG'])==((0,1),(0,2),(1,3),(2,3),(3,3),(2,3),(2,3),(2,3))
    old=v.incremental;addr=C.cast(v.streamlib.v13_router_step,C.c_void_p).value
    def incremental(m,pop,mask,dt,t,d,f,x,p):
        if type(x) is np.ndarray and x.shape==(264,) and x.dtype in (np.dtype('f4'),np.dtype('f8')) and x.dtype.isnative and 3<=m<=9:
            # Handles re-read from original owner every event; no stored handle
            # across reset_stream, and maturity keeps original binding.
            r=native.routes13(addr,v.stream,int(dt),int(t),int(f),int(pop),int(mask),np.ascontiguousarray(x[224:264],dtype='f4'),np.asarray(p,'i4'),v.th[0,m],v.th[1,m],v.ft[0,m],v.ft[1,m])
            if r is not None:
                STATS['v13_route_packets']+=1;STATS['v13_independent_route_calls_retained']+=22;STATS['v13_python_route_crossings_avoided']+=21
                return r
        STATS['v13_route_fallback']+=1
        return old(m,pop,mask,dt,t,d,f,x,p)
    v.incremental=incremental
