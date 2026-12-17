"""Exact elimination of repeated pure source work in the existing callback.
The original source predictions, feature geometry, coefficient tables and
chronological states are retained."""
from pathlib import Path
import ctypes as C,os,inspect,textwrap
import numpy as np
P=C.c_void_p
lib=C.CDLL(str(Path(__file__).with_name('density_native.so')))
f=lib.tl_density_last;f.argtypes=[P,C.c_size_t,C.c_size_t,P];f.restype=C.c_int
def density_last(dt):
    if len(dt)==0 or dt.dtype!=np.dtype('i8') or dt.ndim!=1 or dt.strides[0]<8:
        raise ValueError('unsupported V10 density input')
    out=np.empty((1,4),'f4')
    if not f(dt.ctypes.data,len(dt),dt.strides[0],out.ctypes.data):raise ValueError('invalid V10 density chronology')
    return out
def install_v10(v):
    old=v.static;original=v.r['scores'];e=v.e['pack'].__globals__;c=v.c['scorepack'].__globals__
    # Both original expansion functions copy the selected pack before writing.
    assert e['scores'] is original and c['scores'] is original
    def static(m,rows,parent,X,V9,geo,density=None):
        if density is None and len(X)==1:
            try:density=density_last(rows['dt'])
            except ValueError:return old(m,rows,parent,X,V9,geo)
            if os.getenv('TL_SPEED3_PARITY')=='1':
                np.testing.assert_array_equal(density,v.density(rows['dt'].copy())[-1:])
        prev=None;result=None
        def shared(a,b,base,z,coef):
            nonlocal prev,result
            args=(a,b,base,z,coef)
            if prev is not None and all(x is y for x,y in zip(prev,args)):
                return result
            result=original(*args);prev=args;return result
        # Only the duration of this one synchronous static callback.
        v.r['scores']=shared;e['scores']=shared;c['scores']=shared
        try:return old(m,rows,parent,X,V9,geo,density)
        finally:v.r['scores']=original;e['scores']=original;c['scores']=original
    v.static=static
def install_v17(v):
    # At each static event, compute structural and regime basis once per side.
    # The original mode-specific frozen predictions reuse the same a and h.
    old=v.static;basis=v.r['basis'];hx=v.g['hx'];p=v.pred.__globals__;r=v.reg.__globals__
    assert p['basis'] is basis and r['hx'] is hx
    def static(*args,**kw):
        bc={};hc={}
        def b(a,s,idx):
            if isinstance(idx,slice) and idx.start in (None,0) and idx.stop in (None,len(a['f'])) and idx.step in (None,1):
                key=(id(a),s)
                if key not in bc:bc[key]=basis(a,s,idx)
                return bc[key]
            return basis(a,s,idx)
        def h(a,s,idx,htf):
            if isinstance(idx,slice) and idx.start in (None,0) and idx.stop in (None,len(a['f'])) and idx.step in (None,1):
                key=(id(a),s,id(htf))
                if key not in hc:hc[key]=hx(a,s,idx,htf)
                return hc[key]
            return hx(a,s,idx,htf)
        v.r['basis']=b;p['basis']=b;v.g['hx']=h;r['hx']=h
        try:return old(*args,**kw)
        finally:v.r['basis']=basis;p['basis']=basis;v.g['hx']=hx;r['hx']=hx
    v.static=static
applyfn=lib.tl_v18_apply
applyfn.argtypes=[C.c_int,P,P,C.c_size_t,P];applyfn.restype=C.c_int
def apply_many(base,score,threshold):
    s=np.ascontiguousarray(score,'f4');th=np.ascontiguousarray(threshold,'f8')
    if s.ndim!=1 or th.shape!=(len(s),2):raise ValueError('V18 arm shape')
    out=np.empty(len(s),'i4')
    if not applyfn(int(base),s.ctypes.data,th.ctypes.data,len(s),out.ctypes.data):raise ValueError('V18 direction')
    return out.tolist()
def install_v18(v):
    old=v.received
    # v.received is a bound method. Compile only narrow source replacements.
    src=textwrap.dedent(inspect.getsource(type(v).received))
    a="o=[int(self.r['apply'](np.array([b],'i1'),np.array([sc[k]]),self.th[mode,m][j])[0]) for j,k in enumerate((0,0,1,2,3,4))]"
    b="o.extend(int(self.r['apply'](np.array([b],'i1'),np.array([ps[k]]),self.pth[mode,m][k])[0]) for k in range(5))"
    assert src.count(a)==src.count(b)==1
    # Preserve the same comparison semantics even if a nonmatching source
    # dtype is encountered: use the original path as a fallback.
    def apply(self,base,s,th):
        if np.asarray(s).dtype!=np.dtype('f4') or np.asarray(th).dtype!=np.dtype('f8'):
            return [int(self.r['apply'](np.array([base],'i1'),np.array([x]),t)[0]) for x,t in zip(s,th)]
        out=apply_many(base,s,th)
        if os.getenv('TL_SPEED3_PARITY')=='1':
            ref=[int(self.r['apply'](np.array([base],'i1'),np.array([x]),t)[0]) for x,t in zip(s,th)]
            assert out==ref
        return out
    src=src.replace(a,"o=tl_apply(self,b,sc[[0,0,1,2,3,4]],self.th[mode,m])").replace(b,"o.extend(tl_apply(self,b,ps[:5],self.pth[mode,m]))")
    scope=dict(type(v).received.__globals__,tl_apply=apply)
    exec(compile(src,'<native V18 frozen direction arms>','exec'),scope)
    import types
    v.received=types.MethodType(scope['received'],v)
