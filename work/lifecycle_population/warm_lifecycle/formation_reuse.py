"""Exact current-observation V13/V14 geometry and loop-invariant reuse."""
import ctypes as C
import hashlib,inspect,os,textwrap,types
from pathlib import Path
from collections import Counter
import numpy as np

STATS=Counter()
LIB=C.CDLL(str(Path(__file__).with_name('_formation_packet.so')))
P=C.c_void_p;I=C.c_int
for name,args in [('tl_v13_prepare',[P,I,P,P]),('tl_v13_pair',[P,P,P]),('tl_v14_pair',[P,I,P])]:
    f=getattr(LIB,name);f.argtypes=args;f.restype=I
PINS={13:('218e93e1f6fe4c4e8d2b1b840188bd2ae9d2e8af5de26b5be9e3666f4ff5e99a','68ab0eac47639db01dd3956f5abe98580ec36394d56c1118dcafbae241b3a0d7'),
      14:('932a4d3763c2fbe56daff7099ce3b5932c3227a322c6eff414e753e728a20a95','3c4fd2303c4a2b4b54fa394df5f4929d1ef87187264578a7cf072753f506810f')}
FORM=(3,0,1,0,2,0,1,0)
def pair(mask):
    return FORM[mask&7],FORM[(mask>>3)&7]
def exact(a,b,label):
    if a.shape!=b.shape or a.dtype!=b.dtype or a.tobytes()!=b.tobytes():
        raise AssertionError(label)
def pin(path,h):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=h:raise RuntimeError('unqualified formation source '+str(path))
def replace(s,a,b):
    if s.count(a)!=1:raise RuntimeError(('unexpected formation source',a,s.count(a)))
    return s.replace(a,b)
def method(owner,name,mutate,env):
    old=getattr(owner,name);fn=old.__func__
    s=textwrap.dedent(inspect.getsource(fn));g=dict(fn.__globals__)
    # Confirm the compiled original body matches the actual method before editing.
    base={};exec(compile(s,fn.__code__.co_filename,'exec'),base)
    for k in ('co_names','co_varnames','co_argcount','co_kwonlyargcount','co_flags','co_freevars','co_cellvars'):
        assert getattr(base[name].__code__,k)==getattr(fn.__code__,k)
    g.update(env);exec(compile(mutate(s),fn.__code__.co_filename,'exec'),g)
    return old,types.MethodType(g[name],owner)

def prepare13(x,mask):
    z=np.empty((2,52),'f4');forms=np.empty((2,1),'i8');o=np.empty((2,86),'f4')
    assert LIB.tl_v13_prepare(x.ctypes.data,int(mask[0]),z.ctypes.data,forms.ctypes.data)==1
    # Keep per-side original tanh shape/order, not a fused approximation.
    for s in (0,1):np.tanh(z[s:s+1],out=z[s:s+1])
    assert LIB.tl_v13_pair(z.ctypes.data,forms.ctypes.data,o.ctypes.data)==1
    return [o[0:1],o[1:2]],forms
def prepare14(x,mask):
    u=np.tanh(x);o=np.empty((2,103),'f4');cx=np.column_stack([np.ones(1,'f4'),u])
    assert LIB.tl_v14_pair(u.ctypes.data,int(mask[0]),o.ctypes.data)==1
    return [o[0:1],o[1:2]],cx

