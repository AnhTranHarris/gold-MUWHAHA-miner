from study import *
# Causal reserve translations are valid only as immediate outcome hypotheses. They do not transport downstream labels.
lib.transport.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_double,C.c_void_p];lib.transport.restype=C.c_int
VIEWS['transport']=[1,2,3,4,5,6,11,12,18,19,20,21,23,24,26,45,46,50,51,55,56]
VIEWS['transport_local']=[1,2,3,4,7,8,11,12,16,18,20,21,23,24,26,45,46,50,51,55,56]
class Transport(Analog):
 def __init__(self,a,view):
  super().__init__(a,view);self.Y=np.ascontiguousarray(np.column_stack([a.base_parent_reserve-a.x7,a.alt_parent_reserve-a.x7,a.cash,a.equity,a.late,a.negative,a.utility,a.deficit,np.zeros(len(a)),np.zeros(len(a))]),'f8')
 def predict(self,t):
  X=(t[self.cols].to_numpy('f8')-self.c)/self.s;k=min(256,self.n);ds,ix=self.tree.query(X,k=k,workers=2);ds=np.ascontiguousarray(ds.reshape(len(t),k)/np.sqrt(len(self.cols)));ix=ix.reshape(len(t),k).astype('i4');out=np.empty((len(t),23),'f8');res=t.x7.to_numpy()
  for i in range(len(t)):lib.transport(ix[i].ctypes.data,ds[i].ctypes.data,k,self.g.ctypes.data,self.d.ctypes.data,self.Y.ctypes.data,32,float(res[i]),out[i].ctypes.data)
  return out

def pred(train,test,view):
 out=np.full((len(test),23),np.nan)
 for act in (1,2):
  for side in (0,1):
   a=train[(train.act==act)&(train.x0==side)];idx=np.flatnonzero((test.act==act)&(test.x0==side));
   if len(a)>=16 and len(idx):out[idx]=Transport(a,view).predict(test.iloc[idx])
 return out

def main(m):
 natural={k:load(A/f'enriched_{k:02}.csv') for k in range(2,m+1)};stress=load(A/'stress_enriched.csv');t=natural[m];cut=int(pd.Timestamp(f'2026-{m:02}-01',tz='UTC').timestamp()*1000);tr=pd.concat([natural[k] for k in range(2,m)]+[stress],ignore_index=True);tr=tr[tr.maturity<cut];assert tr.maturity.max()<cut
 p=pred(tr,t,'transport');q=pred(tr,t,'transport_local');rows=[];fore=[]
 for n,v in [('transport',p),('transport_local',q)]:
  ok=np.isfinite(v[:,0]);a=tr.groupby('act')[['rescue','harm']].mean();
  for j,c in enumerate(['rescue','harm']):
   y=t[c].to_numpy()[ok];ref=t.act.map(a[c]).to_numpy()[ok];fore.append(dict(month=m,kind=n,head=c,n=len(y),brier=np.mean((v[ok,j]-y)**2),empirical_brier=np.mean((ref-y)**2)))
  rows.append(evaluate(t,gate(v),n,m))
 # Reserve-only benefit must not imply a favorable downstream outcome; require both views to agree on positive reserve advantage.
 masks={'transport_consensus':gate(p)&gate(q),'transport_uncertainty':gate(p,True)&gate(q,True)}
 for n,v in masks.items():rows.append(evaluate(t,v,n,m))
 # Diagnostic only: pure cliff classification, no intervention authority.
 for n,v in [('transport',p),('transport_local',q)]:
  mask=valid(v)&(v[:,9]>0);rows.append(evaluate(t,mask,n+'_cliff_only_diagnostic',m))
 pd.DataFrame(rows).to_csv(D/f'transport_results_{m:02}.csv',index=False);pd.DataFrame(fore).to_csv(D/f'transport_forecast_{m:02}.csv',index=False)
 out=t[['month','start','latency','first_id','ord','ms','maturity','act','day','d_net','d_parent_cliff','d_late','d_negative']].copy()
 for k,v in [('transport',p),('transport_local',q)]:out[[k+'_'+c for c in YCOL]+[k+'_se_'+c for c in YCOL]+[k+'_groups',k+'_days',k+'_radius']]=v
 out.to_csv(D/f'transport_pred_{m:02}.csv.gz',index=False,compression='gzip');print(pd.DataFrame(rows).to_string(index=False),flush=True)
if __name__=='__main__':
 import sys
 main(int(sys.argv[1]))
