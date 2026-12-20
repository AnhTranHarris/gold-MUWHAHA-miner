from pathlib import Path
import ctypes as C,numpy as np,os
R=Path(os.environ['TL_INHERITED_RUNTIME']);q=np.memmap(R.parent/'tl_range05_scratch/raw/month09.bin',dtype=[('t','i8'),('b','i4'),('a','i4')],mode='r',offset=5015135*16,shape=(30000,))
total=0
for name,fn,width in [('v6_geometry','aovl6_geometry_received',180),('v7_geometry','aovl7_geometry_received',192),('v8_scan','aovl8_event_received',72),('v9_scan','aovl9_event_received',192),('v10_scan','aovl10_event_received',94),('v11_scan','aovl11_event_received',370)]:
 a=C.CDLL(str(R/(name+'.so')));b=C.CDLL(str(R/(name+'_view.so')));f=getattr(a,fn);g=getattr(b,fn)
 # Allocate extra space for native coordinate layout (width verified below).
 for h in (f,g):h.argtypes=[C.c_void_p,C.c_int,C.c_void_p];h.restype=C.c_int
 for n in sorted(set([1,2,30000]+list(range(100,30000,317)))):
  for d in (n,max(1,n-1)):
   x=np.zeros(1024,'f4');y=x.copy();assert f(q.ctypes.data,d,x.ctypes.data) and g(q.ctypes.data,d,y.ctypes.data),(name,d)
   np.testing.assert_array_equal(x,y,err_msg=f'{name} {d}');total+=width
 print(name,'matched')
print('compared fields (nominal)',total)
