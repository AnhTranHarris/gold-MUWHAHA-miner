"""Original V20 frozen source inference and received-stage serial WAIT, with no fitting."""
import numpy as np,pandas as pd
from pathlib import Path
from v9_source import load
ROOT=Path(__file__).resolve().parent;SRC=ROOT/'original_v20'
WIDTH=696;POLICIES=40;TARGETS=17
COLS=[np.arange(36),np.arange(36,72),np.arange(156)];PCOLS=[np.arange(72),np.arange(72,188),np.arange(188)]
MAIN=['parent','R129_hazard','R130_liquidity','R131_joint','R131_unrestricted','R132_delay1_same','R132_delay1_direction','R132_delay2_same','R132_delay2_direction','R132_serial_wait','R134_quality','R134_volume']
PASS=['parent','R133_passage','R133_indicator','R133_cooperative','R133_unrestricted','R135_direct','R136_union','R136_agreement']
class OriginalV20:
 def __init__(self):
  self.r=load(SRC/'research.py',{'basis','pred','targets','correction','correct','raw'});self.h={};self.g={};self.ph={};self.c={};self.pc={};self.wait={}
  def loadmodels(file):
   with np.load(file) as z:return {k[:-2]:tuple(z[f'{k[:-2]}_{i}'] for i in range(5)) for k in z.files if k.endswith('_0')}
  for m in range(1,10):
   if m>=2:self.h[m]=loadmodels(SRC/f'heads{m}.npz');self.ph[m]=loadmodels(SRC/f'pass_heads{m}.npz')
   if m>=3:self.g[m]=loadmodels(SRC/f'gates{m}.npz')
   c=pd.read_csv(SRC/f'calibration_{m}.csv');pc=pd.read_csv(SRC/f'pass_calibration_{m}.csv')
   for mode in (0,1):self.c[m,mode]=c[c.schedule==mode].set_index('model')[['buy','sell']];self.pc[m,mode]=pc[pc.schedule==mode].set_index('model')[['buy','sell']]
 def main(self,m,k,raw):
  head=np.full((3,2,5),np.nan,'f4');score=np.zeros((3,2),'f4');full=np.zeros(2,'f4')
  if m>=2:
   for c,cols in enumerate(COLS):
    for s in (0,1):
     g=self.r['pred'](raw[None,cols],self.h[m][f'{k}_{c}_{s}'])[0];head[c,s]=g;score[c,s]=g[0]+.15*g[1]+.25*g[2]+.2*g[4]
     if c==2:full[s]=g[1]+3*g[0]
  return head,score,full
 def passage(self,m,raw,active):
  head=np.full((3,2,5),np.nan,'f4');scores=np.full((3,2),np.nan,'f4');direct=np.full((2,2,2),np.nan,'f4');ds=np.full((2,2),np.nan,'f4')
  if not active:return head,scores,direct,ds
  scores.fill(0);ds.fill(0)
  if m>=2:
   for c,cols in enumerate(PCOLS):
    for s in (0,1):
     g=self.r['pred'](raw[None,cols],self.ph[m][f'score_{c}_{s}'])[0];head[c,s]=g;scores[c,s]=g[0]+.15*g[1]+.25*g[2]+.2*g[4]
   for mode in (0,1):
    for s in (0,1):
     g=self.r['pred'](raw[None,:],self.ph[m][f'direct_{mode}_{s}'])[0];direct[mode,s]=g;ds[mode,s]=g[0]+.3*g[1]
  return head,scores,direct,ds
 def stage(self,m,origin,d,k,dt,decision,t,pop,eligible,p,x,reg,px):
  if k==0:self.wait[origin]=np.zeros(2,'i4')
  state=self.wait[origin];raw=np.r_[x,reg].astype('f4');head,sc,full=self.main(m,k,raw);gate=np.full((2,2),np.nan,'f4')
  if k<2:
   for mode in (0,1):
    if (p>=0).any():gate[mode]=self.r['pred'](raw[None,:],self.g[m][f'{mode}_{k}'])[0] if m>=3 else 0
  p_raw=np.r_[px,reg].astype('f4') if k==0 else np.full(188,np.nan,'f4');ph,ps,pd,ds=self.passage(m,p_raw,k==0 and (p>=0).any());o=np.full(40,-1,'i4');pr=np.ones(40,'f4')
  for mode in (0,1):
   z=o[20*mode:20*(mode+1)];pri=pr[20*mode:20*(mode+1)];pri[10:12]=0;pa=int(p[mode]);c=self.c[m,mode];pc=self.pc[m,mode];side=int(sc[2].argmax()) if m>=2 else pa
   correct=lambda s,score,th:int(self.r['correct'](np.array([s],'i1'),score[None,:],th)[0]);th0,th1=c.loc['R132_serial_wait'].to_numpy()
   if k==0:
    z[0]=pa
    for j,name in enumerate(MAIN[1:4]):z[j+1]=correct(pa,sc[j],c.loc[name].to_numpy()) if m>=2 else pa
    z[4]=side if pa>=0 else -1
    if pa>=0 and gate[mode,0]+.25*gate[mode,1]>th0:state[mode]=1
    else:z[9]=pa
    for j,name in enumerate(('R134_quality','R134_volume')):
     pri[10+j]=0
     if pa>=0:z[10+j]=pa;pri[10+j]=1e6
     elif m>=2 and full.max()>c.loc[name,'buy']:z[10+j]=int(full.argmax());pri[10+j]=full.max()
    z[12]=pa
    if pa>=0:
     for j,name in enumerate(PASS[1:4]):z[13+j]=correct(pa,ps[j],pc.loc[name].to_numpy()) if m>=2 else pa
     z[16]=int(ps[2].argmax()) if m>=2 else pa;s=1-pa;z[17]=s if m>=2 and ds[mode,s]>pc.loc['R135_direct'].to_numpy()[s] else pa;flips=int(z[3]!=pa)+int(z[15]!=pa)+int(z[17]!=pa);z[18]=s if flips else pa;z[19]=s if flips>=2 else pa
   else:
    j=5+(k-1)*2;z[j]=pa;z[j+1]=side if pa>=0 else -1
    if k==1 and state[mode]==1:
     if gate[mode,0]+.25*gate[mode,1]>th1 and decision-dt<1000 and d-origin<12:state[mode]=2
     else:z[9]=side;state[mode]=3
    if k==2 and state[mode]==2:z[9]=side;state[mode]=3
  a=np.r_[x,reg,raw,head.ravel(),sc.ravel(),full,gate.ravel(),px,p_raw,ph.ravel(),ps.ravel(),pd.ravel(),ds.ravel(),state].astype('f8');assert len(a)==WIDTH,(len(a),WIDTH)
  if k==2:del self.wait[origin]
  return a,o,pr
