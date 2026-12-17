from pathlib import Path
import hashlib,zipfile,ctypes as C,os
import numpy as np,pandas as pd
from scipy.spatial import cKDTree
D=Path(__file__).resolve().parent; P=D.parent; A=P/'plerci_cold'
YCOL=['rescue','harm','cash','reserve','equity','late','negative','utility','deficit','balance']
VIEWS={'capital':[1,2,3,4,7,8,11,12,16,38,39], 'structure':[1,2,3,4,5,6,11,12,18,20,21,23,24,26,45,46,50,51,55,56]}
lib=C.CDLL(str(D/'native.so'));lib.summarize.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_int,C.c_void_p];lib.summarize.restype=C.c_int

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def util(x):return np.where(x>=0,np.log1p(np.maximum(x,0)),x)
def load(p):
 p=Path(p)
 if os.environ.get('HYBRIDGATE_COMPACT')=='1' or not p.exists():p=D/'support_inputs'/(p.stem+'.csv.gz')
 a=pd.read_csv(p);a['group']=a.month*1000000+a.first_id;a['day']=a.ms//86400000
 a['d_parent_cliff']=a.alt_parent_cliff-a.base_parent_cliff
 a['rescue']=((a.base_parent_cliff==1)&(a.alt_parent_cliff==0)).astype(float);a['harm']=((a.base_parent_cliff==0)&(a.alt_parent_cliff==1)).astype(float)
 a['cash']=a.d_net;a['reserve']=a.d_parent_reserve;a['equity']=a.d_min_equity;a['late']=a.d_late;a['negative']=a.d_negative;a['utility']=util(a.alt_terminal_reserve)-util(a.base_terminal_reserve);a['deficit']=a.d_chain_deficit;a['balance']=a.rescue-a.harm
 return a

def verify_inputs():
 pairs=[(A/'enriched_02.csv',A/'HybridGate_PLERCI_28_31_COLD_START_RESERVE_STRESS_20261130.zip','branches_02.csv'),(A/'stress_enriched.csv',A/'HybridGate_PLERCI_28_31_COLD_START_RESERVE_STRESS_20261130.zip','stress_branches.csv')]+[(A/f'enriched_{m:02}.csv',P/'HybridGate_PLERCI_24_27_COOPERATIVE_PROTECTIVE_RELEASE_20261130.zip',f'wide_branches_{m:02}.csv') for m in (3,4,5)]
 rows=[]
 for f,z,n in pairs:
  with zipfile.ZipFile(z) as zz:
   a=pd.read_csv(f);b=pd.read_csv(zz.open(n));assert len(a)==len(b);assert list(a.columns[:len(b.columns)])==list(b.columns);assert np.allclose(a[b.columns].to_numpy(),b.to_numpy(),rtol=0,atol=1e-9,equal_nan=True)
  rows.append(dict(file=f.name,rows=len(a),original_columns=len(b.columns),derived_columns=len(a.columns)-len(b.columns),sha256=sha(f),status='archived branch columns equal; extra features not recomputed'))
 pd.DataFrame(rows).to_csv(D/'input_verification.csv',index=False)

class Analog:
 def __init__(self,a,view):
  self.cols=[f'x{i}' for i in VIEWS[view]];X=a[self.cols].to_numpy('f8');self.c=np.median(X,axis=0);self.s=np.maximum(np.quantile(X,.75,axis=0)-np.quantile(X,.25,axis=0),np.maximum(.2*np.std(X,axis=0),.05));self.Z=np.ascontiguousarray((X-self.c)/self.s);self.tree=cKDTree(self.Z);self.g=np.ascontiguousarray(a.group,'i8');self.d=np.ascontiguousarray(a.day,'i8');self.Y=np.ascontiguousarray(a[YCOL],'f8');self.n=len(a)
 def predict(self,t):
  X=(t[self.cols].to_numpy('f8')-self.c)/self.s;k=min(256,self.n);ds,ix=self.tree.query(X,k=k,workers=2);ds=ds.reshape(len(t),k)/np.sqrt(len(self.cols));ix=ix.reshape(len(t),k).astype('i4');ds=np.ascontiguousarray(ds);out=np.empty((len(t),2*len(YCOL)+3),'f8')
  for i in range(len(t)):lib.summarize(ix[i].ctypes.data,ds[i].ctypes.data,k,self.g.ctypes.data,self.d.ctypes.data,self.Y.ctypes.data,len(YCOL),32,out[i].ctypes.data)
  return out

def predict(train,test,view):
 out=np.full((len(test),2*len(YCOL)+3),np.nan)
 for act in (1,2):
  for side in (0,1):
   a=train[(train.act==act)&(train.x0==side)];idx=np.flatnonzero((test.act==act)&(test.x0==side));
   if len(a)>=16 and len(idx):out[idx]=Analog(a,view).predict(test.iloc[idx])
 return out

