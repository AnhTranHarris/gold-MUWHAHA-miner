from joint import *
import hashlib,zipfile
checks=[]
def rec(k,n):checks.append(dict(check=k,count=int(n),result='PASS'))
# All pinned parent payloads and quote files. Stream hashes rather than allocate copies.
p=D.parent/'plerci_release';n=0
for line in (p/'MANIFEST.sha256').read_text().splitlines():
 h,f=line.split(maxsplit=1);assert hashlib.file_digest((p/f.strip()).open('rb'),'sha256').hexdigest()==h;n+=1
rec('parent_payload_sha256',n)
for name in ['RAW_QUOTES.sha256','INPUTS.sha256']:
 n=0
 for line in (p/name).read_text().splitlines():
  h,f=line.split(maxsplit=1);path=p/f.strip();assert hashlib.file_digest(path.open('rb'),'sha256').hexdigest()==h;n+=1
 rec(name,n)
# Verify native regime features with independent prefix-only NumPy arithmetic (no future data).
n=0
for m in [2,3,4,5]:
 a=enrich(m);q=R.qload(m);t=np.ascontiguousarray(q['t']);
 for r in a.iloc[np.linspace(0,len(a)-1,64,dtype=int)].itertuples():
  j=int(r.ord);side=-1 if r.x0 else 1;v=[]
  for w in [7000,30000,120000]:
   l=int(np.searchsorted(t[:j+1],t[j]-w,'left'));a0=q[l:j+1];mid=(a0['a'].astype('f8')+a0['b'])*.005;move=np.abs(np.diff(mid)).sum();d=(mid[-1]-mid[0])*side;dt=np.diff(t[l:j+1]);v.extend([d,d/move if move else 0.,dt.max()/1000 if len(dt) else 0.,(j-l)*1000/max(1,int(t[j]-t[l])),np.mean(a0['a']-a0['b'])/100.])
  assert np.allclose(v,[getattr(r,k) for k in REG],atol=1e-8,rtol=1e-8);n+=len(v)
rec('independent_regime_prefix_values',n)
# Reconstruct held-out branch outcomes in original native replay, using precise starting balances.
import stress_atlas as SA
W.A=SA.StressFebruary();W.TM=W.A.times[W.A.f];W.M=2;n=0;prefix=0;fill=0
for stress,filename in [(False,'branches_02.csv'),(True,'stress_branches.csv')]:
 a=pd.read_csv(D/filename);sel=a.iloc[np.linspace(0,len(a)-1,32,dtype=int)]
 for r in sel.itertuples():
  A=W.A;A.cap=float(r.start_capital) if stress else 100.;lo=int(r.start);hi=int(np.searchsorted(W.TM,W.TM[lo]+300000,'left'));j=int(r.ord);i=int(r.first_id)-lo;b,br,v=A.run(lo,hi,int(r.latency),collect=1);o,rr,_=A.run(lo,hi,int(r.latency),(i,j,int(r.act)));assert rr['release_changes']==1
  for k in ['net','gross_loss','min_equity','closed','late']:assert abs(br[k]-getattr(r,'base_'+k))<1e-7 and abs(rr[k]-getattr(r,'alt_'+k))<1e-7
  bb=SA.stress_metrics(A,b,br,lo,hi,i,int(r.maturity));zz=SA.stress_metrics(A,o,rr,lo,hi,i,int(r.maturity))
  for k in ['parent_reserve','chain_min_reserve','terminal_reserve','chain_cliff','parent_cash']:assert abs(bb[k]-getattr(r,'base_'+k))<1e-7 and abs(zz[k]-getattr(r,'alt_'+k))<1e-7
  done=(b[:,14]>0)&(b[:,1]<=j);assert np.array_equal(done,(o[:,14]>0)&(o[:,1]<=j)) and np.array_equal(b[done],o[done]);prefix+=done.sum();fill+=br['closed']+rr['closed'];n+=1
rec('independent_branch_replays',n);rec('branch_prefix_receipts',prefix);rec('independent_fill_receipts',fill)
# Validate serialized model/native parity and strict label maturity.
n=0;mat=0;pv=0
for m in [3,4,5]:
 mod=Joint(m);n+=mod.checks;a=data(m);p=pd.read_csv(D/f'pred{m:02}.csv')
 for act in [1,2]:
  t=a[a.act==act]
  for v,feat,heads in [('base',BASE,CORE),('regime',ALL,HEADS)]:
   if (act,v) not in mod.models:continue
   r=p[(p.act==act)&(p.variant==v)];assert np.array_equal(r.ord,t.ord);z=mod.predict(act,t[feat].to_numpy('f4'),v);assert np.allclose(z,r[['p_'+h for h in heads]],atol=1e-10,rtol=1e-10);pv+=z.size
   if v=='regime':assert (np.diff(z[:,len(CORE):len(CORE)+len(TH)],axis=1)<=1e-12).all() and (np.diff(z[:,len(CORE)+len(TH):],axis=1)<=1e-12).all()
 for f in [D/f'fit{m:02}.csv',D/f'joint_fit{m:02}.csv']:
  t=pd.read_csv(f);assert (t.maturity_max<t.cutoff).all();mat+=int(t.rows.sum())
rec('native_serialized_sample_prediction_values',n);rec('serialized_forward_prediction_values',pv);rec('strict_prior_cutoff_rows_across_fit_partitions',mat)
a=pd.read_csv(D/'all_daily.csv');assert len(a)==1792 and a.groupby('kind').size().eq(256).all() and (a.stopout==0).all();rec('completed_full_daily_scenarios',len(a));rec('validated_fills_across_full_daily_runs',a.closed.sum());rec('scheduled_rows_in_full_daily_runs',a.scheduled.sum())
# Verify all complete context block receipts, avoid silently discarding failed start scenarios.
for s,n0 in [('contexts_02.csv',1824),('stress_contexts.csv',5472)]:
 c=pd.read_csv(D/s);assert len(c)==n0;assert 'error' not in c or c.error.isna().all(),c[c.error.notna()] if 'error' in c else '';rec(s,n0)
pd.DataFrame(checks).to_csv(D/'verification.csv',index=False);print(pd.DataFrame(checks).to_string(index=False))
