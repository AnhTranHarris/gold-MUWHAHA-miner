import ctypes as C, numpy as np, pathlib, time, json
W=pathlib.Path('work/lifecycle_population/warm_lifecycle').resolve()
base=W/'wu39_forecast45k'
q=np.fromfile('recovery/wu31_received_m4.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')])
f=np.load(base/'native_outputs.npz')['fills']
r=np.unique(np.fromfile(base/'h06_journals/4d.bin','i4').reshape(-1,10)[:,:3],axis=0)
keys=sorted((int(j),int(f[i//2]),int(s)) for i,s,j in r)
P=C.c_void_p; I=C.c_int
def run(path,name,expected=None):
 lib=C.CDLL(str(path));lib.make.argtypes=[P,I];lib.make.restype=P;lib.destroy.argtypes=[P]
 fn=getattr(lib,name);fn.argtypes=[P,I,C.c_int8,I,P,P,P];fn.restype=I
 h=lib.make(q.ctypes.data,len(q)); assert h
 x=np.empty((64,40),'f4');o=np.empty(64,'i4');g=np.empty(64,'i1');out=[];ns=0;rows=0
 try:
  for j,fill,s in keys:
   x.fill(0);o.fill(-1);g.fill(-1);start=time.perf_counter_ns();ok=fn(h,fill,s,j,x.ctypes.data,o.ctypes.data,g.ctypes.data);ns+=time.perf_counter_ns()-start
   assert ok,(j,fill,s)
   k=np.flatnonzero(o==j-fill)
   assert len(k)==1,(j,fill,s,k)
   v=(o.tobytes(),g.tobytes(),x[k[0]].tobytes())
   if expected is not None:assert expected[len(out)]==v,(j,fill,s)
   out.append(v);rows+=sum(o>=0)
 finally:lib.destroy(h)
 return out,ns/1e9,int(rows)
a,t,n=run(W/'hazard_grid_state.so','observed_grid')
b,u,m=run(W/'_forced_grid.so','wu40_grid_current',a)
print(json.dumps({'events':len(keys),'coordinates_exact':len(keys)*40,'natural_and_forced_slots_exact':True,'original_rows_calculated':n,'forced_rows_calculated':len(keys),'original_kernel_s':t,'forced_kernel_s':u,'kernel_speedup':t/u}))
