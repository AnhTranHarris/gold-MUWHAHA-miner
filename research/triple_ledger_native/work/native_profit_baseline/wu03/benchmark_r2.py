from pathlib import Path
import ctypes as C,time,json,numpy as np
from r2_accel import Scanner,P,I
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative'
orig=C.CDLL(str(W/'scan_r2_received.so')).aovl_r2_feature
orig.argtypes=[P,I,P];orig.restype=I
Q=np.dtype([('t','i8'),('b','i4'),('a','i4')]);res=[]
for m in (1,2,9):
 q=np.memmap(W.parent/'tl_range05_scratch/raw'/f'month{m:02}.bin',Q,'r');n=500000
 ends=np.r_[1,2,3,4,31,32,33,64,65,np.linspace(100, n,160,dtype='i8')]
 # engineering-only full prefix queries; all upstream quotes processed, no model fits.
 ref=np.empty((len(ends),228),'f4');got=np.empty_like(ref);t=time.perf_counter()
 for i,k in enumerate(ends):assert orig(q.ctypes.data,int(k),ref[i].ctypes.data)==1
 a=time.perf_counter()-t;s=Scanner(orig);t=time.perf_counter()
 for i,k in enumerate(ends):assert s(q.ctypes.data,int(k),got[i].ctypes.data)==1
 b=time.perf_counter()-t;np.testing.assert_array_equal(ref,got,err_msg=f'month {m}')
 res.append(dict(month=m,quotes=n,callbacks=len(ends),features=len(ends)*228,original_s=a,stream_s=b,speedup=a/b,fallback=s.fallback));print(res[-1],flush=True)
(D/'r2_benchmark.json').write_text(json.dumps(res,indent=2)+'\n')
