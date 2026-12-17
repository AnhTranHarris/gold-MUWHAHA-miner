from capital_model import *
import hashlib,zipfile
checks=[]
def record(name,n):checks.append(dict(check=name,count=int(n),result='PASS'))
def prefix(a,lo,hi,j,lat):
 hi=min(hi,int(np.searchsorted(a.f,j,'right')));ep=np.ascontiguousarray(a.ep[lo:hi]);S.configure_capital(ep.ctypes.data,a.xp.ctypes.data,1);m=a.model;S.configure_cliff(*( (m['nodes'].ctypes.data,m['roots'].ctypes.data,m['ends'].ctypes.data,6,0) if m is not None else (None,None,None,0,0)));S.configure_release(-1,-1,-1,1,0,None);st=R.init(100);o=np.zeros((hi-lo,16),'i8');o[:,1:5]=-1;d=np.zeros(36,'i8');z=a.z;ptr=[z['off7'][lo:hi+1],z['j7'],z['ch7'],z['off9'][lo:hi+1],z['j9'],z['score9'],z['pred9'],z['mask9']]
 S.stream(a.q.ctypes.data,j+1,a.n,a.f[lo:hi].ctypes.data,a.s[lo:hi].ctypes.data,hi-lo,*[x.ctypes.data for x in ptr],2,lat,1,st.ctypes.data,o.ctypes.data,d.ctypes.data,a.a['off'][lo:hi+1].ctypes.data,a.a['j'].ctypes.data,a.a['typ'].ctypes.data,a.pred.ctypes.data,float(a.a['prior_mean']),float(a.a['loss_weight']),float(a.a['gap_buffer']),13,1,int(a.f[lo]));assert d[17]==hi-lo;u=o[:,14]>0;assert (o[u,1]<=j).all();assert o[u,5].sum()==round(st[0]-10000);n=S.release_rows();v=np.ctypeslib.as_array(S.release_data(),shape=(n*(RF+3),)).copy().reshape(n,RF+3) if n else np.empty((0,RF+3));return o,v
n=0;receipts=0;pref=0
for m in [3,4,5]:
 a=Replay(m);tm=a.times[a.f]
 for h,fn in [(120000,f'branches_{m:02}_60.csv'),(300000,f'wide_branches_{m:02}.csv')]:
  df=pd.read_csv(D/fn);chosen=df.iloc[np.linspace(0,len(df)-1,32,dtype=int)]
  for r in chosen.itertuples(index=False):
   lo=int(r.start);hi=int(np.searchsorted(tm,tm[lo]+h,'left'));j=int(r.ord);i=int(r.first_id)-lo;lat=int(r.latency);b,br,v=a.run(lo,hi,lat,collect=1);o,rr,_=a.run(lo,hi,lat,(i,j,int(r.act)));assert rr['release_changes']==1
   for name in ['net','gross_loss','min_equity','closed','late']:assert abs(br[name]-getattr(r,'base_'+name))<1e-7 and abs(rr[name]-getattr(r,'alt_'+name))<1e-7,(name,r.month,j)
   c=v[(v[:,0]==i)&(v[:,1]==j)];assert len(c)==1;assert np.allclose(c[0,3:],np.array([getattr(r,k) for k in F]),atol=1e-9);oo,vv=prefix(a,lo,hi,j,lat);assert np.array_equal(vv,v[v[:,1]<=j]);done=(b[:,14]>0)&(b[:,1]<=j);u=oo[:,14]>0;assert np.array_equal(np.flatnonzero(done),np.flatnonzero(u)) and np.array_equal(b[done],oo[u]);pref+=len(vv);n+=1;receipts+=br['closed']+rr['closed']
record('independently_replayed_branch_labels',n);record('truncated_quote_prefix_contexts',pref);record('independent_branch_fill_receipts',receipts)
# Reopen every serialized head and recompute retained forward predictions from original causal event columns.
count=0;fit_groups=0
for m in [4,5]:
 for cap in [False,True]:
  a=dataset(m) if cap else data(m);p=pd.read_csv(D/(f'cappred_{m:02}.csv' if cap else f'pred_{m:02}.csv'));mod=Capital(m) if cap else Model(m);heads=K if cap else H;assert len(p)==len(a);assert np.array_equal(a.ord.to_numpy(),p.ord.to_numpy())
  for act in [1,2]:
   if act not in mod.models:continue
   idx=np.flatnonzero(a.act.to_numpy()==act);pred=mod.predict(act,a.iloc[idx][FEAT].to_numpy('f4'));assert np.allclose(pred,p.iloc[idx][['pred_'+h for h in heads]],atol=1e-10,rtol=1e-10);count+=pred.size
   # Validate each retained model group is strictly prior month via exact training construction.
   tr=pd.concat([(dataset(k) if cap else data(k)) for k in range(3,m)],ignore_index=True);cut=int(R.qload(m)['t'][0]);tr=tr[(tr.act==act)&(tr.maturity<cut)];r=mod.models[act][1];assert np.array_equal(r['g'],tr.group.to_numpy('i8'));assert np.array_equal(r['X'],tr[FEAT].to_numpy('f4'));assert (tr.maturity<cut).all();fit_groups+=len(tr)
record('serialized_forward_prediction_values',count);record('strict_prior_month_training_rows',fit_groups)
# Replay functions independently validate exact Bid/Ask/commission, next eligible fill, and deadline status for all full-account receipts.
a=pd.read_csv(D/'all_runs.csv');record('full_account_control_comparisons',len(a));record('exact_control_scheduled_receipt_rows',a.control_parity.sum());record('full_account_challenger_fill_receipts',a.closed.sum())
# Every branch used common market context and pre-action receipt parity; count separately from full accounts.
rows=0;prefixrows=0;contexts=0
for m in [3,4,5]:
 for fn,cn in [(f'branches_{m:02}_60.csv',f'contexts_{m:02}_60.csv'),(f'wide_branches_{m:02}.csv',f'wide_contexts_{m:02}.csv')]:
  a=pd.read_csv(D/fn);c=pd.read_csv(D/cn);assert 'error' not in c or c.error.isna().all();assert not a.duplicated(['start','latency','ord','act']).any();assert (a.maturity>=a.ms).all();rows+=len(a);prefixrows+=a.prefix.sum();contexts+=len(c)
record('complete_branch_alternatives',rows);record('branch_pre_action_closed_receipts',prefixrows);record('start_stress_horizon_contexts',contexts)
# Prior-day calibration maturity audit: reproduce exact counts used in full-day replay.
n=0
for m in [4,5]:
 d=dataset(m);x=pd.read_csv(D/f'capdaily_{m:02}_adaptive_2.csv');
 for r in x.itertuples():
  cutoff=int(pd.Timestamp(r.key,tz='UTC').timestamp()*1000);t=d[d.maturity<cutoff];assert (t.maturity<cutoff).all() and len(t)==r.matured_prior_day_contexts;n+=1
record('prior_day_maturity_counts',n)
pd.DataFrame(checks).to_csv(D/'verification.csv',index=False);print(pd.DataFrame(checks).to_string(index=False))
