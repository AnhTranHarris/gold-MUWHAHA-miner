"""Install the shared R5 basis and scalar V10 density in the original callback table.
All policy and specialist callbacks retain their approved signatures.
Only enable in the candidate runner; check mode runs frozen references as audit.
"""
from pathlib import Path
import ctypes as C
import numpy as np,os,time,traceback
from r5_shared import SharedR5
class Bridge:
    def __init__(self,ns,check=False):
        self.ns=ns;self.check=check;self.r5=SharedR5(ns['v3'],True,True)
        self.lib=C.CDLL(os.environ.get('TL_EVIDENCE_LIB',str(Path(__file__).with_name('density.so'))))
        self.den=self.lib.density_tail;self.den.argtypes=[C.c_void_p,C.c_int64,C.c_int,C.c_void_p];self.den.restype=C.c_int
        self.pending=None;self.density_calls=0;self.density_rows_avoided=0;self.r5_s=0.;self.v10_s=0.;self.checked=0
        self.install()
    def install(self):
        ns=self.ns; check=self.check; typ=ns['R5CB'];arr=ns['arr'];tape=ns['tape']
        old_a=ns['r5a_cb'];old_b=ns['r5b_cb']
        @typ
        def a(p,n,x,out):
            try:
                if self.pending is not None:raise RuntimeError("Unconsumed R5B packet")
                xx=arr(x,'f4',234).reshape(1,234)
                start=time.perf_counter()
                ra,rb=self.r5.pair(xx,tape(p,n),[n]);self.r5_s+=time.perf_counter()-start
                if check:
                    ref=np.empty(224,'f4');assert old_a(p,n,x,ref.ctypes.data);np.testing.assert_array_equal(ref,ra[0]);self.checked+=len(ref)
                arr(out,'f4',224)[:]=ra[0];self.pending=(p,n,xx.tobytes(),rb[0])
                return 1
            except BaseException:ns['errors'].append(traceback.format_exc());return 0
        @typ
        def b(p,n,x,out):
            try:
                if self.pending is None:raise RuntimeError("Missing R5A joint packet")
                pp,nn,signature,rb=self.pending
                if pp!=p or nn!=n or signature!=arr(x,'f4',234).tobytes():raise RuntimeError("R5 frontier identity")
                if check:
                    ref=np.empty(383,'f4');assert old_b(p,n,x,ref.ctypes.data);np.testing.assert_array_equal(ref,rb);self.checked+=len(ref)
                arr(out,'f4',383)[:]=rb;self.pending=None;return 1
            except BaseException:ns['errors'].append(traceback.format_exc());return 0
        ns['r5a_cb']=a;ns['r5b_cb']=b
        v10=ns['v10'];original=v10.static
        def static(m,rows,parent,X,V9,geo,density=None):
            if density is not None or len(X)!=1:return original(m,rows,parent,X,V9,geo,density)
            dt=rows['dt'];out=np.empty((1,4),'f4')
            start=time.perf_counter()
            if dt.dtype!=np.dtype('<i8') or not self.den(dt.ctypes.data,dt.strides[0],len(dt),out.ctypes.data):
                raise RuntimeError("V10 density ABI")
            self.density_calls+=1;self.density_rows_avoided+=len(rows)-1
            result=original(m,rows,parent,X,V9,geo,out);self.v10_s+=time.perf_counter()-start
            if check:
                reference=original(m,rows,parent,X,V9,geo);np.testing.assert_array_equal(reference,result);self.checked+=result.size
            return result
        v10.static=static
    def receipt(self):
        if self.pending is not None:raise RuntimeError("Unconsumed final R5B packet")
        return dict(r5_pairs=self.r5.calls,r5_shared_coordinates=self.r5.shared,r5_compute_s=self.r5_s,
                    v10_density_calls=self.density_calls,v10_rows_avoided=self.density_rows_avoided,
                    v10_static_s=self.v10_s,reference_fields=self.checked)

def install(ns):
    return Bridge(ns,os.getenv('TL_EVIDENCE_CHECK')=='1')
