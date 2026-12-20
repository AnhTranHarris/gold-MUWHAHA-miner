"""Run the existing full source-to-recipient harness, changing only its catalog binary."""
import sys,os,runpy
from pathlib import Path
root=Path(os.environ['TL_INHERITED_RUNTIME'])
graph=Path(__file__).resolve().parent.parent/'native_source_graph'
sys.path.insert(0,str(graph))
sys.path.insert(0,str(graph.parent/'tl_native_source_routes'))
import test_native_forward_entry as live
class CatalogLoader:
    def __getattr__(self,name):return getattr(ctypes,name)
    def CDLL(self,path,*args,**kwargs):
        if Path(path).name=='engine_aovl_triple_native_catalog.so':
            path=str(root/'engine_aovl_shared_source_plane.so')
        return ctypes.CDLL(path,*args,**kwargs)
import ctypes
live.C=CatalogLoader()
# The two source policy families share one native commit/preview runtime.
original=live.callbacks
route_lib=ctypes.CDLL(str(Path(__file__).resolve().parent/'routes.so'))
import numpy as np
I=ctypes.c_int;P=ctypes.c_void_p
route_lib.plane_threshold.argtypes=[I,I,I,P,I]
route_lib.plane_threshold.restype=I
route_lib.plane_route_work.argtypes=[I];route_lib.plane_route_work.restype=ctypes.c_uint64
check=os.environ.get('TL_PLANE_ROUTE_CHECK')=='1'
counts=[0,0]
def install():
 ns=original()
 for z,v in enumerate((10,11)):
  model=ns['v'+str(v)]
  for m in range(1,10):
   for md in (0,1):
    t=np.ascontiguousarray(model.th[md,m],'f8')
    assert route_lib.plane_threshold(v,m,md,t.ctypes.data,len(t)),(v,m,md,len(t))
  ty=ns['V'+str(v)+'POL'];name='v'+str(v)+'_policy';ref=ns[name];fn=ty(('plane'+str(v),route_lib))
  if check:
   def wrap(fn,ref,ty,z,v):
    @ty
    def compare(m,n,r,p,st,out):
     a=np.empty(34 if v==10 else 18,'f8')
     assert ref(m,n,r,p,st,a.ctypes.data)
     assert fn(m,n,r,p,st,out)
     b=np.ctypeslib.as_array((ctypes.c_double*len(a)).from_address(out))
     if not np.array_equal(a,b):raise ValueError((v,m,n,a,b))
     counts[z]+=len(a);return 1
    return compare
   ns[name]=wrap(fn,ref,ty,z,v)
  else:ns[name]=fn
 return ns
live.callbacks=install
runpy.run_path(str(graph/'run_graph.py'),run_name='__main__')

print("Native source route commits/previews", [route_lib.plane_route_work(i) for i in range(4)], "reference policy decisions",counts,flush=True)
