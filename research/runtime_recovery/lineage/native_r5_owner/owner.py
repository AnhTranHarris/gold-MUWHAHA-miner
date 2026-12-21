"""Event-local, paired native R5 specialist owner; no historical replay."""
from pathlib import Path
import ctypes as C
import numpy as np
import os,time,traceback
P=C.c_void_p;I=C.c_int
MODES=('ledger','imitation','hybrid','native','economic','transfer')
HEADS=('ledger','imitation','native','economic')
def ptr(x):return x.ctypes.data
class Owner:
    def __init__(self,ns):
        self.ns=ns;self.check=os.getenv('TL_FUSION_CHECK')=='1';self.o=ns['v3'];self.lib=C.CDLL(str(Path(__file__).with_name('r5_kernel.so')))
        self.pair=self.lib.r5_pair;self.pair.argtypes=[P,I,P,P,P,P,P,P,P];self.pair.restype=I
        self.cde=self.lib.r5_cde;self.cde.argtypes=[P]*8;self.cde.restype=I
        o=self.o;names=list(o.coeff[True]['names']);self.ix=np.array([names.index(k) for k in o.coeff[False]['names']],'i4')
        assert len(names)==180 and len(self.ix)==101
        self.w=[np.ascontiguousarray([o.coeff[e][f'{h}_{s}'] for s in (0,1) for h in HEADS],'f4') for e in (False,True)]
        self.ch=[np.array([MODES.index(o.selection['chosen'][str(e)][k]) for k in ('buy','sell')],'i4') for e in (False,True)]
        self.life=np.ascontiguousarray([o.life[f'{t}_{s}_{k}'].T for s in (0,1) for t in ('reference','native') for k in range(4)],'f4')
        self.cfg=np.array([o.life['pivot'],o.selection['blend_weight'],o.selection['scale']],'f4')
        self.th=np.array([o.life_select['thresholds'][k] for k in o.names],'f8')
        assert self.life.shape==(16,5,180)
        self.pending=None;self.calls=0;self.life_calls=0;self.checked=0;self.max_abs=0.;self.s=0.;self.cde_s=0.
        self.install()
    def audit(self,k,a,r,disc):
        if not np.array_equal(a[disc],r[disc]):raise RuntimeError(f'{k} decision mismatch {a[disc]} / {r[disc]}')
        self.max_abs=max(self.max_abs,float(np.max(np.abs(a-r))))
        np.testing.assert_allclose(a,r,rtol=7e-6,atol=7e-6,err_msg=k)
        self.checked+=len(a)
    def install(self):
        ns=self.ns;arr=ns['arr'];typ=ns['R5CB'];r5a=ns['r5a_cb'];r5b=ns['r5b_cb'];r5cde=ns['r5cde_cb'];infer=ns['infer']
        @typ
        def a(p,n,x,out):
            try:
                if self.pending is not None:raise RuntimeError('R5B pending')
                start=time.perf_counter();rb=np.empty(383,'f4');assert self.pair(p,n,x,ptr(self.ix),ptr(self.w[0]),ptr(self.w[1]),ptr(self.ch[0]),out,ptr(rb))
                self.s+=time.perf_counter()-start;self.calls+=1
                self.pending=(p,n,arr(x,'f4',234).tobytes(),rb)
                if self.check:
                    ref=np.empty(224,'f4');assert r5a(p,n,x,ptr(ref));self.audit('R5A',arr(out,'f4',224),ref,slice(222,224))
                return 1
            except BaseException:ns['errors'].append(traceback.format_exc());return 0
        @typ
        def b(p,n,x,out):
            try:
                pp,nn,key,rb=self.pending
                if pp!=p or nn!=n or key!=arr(x,'f4',234).tobytes():raise RuntimeError('R5 frontier identity')
                if self.check:
                    ref=np.empty(383,'f4');assert r5b(p,n,x,ptr(ref));self.audit('R5B',rb,ref,slice(380,383))
                arr(out,'f4',383)[:]=rb;self.pending=None;return 1
            except BaseException:ns['errors'].append(traceback.format_exc());return 0
        @ns['R5CDECB']
        def cde(p,n,x,b,out):
            try:
                start=time.perf_counter();parent=np.ascontiguousarray(infer(arr(x,'f4',234).reshape(1,234)[:,:128])[:,4:6],'f4')
                assert self.cde(x,b,ptr(parent),ptr(self.life),ptr(self.cfg),ptr(self.ch[1]),ptr(self.th),out)
                self.cde_s+=time.perf_counter()-start;self.life_calls+=1
                if self.check:
                    ref=np.empty(146,'f4');assert r5cde(p,n,x,b,ptr(ref));self.audit('R5CDE',arr(out,'f4',146),ref,[2,5,*range(130,146)])
                return 1
            except BaseException:ns['errors'].append(traceback.format_exc());return 0
        ns.update(r5a_cb=a,r5b_cb=b,r5cde_cb=cde)
    def receipt(self):
        if self.pending is not None:raise RuntimeError('unconsumed R5 packet')
        return dict(r5_native_pairs=self.calls,r5_native_cde=self.life_calls,r5_native_s=self.s,r5_cde_s=self.cde_s,r5_reference_fields=self.checked,r5_reference_max_abs=self.max_abs)
