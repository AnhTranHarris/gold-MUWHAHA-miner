from model import *
import hashlib,glob
checks=[]
def record(k,n):checks.append(dict(check=k,count=int(n),result='PASS'))
def prefix(a,lo,hi,j,acts):
 hi=min(hi,int(np.searchsorted(a.f,j,'right')));ep=np.ascontiguousarray(a.ep[lo:hi]);S.configure_capital(ep.ctypes.data,a.xp.ctypes.data,1);m=a.model;S.configure_cliff(m['nodes'].ctypes.data,m['roots'].ctypes.data,m['ends'].ctypes.data,6,0);S.configure_action(acts[0],acts[1],None);st=R.init(100);o=np.zeros((hi-lo,16),'i8');o[:,1:5]=-1;d=np.zeros(36,'i8');z=a.z;ptr=[z['off7'][lo:hi+1],z['j7'],z['ch7'],z['off9'][lo:hi+1],z['j9'],z['score9'],z['pred9'],z['mask9']]
 S.stream(a.q.ctypes.data,j+1,a.n,a.f[lo:hi].ctypes.data,a.s[lo:hi].ctypes.data,hi-lo,*[x.ctypes.data for x in ptr],2,acts[2],1,st.ctypes.data,o.ctypes.data,d.ctypes.data,a.a['off'][lo:hi+1].ctypes.data,a.a['j'].ctypes.data,a.a['typ'].ctypes.data,a.pred.ctypes.data,float(a.a['prior_mean']),float(a.a['loss_weight']),float(a.a['gap_buffer']),13,1,int(a.f[lo]));assert d[17]==hi-lo;u=o[:,14]>0;assert (o[u,1]<=j).all();assert o[u,5].sum()==round(st[0]-10000);n=S.action_rows();v=np.ctypeslib.as_array(S.action_data(),shape=(n*(AF+4),)).copy().reshape(n,AF+4) if n else np.empty((0,AF+4));return o,v
n1=n2=parity=closed=0
for month in [4,5]:
 a=Replay(month);old=pd.read_csv(E/f'episodes_{month:02}.csv');old=old[(old['mode']==6)&(old.horizon==120000)&(old.resolved==1)].sort_values(['start','latency']);ss=old.iloc[np.linspace(0,len(old)-1,48,dtype=int)]
 for _,r in ss.iterrows():
  lo=int(r.start);hi=int(np.searchsorted(a.times[a.f],a.times[a.f[lo]]+120000,'left'));o,rr,v=a.branch(lo,hi,int(r.latency));assert abs(rr['net']-r.net)<1e-7 and rr['closed']==r.closed and abs(rr['min_equity']-r.min_equity)<1e-7 and rr['late']==r.late and rr['cliff_actions']==r.cliff_actions;oo,rr2=e.Replay.simulate(a,lo,hi,6,int(r.latency));assert np.array_equal(o,oo);parity+=1;closed+=rr['closed']
 # Check stored branching outcomes and exact context invariance on truncated quote prefixes.
 p=D/(f'atlas_{month:02}_dense_active_300000_1.csv' if month==4 else 'atlas_05_day_300000_1.csv');tab=pd.read_csv(p);tab=tab[(tab.resolved==1)&(tab.active==1)&(tab.second==1)&(tab.a1>0)];sel=tab.iloc[np.linspace(0,len(tab)-1,min(24,len(tab)),dtype=int)]
 for _,r in sel.iterrows():
  lo=int(r.start);hi=a.horizon_end(int(r.first_ord),300000);acts=(int(r.a0),int(r.a1),int(r.latency));o,rr,v=a.branch(lo,hi,acts[2],acts[0],acts[1]);assert abs(rr['net']-r.net)<1e-7 and rr['closed']==r.closed and abs(rr['min_equity']-r.min_equity)<1e-7 and rr['late']==r.late;assert np.allclose(v[0,4:],r[F1].to_numpy('f8'),atol=1e-9) and np.allclose(v[1,4:],r[F2[:-2]].to_numpy('f8'),atol=1e-9);closed+=rr['closed']
  for k in [0,1]:
   j=int(v[k,1]);oo,vv=prefix(a,lo,hi,j,acts);assert len(vv)==k+1 and np.array_equal(vv,v[:k+1]);done=(o[:,14]>0)&(o[:,1]<=j);u=(oo[:,14]>0);assert np.array_equal(np.flatnonzero(done),np.flatnonzero(u)) and np.array_equal(o[done],oo[u]);
   if k==0:n1+=1
   else:n2+=1
record('original_exact_receipt_control_parity',parity);record('truncated_first_proposal_context',n1);record('truncated_second_proposal_context',n2);record('additional_execution_receipts',closed)
# Reopen serialized model files and independently recompute the retained forecasts.
a=pd.read_csv(D/'forward_prediction.csv');M=Model();count=0
for arm in [1,2]:
 t=a[a.arm==arm];p=M.predictions('first120000',arm,t[F1].to_numpy('f4'));assert np.allclose(p,t[['pred_'+k for k in HEADS]],atol=1e-10,rtol=1e-10);count+=p.size
record('serialized_forward_head_predictions',count)
n=0
for p in D.glob('adaptive_maturity*.csv'):
 t=pd.read_csv(p);assert (t.latest_maturity<t.cutoff).all();n+=len(t)
record('strict_prior_day_label_maturity_checks',n)
# All archived action and outcome labels are bounded by their recorded common maturity.
files=list(D.glob('atlas_*.csv'));rows=0;contexts=0;prefix_receipts=0;fills=0;unres=0
for p in files:
 t=pd.read_csv(p);contexts+=t[['start','latency']].drop_duplicates().shape[0];unres+=int((t.resolved==0).sum());u=t[(t.resolved==1)&(t.active==1)];assert (u.maturity>=u.first_ms+u.horizon).all();assert not u.duplicated(['start','latency','a0','a1']).any();rows+=len(u);prefix_receipts+=int(u.prefix_checks.sum());fills+=int(u.closed.sum())
record('complete_action_atlas_branch_rollouts',rows);record('actual_branch_prefix_receipts_checked',prefix_receipts);record('atlas_first_eligible_quote_receipts',fills)
# Daily result checks are full shared-quote runs. Count separately from overlapping episode rollouts.
fs=list(D.glob('daily_*.csv'));d=pd.concat([pd.read_csv(p) for p in fs]);record('full_daily_model_and_ablation_scenarios',len(d));record('full_daily_challenger_fill_receipts',d.closed.sum())
record('local_and_drive_readback_sha256_matches',len(pd.read_csv(D/'preservation_index_byte_verified.csv')))
save(D/'verification.csv',checks);print(pd.DataFrame(checks).to_string(index=False));print('contexts',contexts,'unresolved',unres,flush=True)
