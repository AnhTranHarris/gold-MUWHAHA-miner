from pathlib import Path
import ctypes as C, numpy as np,os
here=Path(__file__).resolve().parent;R=Path(os.environ['TL_INHERITED_RUNTIME'])
q=np.memmap(R.parent/'tl_range05_scratch/raw/month09.bin',dtype=[('t','i8'),('b','i4'),('a','i4')],mode='r',offset=5015135*16,shape=(30000,))
G=C.CDLL(str(here/'geometry.so'));G.rolling_config(0);G.rolling_work.restype=C.c_uint64
libs=[C.CDLL(str(R/f'scan_r{k}_received.so')) for k in (1,2)]
compare=0
for n in sorted(set([2,3,5,30000]+list(range(100,30000,271)))):
 for d in (n,max(2,n-1)):
  for k,w in [(1,128),(2,228)]:
   p=np.empty(w,'f4');a=np.empty_like(p);f=getattr(libs[k-1],f'aovl_r{k}_feature');g=getattr(G,f'rolling_r{k}')
   for fn in (f,g):fn.argtypes=[C.c_void_p,C.c_int,C.c_void_p];fn.restype=C.c_int
   assert f(q.ctypes.data,d,p.ctypes.data) and g(q.ctypes.data,d,a.ctypes.data)
   np.testing.assert_array_equal(p,a,err_msg=f'{k=} {d=}');compare+=w
print('exact_geometry_fields',compare,'work',[G.rolling_work(i) for i in range(5)])
