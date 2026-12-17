import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd,numba as nb,json
from grade_base import emit
@nb.njit
def matching(a,b):
 out=np.empty(min(len(a),len(b)),np.int64);i=j=n=0
 while i<len(a) and j<len(b):
  if a[i]<b[j]-1000:i+=1
  elif a[i]>b[j]+1000:j+=1
  else:out[n]=j;n+=1;i+=1;j+=1
 return out[:n]
phases=[(0,5000),(5000,10000),(10000,20000),(20000,30000),(30000,45000),(45000,60000)];tar=np.loadtxt('target_05.txt',dtype='i8');rows=[]
for base,names,sel in [('gridscore',['prior','neutral','fibonacci','uniform'],'grid_selected.json'),('kscore',['event_kernel','kernel_only'],'kernel_selected.json'),('gscore',['additive','graph'],'graph_selected.json')]:
 a=np.memmap(base+'05.bin',dtype=np.dtype([('decision','<i8'),('t','<i8'),('p','<f4',(2*len(names),))]),mode='r');t=a['t'].copy()
 for s in json.load(open(sel)):
  n=s['name'];k=names.index(n);p=np.ascontiguousarray(a['p'][:,k*2:k*2+2]);ix=emit(t,p,s['hi'],s['lo'],s['mode']);tt=t[ix];d=p[ix,0]>=p[ix,1];m=np.zeros(len(tar),bool)
  for side,b in [(1,d),(-1,~d)]:
   jj=np.where(tar[:,4]==side)[0];mi=matching(tt[b],tar[jj,2]);m[jj[mi]]=True
  for lo,hi in phases:
   z=tar[:,2]%60000;co=(z>=lo)&(z<hi);pp=tt%60000;rows.append(dict(model=n,phase=f'{lo//1000}-{hi//1000}',ledger=int(co.sum()),proposals=int(((pp>=lo)&(pp<hi)).sum()),joint=int((co&m).sum())))
  assert m.sum()==s['joint'],(n,m.sum(),s['joint'])
pd.DataFrame(rows).to_csv('may_phase.csv',index=False);print(pd.DataFrame(rows).pivot(index='phase',columns='model',values='joint').to_string())
