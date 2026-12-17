import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='2'
from pathlib import Path
import hashlib,json,ctypes as C,sys
import numpy as np
from bridge import Q,labels,context,T,LV
D=Path(__file__).resolve().parent;W=D.parent
LIB=C.CDLL(str(D/'temporal.so'))
LIB.geometry.argtypes=[C.c_void_p,C.c_int64,C.c_void_p,C.c_int64,C.c_void_p]
LIB.temporal.argtypes=[C.c_void_p,C.c_int64,C.c_void_p,C.c_int64,C.c_void_p,C.c_void_p,C.c_void_p]
H=np.array([15,20,25,30]);G=72
def tape(m):
 p=(W/'raw_wu04/month04.bin') if m==4 else W/'runtime/tl_range05_scratch/raw'/f'month{m:02}.bin'
 want='5953be9df2f25b7f529f79ddc6599008be8e6125387b5e108df3fef8bc0f0b92' if m==5 else '40e20e6e4b16f69ae897c33c428aa085a8a925ae86d16fd675623fbbd2228bdd' if m==6 else json.load(open(W/'c53'/f'extract{m:02}.json'))['tape_sha']
 assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==want
 return np.memmap(p,Q,'r')
def geom(q,d):
 d=np.ascontiguousarray(d,'i8');x=np.empty((len(d),G),'f4')
 assert LIB.geometry(q.ctypes.data,len(q),d.ctypes.data,len(d),x.ctypes.data)==0
 return x
def temporal(q,f):
 f=np.ascontiguousarray(f,'i8')
 y=np.zeros((len(f),2,3,4,4),'i4');cash=np.zeros((len(f),2,4,2),'i4');v=np.zeros(len(f),'u1')
 assert LIB.temporal(q.ctypes.data,len(q),f.ctypes.data,len(f),y.ctypes.data,cash.ctypes.data,v.ctypes.data)==0
 return y,cash,v.astype(bool)
def groups(c,clock):
 return np.digitize(c[:,2],[8,16,32,64])*9+np.digitize(c[:,3]/c[:,2],[-.08,.08])*3+(clock//3600000%24)//8
def check(q,f,y,cash):
 count=0
 for i in range(0,len(f),max(1,len(f)//250)):
  j=f[i];end=np.searchsorted(q['t'],q['t'][j]+30000,'right');a=q[j+2:end];t=a['t']-q['t'][j];u=q['t'][j+3:end+1]-q['t'][j]
  p=np.stack([a['b'].astype('i8')-q['a'][j]-2,q['b'][j]-a['a'].astype('i8')-2])
  for h,Hs in enumerate(H*1000):
   zone=(np.minimum(Hs,u)>=np.maximum(15000,t))&~((np.minimum(Hs,u)==np.maximum(15000,t))&(t<15000)&(u<=15000))
   elig=t<=Hs;zone&=elig
   for s in range(2):
    assert cash[i,s,h,0]==p[s,zone].max() and cash[i,s,h,1]==p[s,elig][-1]
    for l,L in enumerate(LV):
     neg=elig&(p[s]<=-L);pos=zone&(p[s]>=L);rec=pos&np.maximum.accumulate(neg)
     cls=(3 if rec.any() else 4 if pos.any() else 1) if neg.any() else (2 if pos.any() else 0)
     expect=[cls,t[neg][0] if neg.any() else -1,max(t[rec][0],15000) if rec.any() else -1,np.maximum(0,np.minimum(Hs,u[neg])-t[neg]).sum()]
     np.testing.assert_array_equal(y[i,s,l,h],expect);count+=4
 return count
def extract(m):
 q=tape(m);f=np.unique(np.load(W/'c53'/f'labels{m:02}.npz')['f']).astype('i8')
 st,pk,tr,flag,valid,ready=labels(q,f)
 f=f[valid];st=st[valid];pk=pk[valid];flag=flag[valid];d=f-1
 y,cash,okay=temporal(q,f);assert okay.all()
 np.testing.assert_array_equal(cash[:,:,-1,0],pk)
 np.testing.assert_array_equal(cash[:,:,:,1],st[:,:,np.searchsorted(T,H)])
 a=y[:,:,:,-1,0];recovered=a==3;target=(a>=2);destroy=(a==1)|(a==4)
 assert np.array_equal(recovered,(flag&4)>0) and np.array_equal(target,(flag&2)>0) and np.array_equal(destroy,((flag&1)>0)&((flag&4)==0))
 checks=check(q,f,y,cash)
 c=context(q,d);x=geom(q,d);clock=q['t'][d]
 z=dict(fill=f,clock=clock,context=c,geometry=x,group=groups(c,clock),stage=st,teacher=y,cash=cash)
 tmp=D/f'temporal_m{m:02}.tmp.npz';np.savez_compressed(tmp,**z);tmp.replace(D/f'temporal_m{m:02}.npz')
 counts=np.stack([(y[:,:,:,h,0]==j).sum(0) for h in range(4) for j in range(5)]).reshape(4,5,2,3)
 r=dict(month=m,quotes=len(q),valid=len(f),independent_checks=checks,classes=counts.tolist());(D/f'temporal_m{m:02}.json').write_text(json.dumps(r,indent=2));print(m,len(q),len(f),checks,flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[1:]):extract(m)
