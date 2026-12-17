from pathlib import Path
import ctypes as C, numpy as np, os
D=Path(__file__).resolve().parent
P=C.c_void_p;I=C.c_int
lib=C.CDLL(str(D/'history.so'));lib.history_create.restype=P
lib.history_free.argtypes=[P];lib.history_free.restype=None
lib.history_next.argtypes=[P,P,I,P,P];lib.history_next.restype=I
class Rolling:
 def __init__(self,original):
  self.original=original;self.h=lib.history_create();self.first=None;self.calls=0;self.parity=0;self.fallback=0
 def __del__(self):
  if self.h:lib.history_free(self.h)
 def __call__(self,t,b,a,d,windows):
  # V1 called with strided views of the received structured quote buffer.
  # Only that exact ABI takes the fast path; all other calls original.
  if not (t.dtype==np.int64 and b.dtype==a.dtype==np.int32 and t.strides==b.strides==a.strides==(16,) and b.ctypes.data==t.ctypes.data+8 and a.ctypes.data==t.ctypes.data+12 and len(windows)==12 and d>=0 and windows.dtype==np.int64):
   self.fallback+=1;return self.original(t,b,a,d,windows)
  first=(int(t[0]),int(b[0]),int(a[0]))
  if first!=self.first:
   lib.history_free(self.h);self.h=lib.history_create();self.first=first
  out=np.empty((12,25),'f8')
  r=lib.history_next(self.h,t.ctypes.data,d,windows.ctypes.data,out.ctypes.data)
  if r==-1:
   lib.history_free(self.h);self.h=lib.history_create();self.fallback+=1;return self.original(t,b,a,d,windows)
  if not r:self.fallback+=1;return self.original(t,b,a,d,windows)
  self.calls+=1
  if os.getenv('TL_HISTORY_PARITY')=='1':
   np.testing.assert_array_equal(out,self.original(t,b,a,d,windows));self.parity+=1
  return out
def grade(s,c,ms,es,f,e,z,m):
 b,sl=float(z[0]),float(z[12]);buy=s==0;v=np.isfinite(b) and np.isfinite(sl) and m[1]==1 and e>=0
 best=max(b,sl) if v else np.nan;action=max(0,best) if v else np.nan
 same=(b if buy else sl) if v else np.nan;op=(sl if buy else b) if v else np.nan
 reg=best-same;comp=v and 0<=es-ms<=30000
 er=same-c if comp else np.nan;tr=best-c if comp else np.nan;wr=action-c if comp else np.nan
 exclusive=v and ((b>0 and sl<=0) or (sl>0 and b<=0))
 correct=float((buy and b>0) or (not buy and sl>0)) if exclusive else np.nan
 if comp and er<0:raise ValueError('same side peak below matched exit')
 if comp and not np.isclose(tr,reg+er):raise ValueError('regret identity failed')
 return np.array([best,action,same,op,reg,int(comp),er,tr,wr,correct,m[3]],'f8')
def install(ns):
 v=ns['V1'];roll=Rolling(v.history);v.history=roll
 old=ns['grade_values']
 def g(id,s,c,ms,es,f,e,z,m):
  x=grade(s,c,ms,es,f,e,z,m)
  if os.getenv('TL_HISTORY_PARITY')=='1':np.testing.assert_array_equal(x,old(id,s,c,ms,es,f,e,z,m))
  return x
 ns['grade_values']=g
 return roll
