"""Original E07 frozen base/geometry model banks; no fitting."""
import numpy as np, lightgbm as lgb, ctypes as C
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'original_e07/E07'
class Frozen:
 def __init__(self):
  self.models={(m,k,s,h):lgb.Booster(model_file=str(ROOT/f'model_{m:02}_{k}_{s}_{h}.txt')) for m in (3,4) for k in (0,1) for s in (0,1) for h in range(4)}
 def predict(self,m,s,x):
  x=np.ascontiguousarray(x,'f4').reshape(-1,58)
  return np.column_stack([self.models[m,k,s,h].predict(x[:,:34 if k==0 else 58],num_threads=1) for k in (0,1) for h in range(4)]).astype('f4')
 def callback(self):
  typ=C.CFUNCTYPE(C.c_int,C.c_int,C.c_int,C.c_void_p,C.c_void_p)
  @typ
  def f(m,s,x,out):
   try:
    xx=np.ctypeslib.as_array((C.c_float*58).from_address(x));yy=np.ctypeslib.as_array((C.c_float*8).from_address(out));yy[:]=self.predict(m,s,xx)[0];return 1
   except Exception:
    import traceback;traceback.print_exc();return 0
  return f
