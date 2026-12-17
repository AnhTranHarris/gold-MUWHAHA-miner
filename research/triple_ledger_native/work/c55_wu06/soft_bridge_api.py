from bridge import *
LIBS=C.CDLL(str(Path(__file__).resolve().parent/'soft_bridge.so')).soft_bridge
LIBS.argtypes=[C.c_int,C.c_int]+[C.c_void_p]*4+[C.c_double,C.c_double,C.c_int,C.c_void_p,C.c_void_p]
LIBS.restype=C.c_int
def soft(start,K,target,anchors=(5,15,20,25,30),strength=8.,tol=2e-6,max_iter=240):
 a,k,t=[np.ascontiguousarray(x,'f8') for x in (start,K,target)];act=np.ascontiguousarray(np.isin(T,anchors),'i4')
 P=np.empty_like(k);stats=np.empty(3)
 status=LIBS(N,S,a.ctypes.data,k.ctypes.data,t.ctypes.data,act.ctypes.data,strength,tol,max_iter,P.ctypes.data,stats.ctypes.data)
 if status:raise FloatingPointError(status)
 return P,float(stats[0]),int(stats[1]),float(stats[2])
if __name__=='__main__':
 z=np.load(Path(__file__).parent/'temporal_m01.npz');errs=[];import time
 for i in range(12):
  for s in (0,1):
   ix=np.arange(i*50,i*50+50)
   a,k=kernel(z['context'][ix[0]],s,True);t=marginals(z['stage'][ix,s],np.ones(len(ix)),marginal_reference(a,k),32)
   a1=solve_soft_ipfp(a,k,t,anchors=(5,15,20,25,30));a2=soft(a,k,t);np.testing.assert_allclose(a1[0],a2[0],rtol=1e-9,atol=1e-11);assert a1[2]==a2[2];errs.append(float(np.max(abs(a1[0]-a2[0]))))
 print('C++ parity',len(errs),max(errs))
