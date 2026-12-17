"""Fast path ONLY for evidence transport's equality validation.
All source arithmetic/callbacks are unchanged; mismatches use the original
NumPy checker, including NaNs, signed zeros, shape, dtype and errors.
"""
import ctypes as C, numpy as np
_lib=C.CDLL(None);_lib.memcmp.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t];_lib.memcmp.restype=C.c_int
def bytes_equal(a,b):
 return (type(a) is np.ndarray and type(b) is np.ndarray and a.dtype==b.dtype and a.shape==b.shape
         and a.dtype.kind in 'biufc' and a.flags.c_contiguous and b.flags.c_contiguous
         and _lib.memcmp(a.ctypes.data,b.ctypes.data,a.nbytes)==0)
class TestingProxy:
 def __getattr__(self,name):return getattr(np.testing,name)
 def assert_array_equal(self,a,b,*args,**kw):
  if not args and not kw and bytes_equal(a,b):return
  return np.testing.assert_array_equal(a,b,*args,**kw)
class NumpyProxy:
 testing=TestingProxy()
 def __getattr__(self,name):return getattr(np,name)
 def array_equal(self,a,b,equal_nan=False):
  if equal_nan and bytes_equal(a,b):return True
  return np.array_equal(a,b,equal_nan=equal_nan)
def install(*modules):
 for m in modules:m.np=NumpyProxy()