def install13(v,verify):
    pin(inspect.getfile(type(v)),PINS[13][0]);pin(v.r['form'].__code__.co_filename,PINS[13][1])
    form=v.r['form'];basis=v.r['basis']
    def geometry(x,mask):
        if x.shape!=(1,52) or mask.shape!=(1,) or x.dtype!=np.float32 or not x.flags.c_contiguous:
            raise ValueError('unsupported V13 singleton geometry')
        z,forms=prepare13(x,mask)
        if verify:
            for s in (0,1):
                exact(z[s],basis(x,mask,s),'V13 side geometry')
                exact(forms[s],form(mask,s),'V13 native formation')
            STATS['v13_geometry_verified']+=2
        STATS['v13_geometry_packets']+=1
        return z,forms
    def mutate(s):
        s=replace(s,"z=[self.r['basis'](x,mask,s) for s in (0,1)]","z,forms=_tl_geometry(x,mask)")
        s=replace(s,"ff=self.r['form'](mask,s)","ff=forms[s]")
        s=replace(s,"for k in range(3):\n    i=ff==k;local[i]=","for k in (int(ff[0]),) if int(ff[0])<3 else ():\n    i=ff==k;local[i]=")
        s=replace(s,"base=quality(g)*(.65+.35*cov);lc=quality(local)*(.65+.35*cov);dual=(.82*quality(local)+.14*quality(ac)+.04*v)*(.65+.35*cov);comp=(.90*quality(local)+.10*(.5+.5*np.tanh(nei)))*(.65+.35*cov)",
             "ql=quality(local);cw=.65+.35*cov;base=quality(g)*cw;lc=ql*cw;dual=(.82*ql+.14*quality(ac)+.04*v)*cw;comp=(.90*ql+.10*(.5+.5*np.tanh(nei)))*cw")
        if os.getenv('TL_FEATURE_PACKET_REUSE')=='1':
            s=replace(s,"out.append(np.column_stack([*p,*loc]))","out.extend([*p,*loc])")
        return s
    old,fast=method(v,'static',mutate,{'_tl_geometry':geometry})
    def static(m,pop,mask,x):
        if np.size(x)!=52 or np.size(mask)!=1:
            STATS['v13_static_fallback']+=1;return old(m,pop,mask,x)
        x=np.asarray(x,'f4').reshape(1,52)
        if not x.flags.c_contiguous:return old(m,pop,mask,x)
        ans=fast(m,pop,mask,x)
        if verify:
            exact(ans,old(m,pop,mask,x),'V13 whole static output')
            STATS['v13_static_verified']+=1
        STATS['v13_static_events']+=1
        if m>1:
            STATS['v13_quality_reuses']+=8
            STATS['v13_empty_local_groups_avoided']+=sum(3-int(f<3) for f in pair(int(np.asarray(mask).item())))*2
        return ans
    v.static=static
    def formation(mask):
        ans=pair(int(mask))
        if verify:
            assert ans==tuple(int(form(np.array([mask]),s)[0]) for s in (0,1))
            STATS['v13_route_formation_checks']+=2
        STATS['v13_route_formation_packets']+=1
        STATS['v13_route_formation_reuses']+=10
        return ans
    def mut(s):
        s=replace(s,"out=[];ptr=lambda a:a.ctypes.data","out=[];ptr=lambda a:a.ctypes.data;forms=_tl_formation(mask)")
        return replace(s,"form=int(self.r['form'](np.array([mask]),ss)[0])","form=forms[ss]")
    env={'_tl_formation':formation}
    if os.getenv('TL_POINTER_TRANSPORT')=='1':
        from .pointer_transport import address
        env['_tl_native_address']=address
        old_mut=mut
        def mut(s):
            return replace(old_mut(s),"ptr=lambda a:a.ctypes.data","ptr=_tl_native_address")
    original,inc=method(v,'incremental',mut,env)
    def incremental(m,pop,mask,dt,t,d,f,x,p):
        if not -2147483648<=int(mask)<=2147483647:
            return original(m,pop,mask,dt,t,d,f,x,p)
        return inc(m,pop,mask,dt,t,d,f,x,p)
    v.incremental=incremental
def install14(v,verify):
    pin(inspect.getfile(type(v)),PINS[14][0]);pin(v.r['basis'].__code__.co_filename,PINS[14][1])
    basis=v.r['basis']
    def geometry(x,mask):
        z,cx=prepare14(x,mask)
        if verify:
            for s in (0,1):exact(z[s],basis(x,mask,s),'V14 side geometry')
            exact(cx,np.column_stack([np.ones(1,'f4'),np.tanh(x)]),'V14 original cost basis')
            STATS['v14_geometry_verified']+=2
        STATS['v14_geometry_packets']+=1
        # Original 2 side basis calls each evaluate 3 tanh slices,
        # plus original cost basis evaluates full x. One common tanh instead.
        STATS['v14_tanh_calls_avoided']+=6
        return z,cx
    def mutate(s):
        s=replace(s,"z=[self.r['basis'](x,mask,s) for s in (0,1)];cx=np.column_stack([np.ones(n,'f4'),np.tanh(x)])","z,cx=_tl_geometry(x,mask)")
        if os.getenv('TL_FEATURE_PACKET_REUSE')=='1':
            s=replace(s,"quality=.68*w+.18*margin+.14*(.5+.5*cash);","money=.5+.5*cash;quality=.68*w+.18*margin+.14*money;")
            s=replace(s,".14*(.5+.5*cash)-.04*risk",".14*money-.04*risk")
            s=replace(s,".38*(.5+.5*cash);raw.append(np.column_stack([pred,ac,v]));scores.append(np.column_stack([quality,failure,dual,economic,w]))",".38*money;raw.extend([pred,ac,v]);scores.extend([quality,failure,dual,economic,w])")
            s=replace(s,"out.append(np.column_stack([*scores,*raw,cr,cost]))","out.extend([*scores,*raw,cr,cost])")
        return s
    old,fast=method(v,'static',mutate,{'_tl_geometry':geometry})
    def static(m,pop,mask,x):
        if np.size(x)!=72 or np.size(mask)!=1:
            STATS['v14_static_fallback']+=1;return old(m,pop,mask,x)
        x=np.asarray(x,'f4').reshape(1,72)
        if not x.flags.c_contiguous:return old(m,pop,mask,x)
        ans=fast(m,pop,mask,x)
        if verify:
            exact(ans,old(m,pop,mask,x),'V14 whole static output')
            STATS['v14_static_verified']+=1
        STATS['v14_static_events']+=1;return ans
    v.static=static
def install(ns):
    verify=os.getenv('TL_FORMATION_VERIFY')=='1' or os.getenv('TL_FEATURE_PACKET_VERIFY')=='1'
    install13(ns['v13'],verify);install14(ns['v14'],verify)
    if os.getenv('TL_FEATURE_PACKET_REUSE')=='1':
        from warm_lifecycle.feature_packet_reuse import install_route13
        install_route13(ns['v13'])
    return STATS
