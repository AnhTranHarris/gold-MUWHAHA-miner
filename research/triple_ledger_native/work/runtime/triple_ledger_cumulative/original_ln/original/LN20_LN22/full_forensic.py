import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd,numba as nb,json,pathlib,sys
from grade_base import emit
P=pathlib.Path(__file__).parent
@nb.njit
def pairs(tt,tar):
 i=j=0;matched=np.zeros(len(tar),np.bool_);pm=np.zeros(len(tt),np.bool_)
 while i<len(tt) and j<len(tar):
  if tt[i]<tar[j]-1000:i+=1
  elif tt[i]>tar[j]+1000:j+=1
  else:matched[j]=True;pm[i]=True;i+=1;j+=1
 return matched,pm
@nb.njit
def window(t,p,target):
 l=r=0;res=np.zeros((len(target),3),np.float32)
 for i in range(len(target)):
  tt=target[i,2];d=0 if target[i,4]>0 else 1
  while l<len(t) and t[l]<tt-1000:l+=1
  r=max(l,r)
  while r<len(t) and t[r]<=tt+1000:r+=1
  if r>l:
   res[i,0]=r-l
   for j in range(l,r):res[i,1]=max(res[i,1],p[j,d]);res[i,2]=max(res[i,2],p[j,1-d])
 return res
rows=[];phases=[]
for f,sel,names in [('aux_score05.bin','aux_selected.json',['control_aux','frozen_aux','joint_aux']),('score05.bin','selected.json',['control_aux','micro_control','micro_supervised'])]+([('innov_score05.bin','innov_selected.json',['micro_supervised','forecast_control','innovation'])] if (P/'innov_selected.json').exists() else []):
 a=np.memmap(P/f,np.dtype([('decision','<i8'),('t','<i8'),('p','<f4',(6,))]),mode='r');t=a['t'].copy();tar=np.loadtxt(P/'target_05.txt',dtype='i8');ts=tar[:,2];positive=tar[:,4]>0
 for s in json.loads((P/sel).read_text()):
  n=s['name'];i=names.index(n);p=np.ascontiguousarray(a['p'][:,2*i:2*i+2]);ix=emit(t,p,s['hi'],s['lo'],s['mode']);tt=t[ix];side=p[ix,0]>=p[ix,1];m=np.zeros(len(ts),bool);pm=np.zeros(len(tt),bool)
  for d in (False,True):m[positive==d],pm[side==d]=pairs(tt[side==d],ts[positive==d]);
  w=window(t,p,tar);miss=~m;no=w[:,0]==0;none=(w[:,1]<s['hi'])&(w[:,2]<s['hi'])&~no;opp=(w[:,1]<s['hi'])&(w[:,2]>=s['hi']);same=w[:,1]>=s['hi'];assert int((no|none|opp|same).sum())==len(tar)
  idx=np.searchsorted(ts,tt);left=np.maximum(0,idx-1);right=np.minimum(len(ts)-1,idx);nearest=np.minimum(abs(ts[left]-tt),abs(ts[right]-tt));rows.append(dict(experiment=f,name=n,ledger=len(tar),proposals=len(tt),joint=int(m.sum()),missed=int(miss.sum()),no_candidate=int((miss&no).sum()),neither_score_qualified=int((miss&none).sum()),opposite_only_qualified=int((miss&opp).sum()),same_score_qualified_unmatched=int((miss&same).sum()),unmatched_no_near_ledger=int((~pm&(nearest>1000)).sum()),unmatched_near_ledger=int((~pm&(nearest<=1000)).sum())))
  phase=(ts//1000)%60;pp=(tt//1000)%60
  for lo,hi in [(0,5),(5,10),(10,20),(20,30),(30,45),(45,60)]:k=(phase>=lo)&(phase<hi);kp=(pp>=lo)&(pp<hi);phases.append(dict(experiment=f,name=n,phase=f'{lo}-{hi}',ledger=int(k.sum()),proposals=int(kp.sum()),joint=int((m&k).sum())))
pd.DataFrame(rows).to_csv(P/'full_forensic.csv',index=False);pd.DataFrame(phases).to_csv(P/'full_phase.csv',index=False);print(pd.DataFrame(rows).to_string(index=False))
