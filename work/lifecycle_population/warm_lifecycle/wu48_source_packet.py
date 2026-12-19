"""Exact source inference candidate; three whole specialist packets, no routing changes."""
import ctypes as C
from pathlib import Path
from collections import Counter
import os
import numpy as np
from .formation_reuse import prepare13, prepare14
STATS=Counter()
P=C.c_void_p; I=C.c_int
lib=C.CDLL(str(Path(__file__).with_name('_wu48_source_packet.so')))
blas=C.CDLL(str(next((Path(np.__file__).resolve().parent.parent/'numpy.libs').glob('*openblas64*'))))
gemv=C.cast(blas.scipy_cblas_sgemv64_,P)
dot=C.cast(blas.scipy_cblas_sdot64_,P)
for n,args in {
    'v12_heads':[P,P,P,I,P,P,P], 'v12_scores':[P,P,P],
    'v13_heads':[P,P,P,P,P,P,P], 'v13_scores':[I,P,P,P],
    'v14_heads':[P,P,P,P,P,P,P], 'v14_scores':[P,P,P],
}.items():
    f=getattr(lib,'tl48_'+n);f.argtypes=args;f.restype=None
def bank(arrays):
    if any(a.dtype!=np.float32 or not a.flags.c_contiguous for a in arrays):
        raise ValueError('unsupported source head layout')
    return (P*len(arrays))(*(a.ctypes.data for a in arrays)),tuple(arrays)
def install_owner(v,n,verify=False):
    orig=v.static
    cache={}
    if n==12:
        def model(m):
            h=[v.head[i,m] for i in range(2)];p=v.path[m]
            a=[hh[f'{s}_{k}'] for hh in h for s in range(2) for k in ('probe','local','actual','virtual')]
            a.extend(p[f'{s}_{k}'] for s in range(2) for k in ('path','exclusive'))
            return bank(a)
        def fast(m,g,dc,x):
            if np.size(g)!=1 or np.size(dc)!=160 or np.size(x)!=60 or m==1:
                return orig(m,g,dc,x)
            g=np.asarray(g,'i4').reshape(1);dc=np.asarray(dc,'f4').reshape(1,2,80);x=np.asarray(x,'f4').reshape(1,60)
            if not 0<=int(g[0])<4:return orig(m,g,dc,x)
            o=np.empty((1,631),'f4');o[0,:160]=dc.reshape(160);o[0,160:220]=x[0]
            z=o[0,220:542].reshape(2,161)
            for s in range(2):z[s]=v.r['basis'](dc,x,g,s)[0]
            if m not in cache:cache[m]=model(m)
            w=cache[m][0];r=np.empty(74,'f4');t=np.empty(14,'f4')
            lib.tl48_v12_heads(gemv,dot,z.ctypes.data,int(g[0]),w,r.ctypes.data,t.ctypes.data)
            np.tanh(t,out=t);lib.tl48_v12_scores(r.ctypes.data,t.ctypes.data,o[0,542:].ctypes.data)
            return finish(o,(m,g,dc,x))
    elif n==13:
        def model(m):
            a=[]
            for i in range(2):
                h=v.H[i,m];l=v.L[i,m]
                for s in range(2):
                    a.extend(h[f'{s}_{k}'] for k in ('global_w','local','actual','virtual','neighbor','coverage'))
                    a.append(l[str(s)])
            return bank(a)
        def fast(m,pop,mask,x):
            if np.size(x)!=52 or np.size(mask)!=1 or np.size(pop)!=1 or m==1:
                return orig(m,pop,mask,x)
            x=np.ascontiguousarray(np.asarray(x,'f4').reshape(1,52));mask=np.asarray(mask,'i4').reshape(1)
            p=int(np.asarray(pop).item())
            z,forms=prepare13(x,mask)
            o=np.empty((1,264),'f4');o[0,:52]=x[0];o[0,52:138]=z[0][0];o[0,138:224]=z[1][0]
            if m not in cache:cache[m]=model(m)
            w=cache[m][0];r=np.empty(72,'f4');t=np.empty(16,'f4')
            lib.tl48_v13_heads(gemv,dot,o[0,52:224].ctypes.data,forms.ctypes.data,w,r.ctypes.data,t.ctypes.data)
            np.tanh(t,out=t);lib.tl48_v13_scores(p,r.ctypes.data,t.ctypes.data,o[0,224:].ctypes.data)
            return finish(o,(m,pop,mask,x))
    else:
        def model(m):
            a=[]
            for i in range(2):
                h=v.H[i,m]
                a.extend(h[f'{s}_{k}'] for s in range(2) for k in ('global','actual','virtual'));a.append(h['shadow'])
            return bank(a)
        def fast(m,pop,mask,x):
            if np.size(x)!=72 or np.size(mask)!=1 or np.size(pop)!=1 or m==1:
                return orig(m,pop,mask,x)
            x=np.ascontiguousarray(np.asarray(x,'f4').reshape(1,72));mask=np.asarray(mask,'i4').reshape(1)
            z,cx=prepare14(x,mask)
            o=np.empty((1,417),'f4');o[0,:72]=x[0];o[0,72:175]=z[0][0];o[0,175:278]=z[1][0];o[0,278:351]=cx[0]
            if m not in cache:cache[m]=model(m)
            w=cache[m][0];r=np.empty(44,'f4');t=np.empty(8,'f4')
            lib.tl48_v14_heads(gemv,dot,o[0,72:278].ctypes.data,cx.ctypes.data,w,r.ctypes.data,t.ctypes.data)
            np.tanh(t,out=t);lib.tl48_v14_scores(r.ctypes.data,t.ctypes.data,o[0,351:].ctypes.data)
            return finish(o,(m,pop,mask,x))
    def finish(o,args):
        if not np.isfinite(o).all():raise ArithmeticError('nonfinite source packet')
        if verify:
            b=orig(*args)
            if o.dtype!=b.dtype or o.shape!=b.shape or o.tobytes()!=b.tobytes():
                j=np.flatnonzero(o.view('u4').ravel()!=b.view('u4').ravel())
                raise AssertionError((n,args[0],j[:30].tolist(),o.ravel()[j[:6]],b.ravel()[j[:6]]))
            STATS[f'v{n}_exact']+=1
        STATS[f'v{n}_packet']+=1
        return o
    v.static=fast
    return orig
def install(ns):
    for n in (12,13,14):
        install_owner(ns[f'v{n}'],n,os.getenv('TL_WU48_PACKET_VERIFY')=='1')
def receipt():return dict(STATS)
