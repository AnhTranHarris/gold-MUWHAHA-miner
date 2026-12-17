"""Joint competing benefit/harm model with reserve stress and group-weighted evidence.
One additional research hypothesis, not threshold search. Train only matured earlier months.
"""
from replay import *
JH=['good','bad','utility','deficit','late','net','rescue','harm']
JB={'good','bad','rescue','harm'}
def labels(a):
 a=a.copy();a['rescue']=((a.base_parent_cliff==1)&(a.alt_parent_cliff==0)).astype(float);a['harm']=((a.base_parent_cliff==0)&(a.alt_parent_cliff==1)).astype(float);a['utility']=util(a.alt_terminal_reserve.to_numpy())-util(a.base_terminal_reserve.to_numpy());a['deficit']=np.maximum(0,-a.alt_chain_min_reserve)-np.maximum(0,-a.base_chain_min_reserve);a['late']=a.d_late;a['net']=a.d_net
 # Mutually exclusive ordered action labels. Financial rescue may justify an immediate cash cost,
 # but must not increase deadline failures, lower minimum equity or destroy subsequent access.
 bad=(a.harm>0)|(a.d_no_later_admission>0)|(a.d_chain_cliff>0)|(a.d_late>0)|(a.d_negative>0)|((a.d_net<0)&(a.rescue==0)&(a.d_access<=0))
 good=((a.rescue>0)|(a.d_access>0)|(a.d_net>0))&(~bad)&(a.d_min_equity>=-1e-9)&(a.d_chain_min_reserve>=-1e-9)&(a.utility>0)
 a['good']=good.astype(float);a['bad']=bad.astype(float);a['group']=a.month*1000000+a.first_id;a['day']=a.ms//86400000
 assert not (good&bad).any();return a

def stress_data():
 p=D/'stress_enriched.csv'
 if p.exists():return labels(pd.read_csv(p))
 a=pd.read_csv(D/'stress_branches.csv');q=R.qload(2);j=np.ascontiguousarray(a.ord,'i4');s=np.ascontiguousarray(a.x0,'i1');v=np.empty((len(a),15),'f8');LIB.regime_batch(q.ctypes.data,j.ctypes.data,s.ctypes.data,len(a),v.ctypes.data);a[REG]=v;a.to_csv(p,index=False);return labels(a)
def fitj(m):
 cut=int(R.qload(m)['t'][0]);base=pd.concat([labels(enrich(k)) for k in range(2,m)],ignore_index=True);stress=stress_data();meta={};report=[]
 for kind,tr in [('joint_natural',base),('joint_stress',pd.concat([base,stress],ignore_index=True))]:
  tr=tr[tr.maturity<cut];meta[kind]={}
  for act in [1,2]:
   a=tr[tr.act==act];X=a[ALL].to_numpy('f4');w=1/a.groupby('group').group.transform('size').to_numpy();w=w/w.mean() if len(w) else w
   if not len(a):continue
   store={}
   for h in JH:store[h]=fit_head(X,a[h].to_numpy('f8'),w,D/f'joint{m:02}_{kind}_{act}_{h}.txt',h in JB)
   meta[kind][str(act)]={'heads':store,'mean':np.average(a[JH],weights=w,axis=0).tolist()};report.append(dict(month=m,kind=kind,act=act,rows=len(a),parents=a.group.nunique(),days=a.day.nunique(),good=int(a.good.sum()),bad=int(a.bad.sum()),maturity_max=int(a.maturity.max()),cutoff=cut))
 (D/f'joint{m:02}.json').write_text(json.dumps(meta,indent=2));pd.DataFrame(report).to_csv(D/f'joint_fit{m:02}.csv',index=False)
class Joint(Fast):
 def __init__(self,m):
  super().__init__(m);self.jflat={};self.jheads={};self.jmean={};meta=json.loads((D/f'joint{m:02}.json').read_text())
  for kind,v in meta.items():
   for act,info in v.items():
    k=(kind,int(act));h=load_heads(info['heads'],JH);self.jheads[k]=h;self.jflat[k]=Flat(h,JH,JB);self.jmean[k]=np.array(info['mean'])
  a=enrich(m)
  for (kind,act),flat in self.jflat.items():
   X=a[a.act==act][ALL].to_numpy('f4');X=X[np.linspace(0,len(X)-1,min(len(X),32),dtype=int)] if len(X) else X
   if len(X):
    p=predict_heads(self.jheads[(kind,act)],X);assert np.allclose(np.array([flat(x) for x in X]),p,atol=1e-10,rtol=1e-10);self.checks+=p.size
 def choose(self,act,x,kind,parent=True):
  if not kind.startswith('joint_'):return super().choose(act,x,kind,parent)
  if parent and self.parent is not None:
   c=self.parent_decision(act,x[self.bidx].astype('f4'))
   if c:return c
  k=(kind,act)
  if k not in self.jflat:return 0
  p=self.jflat[k](x[self.aidx]);return act if self.jgate(p) else 0
 @staticmethod
 def jgate(p):return p[0]>p[1] and p[2]>0 and p[3]<=1e-9 and p[4]<=1e-9 and p[6]>=p[7]
def forecastj(m):
 a=labels(enrich(m));mod=Joint(m);rows=[];rec=[]
 for (kind,act),h in mod.jheads.items():
  t=a[a.act==act];X=t[ALL].to_numpy('f4');Y=t[JH].to_numpy();p=predict_heads(h,X);mean=mod.jmean[(kind,act)]
  for i,n in enumerate(JH):
   fun=(lambda z:np.mean(z*z)) if n in JB else (lambda z:np.mean(abs(z)));rows.append(dict(month=m,kind=kind,act=act,head=n,n=len(t),error=fun(p[:,i]-Y[:,i]),mean_error=fun(mean[i]-Y[:,i])))
  take=np.array([mod.jgate(z) for z in p]);rec.append(dict(month=m,kind=kind,act=act,n=len(t),selected=int(take.sum()),net=t.loc[take,'d_net'].sum(),rescue=int(t.loc[take,'rescue'].sum()),harm=int(t.loc[take,'harm'].sum()),good=int(t.loc[take,'good'].sum()),bad=int(t.loc[take,'bad'].sum())))
 pd.DataFrame(rows).to_csv(D/f'joint_forecast{m:02}.csv',index=False);pd.DataFrame(rec).to_csv(D/f'joint_selected{m:02}.csv',index=False);print(pd.DataFrame(rec).to_string(index=False),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='fit':
  for m in map(int,sys.argv[2:]):fitj(m);forecastj(m)
 else:
  import replay
  replay.Fast=Joint;replay.run(int(sys.argv[2]),['joint_natural','joint_stress'])
