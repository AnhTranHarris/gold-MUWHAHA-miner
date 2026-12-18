import os,sys,pathlib,numpy as np
D=pathlib.Path.cwd()/'work'
sys.path[:0]=[str(D/'runtime/triple_ledger_cumulative'),str(D/'hold_wu01')]
from hold_port import A,S,cache_hft,geometry
q=np.memmap(D/'runtime/tl_range05_scratch/raw/month08.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:30000]
mod=dict(np.load(A.D/'model_8.npz'));pm=dict(np.load(A.D/'persist_model_8.npz'));pre=A.prefix(q)
tc=mod['teacher']; F=D/'lifecycle_population/native_shared_compute/connected_reference/m08_30000_menus'
def diff(x,y):
 return (int(np.count_nonzero(x!=y)),float(np.max(np.abs(x-y),initial=0)))
for p in sorted(F.glob('*.npz')):
 with np.load(p) as z:
  f,s=z['fills'],z['side'];q0=q[:int(z['received_cutoff'])+1]
  x=A.P.H.extract(q0,f,s,False);i=x['i'];j=f[i]+x['o'];xx=x['x'];age=q0['t'][j]-q0['t'][f[i]];mark=np.rint(xx[:,0]*100).astype('i4');bucket=np.where(age<4000,age//250,16+(age-4000)//500);keep=np.r_[True,i[1:]!=i[:-1]]
  keep[1:]|=bucket[1:]!=bucket[:-1]
  for a in [0,100,200,300,500]:keep[1:]|=(mark[1:]>=a)&(mark[:-1]<a)
  rows=np.flatnonzero(keep&(age<26250)&(mark>=49));ii=i[rows];jj=j[rows];xx=xx[rows];sd=s[ii];age=age[rows]
  zz=dict(x=xx,age=age.astype('i4'),gr=2*sd+(xx[:,0]>0),geo7=geometry(q0,pre,f[ii],sd,jj))
  print(p.name,'rows',len(rows),'groups',np.bincount(zz['gr'],minlength=4),flush=True)
  for g in range(4):
   u=zz['gr']==g
   if not u.any():continue
   X=A.basis(zz,True)[u];W=tc[g]
   H=X@W
   def calc(A,B,n):
    return np.concatenate([A[k:k+n]@B for k in range(0,len(A),n)])
   print('teacher group',g,'shape',X.shape,W.shape,[(b,diff(H,calc(X,W,b))) for b in [1,2,3,4,8,16,31,64,128]],flush=True)
   X=A.design(zz,tc,2)[u];W=mod['2_co'][g].reshape(X.shape[1],-1)
   H=X@W
   print('co',g,X.shape,W.shape,[(b,diff(H,calc(X,W,b))) for b in [1,2,3,4,8,16,31,64,128]],flush=True)
   W=mod['2_ref'][g]
   H=X@W
   print('ref',g,X.shape,W.shape,[(b,diff(H,calc(X,W,b))) for b in [1,2,3,4,8,16,31,64,128]],flush=True)