def valid(p):return (p[:,-3]>=16)&(p[:,-2]>=4)&(p[:,-1]<=2)
def gate(p,uncertain=False):
 n=len(YCOL);v=valid(p);risk=(p[:,5]<=1e-9)&(p[:,6]<=1e-9)&(p[:,4]>=0)&(p[:,8]<=1e-9)
 cash=(p[:,2]>0)&(p[:,3]>=0)&(p[:,9]>=0);rescue=(p[:,9]>0)&(p[:,3]>0)&(p[:,7]>0)
 if uncertain:
  cash &= p[:,2]-1.645*p[:,n+2]>0;rescue &= p[:,9]-1.645*p[:,n+9]>0
 return v&risk&(cash|rescue)

def evaluate(a,mask,kind,m):
 b=a.assign(selected=mask).sort_values(['start','latency','ms','ord','act'],kind='stable');keys=['start','latency'];base=b.drop_duplicates(keys);sel=b[b.selected].drop_duplicates(keys)
 # One action per archived five-minute episode; alternative suffix only, no chaining.
 non=base.set_index(keys).drop(sel.set_index(keys).index)
 return dict(month=m,kind=kind,contexts=len(a),episodes=len(base),selected_contexts=int(mask.sum()),selected_episodes=len(sel),base_net=base.base_net.sum(),paired_net=sel.d_net.sum(),gross_loss_delta=sel.d_gross_loss.sum(),negative_base=int(base.base_negative.sum()),negative_after=int(base.base_negative.sum()+sel.d_negative.sum()),rescue=int(sel.rescue.sum()),harm=int(sel.harm.sum()),deadline_delta=int(sel.d_late.sum()),min_equity_base=base.base_min_equity.min(),min_equity_after=np.min(np.r_[non.base_min_equity,sel.alt_min_equity]))

def main(month):
 natural={m:load(A/f'enriched_{m:02}.csv') for m in range(2,month+1)};stress=load(A/'stress_enriched.csv');test=natural[month].copy();cut=int(pd.Timestamp(f'2026-{month:02}-01',tz='UTC').timestamp()*1000);tr=pd.concat([natural[k] for k in range(2,month)]+[stress],ignore_index=True);tr=tr[tr.maturity<cut];assert tr.maturity.max()<cut
 pc=predict(tr,test,'capital');ps=predict(tr,test,'structure');pa=np.full_like(pc,np.nan)
 for day,ix in test.groupby('day').groups.items():
  history=test[(test.day<day)&(test.maturity<day*86400000)];ix=np.array(ix)
  if history.group.nunique()>=32:pa[ix]=predict(history,test.iloc[ix],'capital')
 masks={'capital_analog':gate(pc),'cooperative_views':gate(pc)&gate(ps),'day_uncertainty':gate(pc,True)&gate(ps,True),'matured_adaptive':gate(pc,True)&gate(pa,True)}
 rows=[evaluate(test,v,k,month) for k,v in masks.items()];forecast=[];supports=[]
 for k,p in [('capital',pc),('structure',ps),('prior_day',pa)]:
  ok=np.isfinite(p[:,0]);v=valid(p);supports.append(dict(month=month,view=k,n=len(test),predicted=int(ok.sum()),supported=int(v.sum()),median_neighbors=float(np.nanmedian(p[:,-3])) if ok.any() else 0,median_days=float(np.nanmedian(p[:,-2])) if ok.any() else 0,median_radius=float(np.nanmedian(p[:,-1])) if ok.any() else 0))
  for j,c in enumerate(YCOL):
   for act in (1,2):
    ix=ok&(test.act.to_numpy()==act);y=test[c].to_numpy()[ix];pred=p[ix,j]
    if len(y):
     a=tr[tr.act==act];w=1/a.groupby('group').group.transform('size');mean=np.average(a[c],weights=w) if len(a) else np.nan;err=lambda z:np.mean(z*z) if c in ('rescue','harm') else np.mean(np.abs(z));forecast.append(dict(month=month,view=k,act=act,head=c,n=len(y),error=err(pred-y),reference_error=err(mean-y)))
 out=test[['month','start','latency','first_id','ord','ms','maturity','act','day','d_net','d_parent_cliff','d_late','d_negative']].copy()
 for k,p in [('capital',pc),('structure',ps),('prior_day',pa)]:out[[k+'_'+c for c in YCOL]+[k+'_se_'+c for c in YCOL]+[k+'_groups',k+'_days',k+'_radius']]=p
 for k,v in masks.items():out[k]=v
 for name,obj in [('episode_results',rows),('forecast',forecast),('support',supports)]:pd.DataFrame(obj).to_csv(D/f'{name}_{month:02}.csv',index=False)
 out.to_csv(D/f'predictions_{month:02}.csv.gz',index=False,compression='gzip');print(pd.DataFrame(rows).to_string(index=False),flush=True)
if __name__=='__main__':
 import sys
 if sys.argv[1]=='verify':verify_inputs()
 else:main(int(sys.argv[1]))
