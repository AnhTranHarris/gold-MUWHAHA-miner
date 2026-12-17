"""Original V21 empirical distribution and renewal models; inference only, no training."""
from pathlib import Path
import numpy as np,pandas as pd,joblib
from v9_source import load
ROOT=Path(__file__).resolve().parent;SRC=ROOT/'original_v21';WIDTH=593;POLICIES=38;TARGETS=60
BUY=np.r_[0:102,102+np.array([i for i in range(64) if i%4!=0])];SELL=np.r_[0:102,102+np.array([i for i in range(64) if i%4!=1])];DUR=np.arange(60);JOINT=np.arange(166)
MAIN=['parent','R131','R137_duration','R140_joint','R138_139_forest','R141_cooperative','R138_buy','R139_sell','R141_agree','R141_unrestricted','R141_full_compete']
RENEW=['parent','R143_short','R144_long','R145_paired','R145_unrestricted','R145_full_compete','R146_wait','R146_forced_wait']
class OriginalV21:
 def __init__(self):
  self.r=load(SRC/'research.py',{'payload','forest_pred','mix_pred','side_score','xget'});self.rr=load(SRC/'renewal_research.py',{'scores','learn'},{'N':972});self.correct=load(ROOT/'original_v20'/'research.py',{'correct'})['correct'];self.bank={};self.tab={};self.gm={};self.c={};self.rc={};self.wait={}
  for m in range(1,10):
   if m>=2:
    self.bank[m]=joblib.load(SRC/f'model{m}.joblib')
    for model,tables in self.bank[m][2:]:model.n_jobs=1
    with np.load(SRC/f'renewal_table{m}.npz') as z:self.tab[m]=z['table']
   else:self.tab[m]=np.zeros((2,972,14),'f4')
   with np.load(SRC/f'renewal_pred{m}.npz') as z:self.gm[m]=z['gate_models']
   assert self.tab[m].shape==(2,972,14) and self.gm[m].shape==(2,2,972,2)
   c=pd.read_csv(SRC/f'calibration_{m}.csv');rc=pd.read_csv(SRC/f'renewal_calibration_{m}.csv')
   for mode in (0,1):self.c[m,mode]=c[c.schedule==mode].set_index('model')[['buy','sell']];self.rc[m,mode]=rc[rc.schedule==mode].set_index('model')[['buy','sell']]
 def distribution(self,m,a):
  pred=np.full((len(a),4,32),np.nan,'f4');sc=np.zeros((len(a),4,2),'f4')
  if m>=2:
   b=self.bank[m];pred[:,0]=self.r['mix_pred'](a[:,DUR],b[0]);pred[:,1]=self.r['mix_pred'](a[:,JOINT],b[1]);pred[:,2]=self.r['forest_pred'](a[:,BUY],b[2]);pred[:,3]=self.r['forest_pred'](a[:,SELL],b[3]);ss=self.r['side_score'];sc[:,0]=np.column_stack([ss(pred[:,0],s) for s in (0,1)]);sc[:,1]=np.column_stack([ss(pred[:,1],s) for s in (0,1)]);sc[:,2]=np.column_stack([ss(pred[:,2],0),ss(pred[:,3],1)]);sc[:,3]=.5*sc[:,1]+.5*sc[:,2]
  return pred,sc
 def stage(self,m,origin,k,state,eligible,pop,p,r131,du,reg,morph):
  tab=self.tab[m];dist=np.stack([tab[0,state],tab[1,state],tab.mean(0)[state]]);a=self.rr['scores'](dist);gates=np.full(2,np.nan,'f4');o=np.full(38,-1,'i4');pr=np.ones(38,'f4');basis=np.full(166,np.nan,'f4');pred=np.full((4,32),np.nan,'f4');sc=np.full((4,2),np.nan,'f4')
  if k==0:
   basis=self.r['xget']((du[None,:],reg[None,:],morph[None,:]),slice(None))[0];pred,sc=self.distribution(m,basis[None,:]);pred=pred[0];sc=sc[0];self.wait[origin]=[False,False]
  for mode in (0,1):
   z=o[19*mode:19*(mode+1)];pa=int(p[mode]);c=self.c[m,mode];rc=self.rc[m,mode];gates[mode]=self.gm[m][mode,max(pa,0),state,0]+.25*self.gm[m][mode,max(pa,0),state,1] if k==0 and pa>=0 else np.nan
   def corr(score,th):return int(self.correct(np.array([pa],'i1'),score[None,:],th)[0])
   if k==0:
    z[0]=pa;z[1]=r131[mode];z[11]=pa
    if pa>=0:
     for j,name in enumerate(MAIN[2:6]):z[2+j]=corr(sc[j],c.loc[name].to_numpy())
     z[6]=0 if pa==1 and z[4]==0 else pa;z[7]=1 if pa==0 and z[4]==1 else pa;z[8]=z[4] if z[3]==z[4] and z[4]!=pa else pa;z[9]=int(sc[3].argmax()) if m>=2 else pa
     for j,name in enumerate(RENEW[1:4]):z[12+j]=corr(a[j],rc.loc[name].to_numpy())
     z[15]=int(a[2].argmax()) if m>=2 else pa
     self.wait[origin][mode]=gates[mode]>rc.loc['R146_wait','buy'];z[17]=-1 if self.wait[origin][mode] else pa;z[18]=-1 if m>=2 else pa
    z[10]=pa if pa>=0 else int(sc[3].argmax()) if eligible and sc[3].max()>c.loc['R141_full_compete','buy'] else -1
    z[16]=pa if pa>=0 else int(a[2].argmax()) if eligible and a[2].max()>rc.loc['R145_full_compete','buy'] else -1
   elif pa>=0:
    if self.wait[origin][mode]:z[17]=int(a[2].argmax())
    if m>=2:z[18]=int(a[2].argmax())
  if k==1 or not (p>=0).any():self.wait.pop(origin,None)
  x=np.r_[du,reg,morph,basis,pred.ravel(),sc.ravel(),dist.ravel(),a.ravel(),state,gates].astype('f8');assert len(x)==WIDTH,(len(x),WIDTH);return x,o,pr
