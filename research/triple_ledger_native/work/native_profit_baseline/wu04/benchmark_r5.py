from pathlib import Path
import ctypes as C,sys,time,json,numpy as np
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(W),str(D.parent/'wu03')]
from r2_accel import Scanner,P,I
from r34_source import original_functions
from r5_basis import basis_vector
from r5_source import DT
orig=original_functions(W/'original_v3/formula.py',{'basis'})['basis']
r2=C.CDLL(str(W/'scan_r2_received.so')).aovl_r2_feature;r2.argtypes=[P,I,P];r2.restype=I
Q=np.dtype([('t','i8'),('b','i4'),('a','i4')])
out=[]
for m in range(1,10):
 q=np.memmap(W.parent/'tl_range05_scratch/raw'/f'month{m:02}.bin',Q,'r');s=Scanner(r2)
 ends=np.r_[1,2,3,33,65,np.linspace(100,500000,75,dtype='i8')]
 a=np.empty(len(ends),DT);f=np.empty(228,'f4')
 for j,n in enumerate(ends):assert s(q.ctypes.data,int(n),f.ctypes.data)==1;a[j]['x']=f;a[j]['f']=n
 tests=[(a[j:j+1],q[:n],side,ext) for j,n in enumerate(ends) for side in (0,1) for ext in (False,True)]
 basis_vector(*tests[1]) # compile outside timings
 t=time.perf_counter();ref=[orig(*args) for args in tests];t0=time.perf_counter()-t
 t=time.perf_counter();got=[basis_vector(*args) for args in tests];t1=time.perf_counter()-t
 for j,(v,w) in enumerate(zip(ref,got)):
  np.testing.assert_array_equal(v[0],w[0],err_msg=f'month={m} f={tests[j][0]["f"]} side={tests[j][2]} ext={tests[j][3]}');assert v[1]==w[1]
 r=dict(month=m,consecutive_quote_prefix=500000,comparisons=len(tests),feature_values=sum(x[0].size for x in ref),original_seconds=t0,vector_seconds=t1,speedup=t0/t1);out.append(r);print(r,flush=True)
(D/'r5_benchmark.json').write_text(json.dumps(out,indent=2)+'\n')
