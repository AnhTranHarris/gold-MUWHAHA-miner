from pathlib import Path
import ctypes as C,os,numpy as np
D=Path(__file__).resolve().parent;P=C.c_void_p;I=C.c_int
lib=C.CDLL(str(D/'r2_stream.so'));lib.r2_create.restype=P;lib.r2_free.argtypes=[P];lib.r2_free.restype=None;lib.r2_next.argtypes=[P,P,I,P];lib.r2_next.restype=I
class Scanner:
 def __init__(self,original):
  self.original=original;self.h=lib.r2_create();self.calls=0;self.parity=0;self.fallback=0
 def __del__(self):
  if self.h:lib.r2_free(self.h)
 def __call__(self,p,n,out):
  result=lib.r2_next(self.h,p,n,out)
  if result==-1:
   lib.r2_free(self.h);self.h=lib.r2_create();self.fallback+=1;return self.original(p,n,out)
  if not result:self.fallback+=1;return self.original(p,n,out)
  self.calls+=1
  if os.getenv('TL_R2_PARITY')=='1':
   ref=np.empty(228,'f4');assert self.original(p,n,ref.ctypes.data)==1
   got=np.ctypeslib.as_array((C.c_float*228).from_address(out))
   np.testing.assert_array_equal(got,ref,err_msg=f'R2 {n}');self.parity+=1
  return 1
def install(ns):
 s=ns['scan2'];r=Scanner(s.aovl_r2_feature);s.aovl_r2_feature=r;return r
