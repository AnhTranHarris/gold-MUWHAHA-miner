"""Install the shared R5 basis and scalar V10 density in the original callback table.
All policy and specialist callbacks retain their approved signatures.
Only enable in the candidate runner; check mode runs frozen references as audit.
"""
from pathlib import Path
import ctypes as C
import numpy as np,os,time,traceback
class Bridge:
    def __init__(self,ns,check=False):
        self.ns=ns;self.check=check
        self.lib=C.CDLL(os.environ.get('TL_EVIDENCE_LIB',str(Path(__file__).with_name('density.so'))))
        self.den=self.lib.density_tail;self.den.argtypes=[C.c_void_p,C.c_int64,C.c_int,C.c_void_p];self.den.restype=C.c_int
        self.pending=None;self.density_calls=0;self.density_rows_avoided=0;self.r5_s=0.;self.v10_s=0.;self.checked=0
        self.install()
    def install(self):
        ns=self.ns; check=self.check; typ=ns['R5CB'];arr=ns['arr'];tape=ns['tape']
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'native_r5_owner'))
        from owner import Owner
        self.native=Owner(ns)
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
        return dict(**self.native.receipt(),r5_pairs=self.native.calls,r5_shared_coordinates=202*self.native.calls,r5_compute_s=self.native.s,
                    v10_density_calls=self.density_calls,v10_rows_avoided=self.density_rows_avoided,
                    v10_static_s=self.v10_s,reference_fields=self.checked)

def install(ns):
    return Bridge(ns,os.getenv('TL_EVIDENCE_CHECK')=='1')
