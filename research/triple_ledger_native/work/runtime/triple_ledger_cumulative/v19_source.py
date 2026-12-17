"""Source-exact V19 frozen prediction and stage offer contracts. No fit or actual cash updates."""
import json
import numpy as np,pandas as pd
from pathlib import Path
from v9_source import load
ROOT=Path(__file__).resolve().parent;SRC=ROOT/'original_v19'
WIDTH=854;POLICIES=48;TARGETS=5
MAIN=['parent','R121_proxy','R122_innovation','R123_contrastive','R123_dualbook','R121_unrestricted']+[f'R124_delay{k}_{v}' for k in (1,2) for v in ('same','correct','independent')]+['R124_selective1','R124_selective2','R125_quality','R125_volume']
PAIR=['parent','R126_update1','R126_same1','R126_update2','R126_same2','R127_quality','R128_cash','R128_accuracy']
assert len(MAIN)==16 and len(PAIR)==8
class OriginalV19:
 def __init__(self):
  a=np.random.default_rng(190121);self.A=a.normal(0,.13,(78,24)).astype('f4');self.phase=a.uniform(-np.pi,np.pi,24).astype('f4');a=np.random.default_rng(19126);self.AR=a.normal(0,.10,(216,24)).astype('f4');self.PH=a.uniform(-np.pi,np.pi,24).astype('f4')
  self.r=load(SRC/'research.py',{'raw','basis','predict','correct','corr_cal'},dict(A=self.A,phase=self.phase));self.tr=load(SRC/'transition.py',{'bfun','cal_corr'},dict(AR=self.AR,PH=self.PH));self.h={};self.ph={};self.g={};self.cal={};self.pc={};self.delay={};self.origin={}
  for m in range(1,10):
   c=pd.read_csv(SRC/f'calibration_{m}.csv');cc=pd.read_csv(SRC/f'paired_calibration_{m}.csv');
   for mode in (0,1):
    self.cal[m,mode]=c[c.schedule==mode].set_index('model')[['buy','sell']];self.pc[m,mode]=cc[cc.schedule==mode].set_index('model')[['buy','sell']]
   if m>=2:
    for k in range(3):
     with np.load(SRC/f'heads{m}_{k}.npz') as z:
      assert np.array_equal(z['A'],self.A) and np.array_equal(z['phase'],self.phase);self.h[m,k]={n:z[n] for n in z.files}
    for k in (1,2):
     with np.load(SRC/f'paired_heads{m}_{k}.npz') as z:
      assert np.array_equal(z['AR'],self.AR) and np.array_equal(z['PH'],self.PH);self.ph[m,k]={n:z[n] for n in z.files}
   if m>=3:
    for mode in (0,1):
     for k in (1,2):
      for tag,prefix in [('main','wait'),('pair','paired_gate')]:
       with np.load(SRC/f'{prefix}{m}_{mode}_{k}.npz') as z:self.g[m,mode,k,tag]={n:z[n] for n in z.files}
  # Recovered historical state, independently reproduced with frozen source heads.
  # Never infer thresholds from archived actions or use future-month labels.
  self.load_recovered_delay()
 def load_recovered_delay(self):
  p=ROOT/'r124_recovered_calibration.json'
  if not p.is_file():raise FileNotFoundError(f"R124 historical recovery required: {p}")
  r=json.loads(p.read_text())
  if r.get('status')!='PASS_ORIGINAL_ARCHIVED_DECISION_PARITY' or r.get('fit_called') is not False:raise ValueError('Unqualified R124 recovered calibration')
  restored={}
  for month in r['months']:
   m=int(month['month'])
   if month['prior_month']!=m-1 or month['stage_zero_checks']!=8:raise ValueError('R124 prior-month provenance')
   for row in month['delays']:
    key=(m,int(row['mode']),int(row['stage']))
    v=np.array([np.inf if x is None else float(x) for x in row['threshold']],'f8')
    if key in restored or v.shape!=(2,) or np.isnan(v).any() or (v<0).any() or row['archived_decisions']<=0:raise ValueError('R124 recovered threshold invalid')
    restored[key]=v
  if set(restored)!={(m,s,k) for m in range(3,10) for s in (0,1) for k in (1,2)}:raise ValueError('R124 incomplete historical recovery')
  self.delay.update(restored)
 def calibrate_delay(self,m,mode,k,prior_stage,prior_parent,prior_scores):
  # Caller must supply source-authenticated previous-month predictions and strict labels.
  # No fit. This is the original correction threshold routine; never substitute same-stage thresholds.
  assert m>=3 and k in (1,2)
  self.delay[m,mode,k]=np.asarray(self.r['corr_cal'](prior_stage,prior_parent,prior_scores,0),'f8');return self.delay[m,mode,k].copy()
 def geometry(self,m,k,dt,pop,x,x0):
  raw=np.r_[x,np.arange(4)==pop,np.sin(dt/86400000*2*np.pi),np.cos(dt/86400000*2*np.pi)].astype('f4');basis=np.full(122,np.nan,'f4');heads=np.full(24,np.nan,'f4');sc=np.full((6,2),np.nan,'f4');pair=np.full(216,np.nan,'f4');pb=np.full(294,np.nan,'f4');ph=np.full(16,np.nan,'f4');ps=np.full((2,2),np.nan,'f4')
  if m>=2:
   h=self.h[m,k];basis=self.r['basis'](raw[None],h['mu'],h['sd'])[0];hh=[]
   for s in (0,1):
    g=basis@h[f'W{s}'];ac=basis@h[f'Ac{s}'];vi=(basis@h[f'Vi{s}'])[0];co=(basis@h[f'Co{s}'])[0];hh.extend([*g,*ac,vi,co]);sc[:,s]=[g[0]+.12*g[1],.5*g[4]+.3*g[5]+.2*(g[6]+g[7]),.65*g[2]+.25*g[3]+.1*co,.55*g[0]+.20*g[3]+.15*vi+.10*ac[0],g[1]+3*g[0],g[0]]
   heads=np.array(hh,'f4')
   if k:
    pair=np.r_[x0,x,x-x0].astype('f4');h=self.ph[m,k];pb=self.tr['bfun'](pair[None],h['mu'],h['sd'])[0];hh=[]
    for s in (0,1):
     g=pb@h[f'cor{s}'];u=pb@h[f'all{s}'];hh.extend([*g,*u]);ps[:,s]=[g[0]+.18*g[1],u[2]+.12*u[3]]
    ph=np.array(hh,'f4')
  elif k:pair=np.r_[x0,x,x-x0].astype('f4')
  return raw,basis,heads,sc,pair,pb,ph,ps
 def stage(self,m,origin,d,k,dt,decision,t,pop,eligible,p,x):
  if k==0:self.origin[origin]=(x.copy(),np.full((2,2,2,2),np.nan,'f4'))
  x0,gate=self.origin[origin];raw,b,hd,sc,fx,pb,ph,ps=self.geometry(m,k,dt,pop,x,x0)
  if k==0 and m>=3:
   for mode in (0,1):
    if p[mode]<0:continue
    for j in (1,2):
     for it,tag in enumerate(('main','pair')):
      g=self.g[m,mode,j,tag];gate[mode,j-1,it]=self.r['basis'](raw[None],g['mu'],g['sd'])[0]@g['W']
  o=np.full(POLICIES,-1,'i4');pr=np.ones(POLICIES,'f4')
  for mode in (0,1):
   parent=int(p[mode]);z=o[mode*24:(mode+1)*24];pri=pr[mode*24:(mode+1)*24];cal=self.cal[m,mode];pc=self.pc[m,mode];correct=lambda a,score,col,th:int(self.r['correct'](np.array([a],'i1'),score[None],col,th)[0]);side=int(np.argmax(sc[0])) if m>=2 else parent
   if k==0:
    z[0]=parent
    for j in range(4):z[1+j]=correct(parent,sc,j,cal.loc[MAIN[1+j]].to_numpy()) if m>=2 else parent
    z[5]=side if parent>=0 else -1
   for j in (1,2):
    i=6+(j-1)*3
    if m>=3 and (m,mode,j) not in self.delay:z[i+1]=-2
    if k==j and parent>=0:
     z[i]=parent;z[i+2]=side
     if m<3:z[i+1]=parent
     elif (m,mode,j) in self.delay:z[i+1]=correct(parent,sc,0,self.delay[m,mode,j])
    # Main selective wait chooses at origin; delayed direction is computed only at actual later stage.
    wait=bool(parent>=0 and m>=3 and (gate[mode,j-1,0,0]+.25*gate[mode,j-1,0,1])>cal.loc[f'R124_selective{j}','buy'])
    if k==0 and not wait:z[11+j]=parent
    elif k==j and wait:z[11+j]=side
   for j,n in enumerate(('R125_quality','R125_volume')):
    if k==0 and parent>=0:z[14+j]=parent;pri[14+j]=1e6
    elif k<2 and parent<0 and m>=2 and sc[4].max()>cal.loc[n,'buy']:z[14+j]=int(sc[4].argmax());pri[14+j]=sc[4].max()
   if parent<0:continue  # paired pass uses only the parent union, and only the selected side per schedule
   if k==0:z[16]=parent
   if k:
    j=17+(k-1)*2;th=pc.loc[f'R126_update{k}'].to_numpy();s=1-parent;z[j]=s if m>=2 and ps[0,s]>th[s] else parent;z[j+1]=parent
   pg=gate[mode,:,1,0]+.2*gate[mode,:,1,1];choice=1 if pg[0]>=pg[1] else 2
   for j,n in enumerate(('R127_quality','R128_cash','R128_accuracy')):
    wait=m>=3 and np.max(pg)>pc.loc[n,'buy']
    if k==0 and not wait:z[21+j]=parent
    elif k==choice and wait:z[21+j]=int(ps[1].argmax()) if m>=2 else parent
  a=np.r_[x,raw,b,hd,sc.ravel(),fx,pb,ph,ps.ravel(),gate.ravel()].astype('f8');assert len(a)==WIDTH,(len(a),WIDTH)
  if k==2: # stage1 can have same ordinal, and is emitted before stage2
   del self.origin[origin]
  return a,o,pr
