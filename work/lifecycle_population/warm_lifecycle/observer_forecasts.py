"""Single frontier event packet, separate original banks, no authority change."""
import ctypes as C, pathlib, os
import numpy as np
from collections import Counter
from . import observer_packet as op
P=C.c_void_p
lib=C.CDLL(str(pathlib.Path(__file__).with_name('_observer_forecasts.so')))
kernel=lib.tl_observer_forecasts
kernel.argtypes=[P]*9;kernel.restype=C.c_int
blas_path=next((pathlib.Path(np.__file__).resolve().parent.parent/'numpy.libs').glob('*openblas64*'))
blas=C.CDLL(str(blas_path));gemv=C.cast(blas.scipy_cblas_sgemv64_,P)
STATS=Counter()
def packet(x,g,b,d):
    banks=(b['cost'],b['reanchor'],d['tick'][0],d['tick'][1],d['structural'][0],d['structural'][1])
    shapes=((6,45,31),(6,157,31),(6,30,7,2,6),(6,30,2),(6,72,7,2,6),(6,72,2))
    if not all(op.matches(a,s) and a.flags.c_contiguous for a,s in zip(banks,shapes)):return None
    a=np.ascontiguousarray(x); out=np.empty(234,'f4')
    if not kernel(gemv,a.ctypes.data,*(v[g].ctypes.data for v in banks),out.ctypes.data):return None
    def B(v):return v[:1].reshape(1,1),v[1:25].reshape(1,1,6,4),v[25:31].reshape(1,1,6)
    def D(v):return v[:84].reshape(1,1,7,2,6),v[84:86].reshape(1,1,2)
    return B(out[:31]),B(out[31:62]),D(out[62:148]),D(out[148:])
def install():
    from h06r4b_source import B
    from h06r4d_source import E
    from h06r4d_event_connection import SurfaceEvent
    origb,origd=B['predict'],E['predict'];parent=SurfaceEvent.observe
    cur=None;verify=os.getenv('TL_WU39_FORECAST_VERIFY')=='1'
    def invoke(d,bank,mode,typ):
        nonlocal cur
        original=origb if typ==0 else origd
        if cur is None or not op.valid(d,mode,('cost','reanchor') if typ==0 else ('tick','structural')):
            return original(d,bank,mode)
        obj,cache=cur
        bb=obj.bank;dd=obj.surface_bank
        if not all(m in bb for m in ('cost','reanchor')) or not all(m in dd for m in ('tick_surface','tick_early','structural_surface','structural_early')):
            return original(d,bank,mode)
        if typ==0:
            if bank is not bb[mode]:return original(d,bank,mode)
            index=('cost','reanchor').index(mode)
        else:
            if bank[0] is not dd[mode+'_surface'] or bank[1] is not dd[mode+'_early']:return original(d,bank,mode)
            index=2+('tick','structural').index(mode)
        x,o,g,*_=d;k=(int(g[0,0]),x.tobytes())
        if 'key' not in cache:
            cache['key']=k
            cache['values']=packet(x,k[0],bb,{m:(dd[m+'_surface'],dd[m+'_early']) for m in ('tick','structural')})
            STATS['packets']+=int(cache['values'] is not None)
        if cache['key']!=k or cache['values'] is None:return original(d,bank,mode)
        vals=cache['values'][index]
        if verify:
            for a,b in zip(vals,original(d,bank,mode)):
                op.exact(a,b,'fused BLAS forecast');STATS['checked_fields']+=a.size
        STATS['predictions']+=1
        return vals
    def observer(self,*a):
        nonlocal cur
        old=cur;cur=(self,{})
        try:return parent(self,*a)
        finally:cur=old
    B['predict']=lambda d,c,m:invoke(d,c,m,0)
    E['predict']=lambda d,c,m:invoke(d,c,m,1)
    SurfaceEvent.observe=observer
