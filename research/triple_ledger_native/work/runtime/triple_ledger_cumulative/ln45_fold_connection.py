"""LN45 exact original fold data contracts and preserved historical economic forecasts.
No training. Historical tests are reference-only, not independent Triple Ledger OOF.
"""
from pathlib import Path
import json,tempfile,subprocess
import numpy as np,pandas as pd
from collections import Counter
from ln43_44_teacher_connection import W,R,K,DAY,Q
from ln01_r1_connection import original_parameters
P=R/'LN45';PARAM=original_parameters(P/'research.py');FEATURES={'context':np.arange(84),'sequence':np.arange(84,284),'combined':np.arange(284)};CUTS=(2,4,6)
class ArchivedLN45Forecasts:
 def __init__(self):
  z=pd.read_csv(P/'test_scores.csv.gz');cfg=pd.read_csv(P/'selection.csv');self.months={};self.receipt={};assert set(z.month)==set(range(4,10))
  for m in range(4,10):
   a=pd.read_csv(R/'LN41/results'/f'clean_1.0_{m:02}.csv.gz');b=pd.read_csv(R/'LN42/results'/f'early100_{m:02}.csv.gz');union=np.unique(np.r_[a.fill_quote_ordinal,b.fill_quote_ordinal]);ii=2*np.searchsorted(union,a.fill_quote_ordinal)+(a.side.to_numpy()==1);assert len(np.unique(ii))==len(ii);cut=2*((m-4)//2+1);p=z[z.month==m];assert len(p)==4*len(a);rows=[];check=0
   for n in ('context','sequence','combined','regime'):
    g=p[p.policy==n].set_index('index').reindex(ii);assert len(g)==len(a) and np.isfinite(g.score).all() and not g.flip.isna().any();margin=float(cfg[(cfg.fold==cut)&(cfg.model==n)].margin.iloc[0]);assert np.array_equal(g.score.to_numpy()>margin,g.flip.to_numpy());rows.append(g.score.to_numpy());check+=int(g.flip.sum())
   out=dict(month=m,fit_through_month=cut,calibration_month=cut+1,decision_ms=a.decision_time_msc.to_numpy('i8'),fill_ms=a.fill_time_msc.to_numpy('i8'),fill_ordinal=a.fill_quote_ordinal.to_numpy('i8'),side=a.side.to_numpy('i4'),source_index=ii,scores=np.column_stack(rows),source_reference_only=True)
   self.months[m]=out;self.receipt[str(m)]=dict(proposals=len(a),economic_scores=len(p),flips=check,fit_through=cut,cal_month=cut+1)
 def read(self,m,cutoff_ms):
  d=self.months[m];mask=d['decision_ms']<cutoff_ms
  # Quote-time forecasts available after their decision; modeled fill metadata only after observation.
  return dict(decision_ms=d['decision_ms'][mask],scores=d['scores'][mask],side=d['side'][mask],fill_ms=np.where(d['fill_ms'][mask]<cutoff_ms,d['fill_ms'][mask],-1),fit_through_month=d['fit_through_month'],source_reference_only=True)
class LN45FoldReceiver:
 def __init__(self,parent):self.parent=parent;self.q=parent.q;self.d=parent.d;self.lanes=parent.lanes;self.month=parent.front.month
 def connect(self):
  p=self.parent;d=self.d;q=self.q;t=q['t'];k=d['keys'];n=len(k)
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);q.tofile(root/'q');k.tofile(root/'k');subprocess.run([str(W/'ln45_original_sequence'),str(root/'q'),str(root/'k'),str(root/'x')],check=True);x=np.fromfile(root/'x','f4').reshape(-1,264)
  self.x=np.column_stack([x[:,:64],d['a']['entry'],x[:,64:]]);assert self.x.shape==(n,284) and np.isfinite(self.x).all();self.dir3=np.full(n,np.nan);self.delta=np.full(n,np.nan);self.fit_valid=np.zeros(n,bool);self.clock=np.zeros(n,bool)
  lookup={tuple(m['identity']):i for i,m in enumerate(p.front.records)};assert len(lookup)==n
  for i,(m,f) in enumerate(zip(p.front.records,k['ord'])):
   f=int(f);b,s=int(m['book']),int(m['side']);end=p.ends[i];z=max(f+1,int(np.searchsorted(t,t[f]+3000,'left')));self.clock[i]=t[f]-t[f-1]<=2000 and t[f-1]%DAY>=3600000 and t[f]%DAY<DAY-32000
   if z<=end and t[z]-t[f]<=3500 and not np.any(np.diff(t[f:z+1])>2000):self.dir3[i]=int(k['side'][i])*(int(q['b'][z])+int(q['a'][z])-int(q['b'][f])-int(q['a'][f]))/200.
   j=lookup.get((int(m['identity'][0]),b,1-s));a=p.envelopes
   if j is not None and k['ord'][j]==f and d['valid'][i] and d['valid'][j] and a[i,0]['status']==a[j,0]['status']==1:
    self.delta[i]=(int(a[j,0]['mark'])-int(a[i,0]['mark']))/100.;self.fit_valid[i]=self.clock[i]
  c=Counter();end=int(t[-1])+1
  for key in self.lanes:
   idx=p.read(key,end);c['known_direction_deliveries']+=int(np.isfinite(self.dir3[idx]).sum());c['known_economic_deliveries']+=int(np.isfinite(self.delta[idx]).sum());c['strict_fold_eligible_deliveries']+=int(self.fit_valid[idx].sum())
   for cut in CUTS:
    jobs=self.fit_arguments(key,end,cut);c['deferred_fold_bindings']+=len(jobs);c['nonempty_fold_bindings']+=sum(len(v['y'])>0 for v in jobs.values());assert len(jobs)==8
   assert not any(len(v['y']) for v in self.fit_arguments(key,int(t[0]),2).values())
  self.archive=ArchivedLN45Forecasts();return dict(c,recipient_origins=len(self.lanes),recipient_lanes=len({k[0] for k in self.lanes}),source_reference_economic_scores=sum(v['economic_scores'] for v in self.archive.receipt.values()),source_reference_proposals=sum(v['proposals'] for v in self.archive.receipt.values()),source_months=self.archive.receipt,fit_called=False,authority_changed=False,complete_native_fold_population=False,source_only_not_new_OOF=True)
 def fit_arguments(self,key,cutoff,cut):
  if cut not in CUTS:raise ValueError('original LN45 fold')
  ids=self.parent.read(key,cutoff);b=self.lanes[key][0][0];sign=-1 if b==2 else 1;fit=self.fit_valid[ids] & (self.month<=cut);dirfit=fit & np.isfinite(self.dir3[ids]) & (self.dir3[ids]!=0);delta=np.clip(sign*self.delta[ids],-10,10);x=self.x[ids];rate=x[:,84+18+5*24];split=float(np.median(rate[fit])) if fit.any() else None;out={}
  def pkt(xx,yy,obj):return dict(x=xx,y=yy,params=dict(PARAM,objective=obj),rounds=32,cut=cut,calibration_month=cut+1,test_months=(cut+2,cut+3),recipient=key,fit_allowed=False,complete_population=False)
  for name,ix in FEATURES.items():
   out[name+'_dir']=pkt(x[dirfit][:,ix],(sign*self.dir3[ids][dirfit]>0).astype('i4'),'binary');out[name+'_econ']=pkt(x[fit][:,ix],delta[fit],'regression')
  for regime in (0,1):
   m=fit & ((rate>split)==bool(regime)) if split is not None else fit
   out[f'regime{regime}_econ']=dict(pkt(x[m],delta[m],'regression'),past_rate_median=split)
  return out
