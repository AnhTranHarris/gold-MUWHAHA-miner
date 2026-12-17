"""Native ordered V17 geometry and V18 context keys. Preserve original FP ufuncs/BLAS."""
from pathlib import Path
import ctypes as C,hashlib,inspect,os
import numpy as np
from collections import Counter
D=Path(__file__).resolve().parent;lib=C.CDLL(str(D/'geometry.so'));P=C.c_void_p;I=C.c_int
lib.tl_v17_geometry.argtypes=[P,P,I,P,P,P];lib.tl_v17_geometry.restype=I
lib.tl_v18_keys.argtypes=[P,P,C.c_int64,I,P];lib.tl_v18_keys.restype=I
STATS=Counter()
def verify(o,h):
    if hashlib.sha256(Path(inspect.getfile(type(o))).read_bytes()).hexdigest()!=h:raise RuntimeError('Unqualified source owner')
def install_v17(v,parity=False):
    verify(v,'1e5ec5fcce84489e57d06b5df8f13f6e3321f7eab6db94a108190d5c22abf415')
    old=v.static;basis=v.r['basis'];hx=v.g['hx'];pg=v.pred.__globals__;rg=v.reg.__globals__
    A=basis.__globals__['A'];phase=basis.__globals__['phase']
    def static(m,geo,top,htf,pop):
        if np.size(geo)!=72 or np.size(top)!=84 or np.size(htf)!=84 or np.size(pop)!=1:return old(m,geo,top,htf,pop)
        x=np.concatenate((np.asarray(geo,'f4').reshape(1,72),np.asarray(top,'f4').reshape(1,84)),axis=1);h=np.ascontiguousarray(htf,dtype='f4').reshape(1,84)
        pa=np.asarray(pop,'i4').reshape(-1);a=dict(x=x,pop=pa,f=np.arange(1))
        u=np.tanh(x);hh=np.tanh(h);B=np.empty((2,156),'f4');bs=np.empty((2,211),'f4');gs=np.empty((2,263),'f4')
        if lib.tl_v17_geometry(u.ctypes.data,hh.ctypes.data,int(pa[0]),B.ctypes.data,bs.ctypes.data,gs.ctypes.data)!=1:raise RuntimeError('V17 ABI')
        for side in (0,1):bs[side,157:189]=np.cos(B[side:side+1]@A+phase)[0]
        # The frozen model functions call the same basis twice per mode. Each
        # original full current-row query receives its own exact side vector.
        def one(a0,s,j):
            if a0 is a and isinstance(j,slice) and j.start in (None,0) and j.stop in (None,1) and j.step in (None,1):return bs[s:s+1]
            return basis(a0,s,j)
        def two(a0,s,j,h0):
            if a0 is a and h0 is h and isinstance(j,slice) and j.start in (None,0) and j.stop in (None,1) and j.step in (None,1):return gs[s:s+1]
            return hx(a0,s,j,h0)
        z=[x,h,bs[0:1],bs[1:2],gs[0:1],gs[1:2]]
        pb,ph=pg['basis'],rg['hx'];pg['basis']=one;rg['hx']=two
        try:
            for mode in (0,1):
                sc=np.zeros((3,1,7,2),'f4');co=np.zeros((1,2),'f4');q=np.zeros((1,2),'f4');r=q.copy();rr=np.zeros((2,1,7,2),'f4')
                if m>1:
                    sc,co=v.pred(a,v.H[mode,m],mode,m);q,r=v.reg(a,h,v.G[mode,m],mode,m);rr[0]=q[:,None,:];rr[1]=.65*sc[1]+.35*rr[0]
                z += [sc.transpose(1,0,2,3).reshape(1,42),co,q,r,rr.transpose(1,0,2,3).reshape(1,28)]
        finally:pg['basis']=pb;rg['hx']=ph
        out=np.concatenate(z,axis=1);assert out.shape==(1,1340) and np.isfinite(out).all()
        if parity:
            ref=old(m,geo,top,htf,pop)
            if out.tobytes()!=ref.tobytes():raise AssertionError(f'V17 byte mismatch month {m} columns {np.flatnonzero(out[0].view("u4")!=ref[0].view("u4"))[:10]}')
            STATS['v17_parity']+=1
        STATS['v17_native']+=1;return out
    v.static=static
def install_v18(v,parity=False):
    verify(v,'968e76fb1187574c0788be907d6896967b0f7cdc68946d83d2fd6b278934c5c7')
    old=v.keys
    def keys(x,h,dt,pop):
        if x.shape!=(1,96) or h.shape!=(1,84) or x.dtype!=np.dtype('f4') or h.dtype!=np.dtype('f4') or not x.flags.c_contiguous or not h.flags.c_contiguous or int(dt[0])<0 or not 0<=int(pop[0])<=3:return old(x,h,dt,pop)
        out=np.empty((1,6),'i4')
        if lib.tl_v18_keys(x.ctypes.data,h.ctypes.data,int(dt[0]),int(pop[0]),out.ctypes.data)!=1:raise RuntimeError('V18 key ABI')
        if parity:
            np.testing.assert_array_equal(out,old(x,h,dt,pop));STATS['v18_parity']+=1
        STATS['v18_native']+=1;return out
    v.keys=keys
def install(ns):
    parity=os.getenv('TL_SPEED10_FEATURE_PARITY')=='1'
    install_v17(ns['v17'],parity);install_v18(ns['v18'],parity)
    return STATS
