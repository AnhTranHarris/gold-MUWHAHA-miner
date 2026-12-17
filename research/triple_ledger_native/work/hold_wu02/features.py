import numpy as np,ctypes as C
from pathlib import Path
from functools import lru_cache
def native_context(z):
 # Exact all numeric payload coordinates from each native block, with stable compressive
 # pointwise transform; identities only serve recency/chronology, not memorized IDs.
 out=[];names={}
 d=z['meta'][:,1];t=z['meta'][:,2]
 for name,a in z.items():
  if name=='meta':
   hour=t/3600000%24;v=np.column_stack([np.sin(hour*2*np.pi/24),np.cos(hour*2*np.pi/24),a[:,3:]])
  else:
   v=a.astype('f4').copy()
   if name=='r99_pre':v=np.where(a>=0,np.clip(a-t[:,None,None,None],-1e9,1e9),-1).astype('f4')
   for key,ix in [('publication',3),('pair',9),('calibration',8)]:
    if name==key:
     h=a[...,ix];v[...,ix]=np.where(h>=0,d.reshape((-1,)+(1,)*(h.ndim-1))-h,-1)
   v=v.reshape(len(v),-1)
  # Equal block energy, every column included. Preserve source availability mask.
  v=np.arcsinh(v.astype('f4'));v=v.reshape(len(v),-1)
  v/=np.sqrt(v.shape[1])
  names[name]=v.shape[1];out.append(v)
 return np.ascontiguousarray(np.concatenate(out,axis=1),'f4'),names

D=Path(__file__).resolve().parent
lib=C.CDLL(str(D/"causal_shape.so"));lib.shape.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_void_p];lib.shape.restype=None
def shape(q,fsj):
 a=np.ascontiguousarray(fsj,"i4");o=np.empty((len(a),20),"f4");lib.shape(q.ctypes.data,len(q),a.ctypes.data,len(a),o.ctypes.data);return o
def projection(z):
 # Every original numeric block enters a deterministic signed projection and
 # its energy summary. This is a new additive specialist, not a replacement for
 # the original full callback or its exact-context inference.
 f,b=native_context(z);out=[];i=0
 for k,(name,n) in enumerate(b.items()):
  x=f[:,i:i+n];i+=n;rng=np.random.default_rng(550201+k)
  w=rng.choice(np.array([-1,1],'f4'),size=(n,8))/np.sqrt(8)
  out.append(np.column_stack([x@w,np.linalg.norm(x,axis=1),np.mean(x,axis=1)*np.sqrt(n)]))
 assert i==f.shape[1] and len(b)==17
 return np.ascontiguousarray(np.concatenate(out,axis=1),'f4')
def prep_side(x,s):return np.column_stack([x,np.asarray(s,'f4'),1-2*np.asarray(s,'f4')]).astype('f4')
def action_features(fam,a):
 if fam==7:
  t=[0,100,200,300,500][(a-1)//14] if a else 0;h=[250,500,1000,2000,5000,10000,30000][(a-1)%7] if a else 26500
  return [float(a)/70,t/100,h/1000,float(((a-1)//7)%2) if a else 0,0]
 t=[0,0,0,0,0,300,300,500,500,700,700,1000,1000][a];h=[500,2000,5000,10000][a-1] if 1<=a<=4 else (26500 if a>=5 else 0)
 return [a/12,t/100,h/1000,float(a>=5 and (a-5)%2!=0),1]
