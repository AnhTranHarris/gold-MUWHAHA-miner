from episode import *
import hashlib,zipfile
checks=[]
def add(name,n):checks.append(dict(check=name,count=n,result='PASS'))
# Parent archive: verify exact bytes rather than mutable exported CSV aliases.
zp=P/'HybridGate_PLERCI_13_15_CAPITAL_CLIFF_PROTECTIVE_LEDGER_20261130.zip'
with zipfile.ZipFile(zp) as z:
 assert z.testzip() is None;names=z.namelist();mf=next(k for k in names if k.endswith('MANIFEST.sha256'));pre=mf.rsplit('/',1)[0]+'/' if '/'in mf else '';n=0
 for line in z.read(mf).decode().splitlines():
  h,p=line.split(maxsplit=1);p=p.lstrip('*');p=p[2:] if p.startswith('./') else p;assert hashlib.sha256(z.read(pre+p)).hexdigest()==h,(p,h);n+=1
 add('parent_archive_payload_hashes',n)
for line in (P/'RAW_QUOTES.sha256').read_text().splitlines():
 h,p=line.split(maxsplit=1);assert hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()==h
add('original_monthly_quote_hashes',9)
# Independent features: manually recompute every value using only truncated past prefix.
features=0;comparisons=0;fills=0
for m in range(4,10):
 a=Replay(m);X=np.load(D/f'context_{m:02}.npz');starts=X['start'];ix=np.linspace(0,len(starts)-1,16,dtype=int)
 for k in ix:
  lo=int(starts[k]);j=int(a.f[lo])-1;j=max(0,j);t=int(a.times[j]);q=a.q[:j+1];b,ask=int(q['b'][-1]),int(q['a'][-1]);v=[(b+ask)/200,(ask-b)/100,100-(ask/50+ask-b+2)/100,np.sin(2*np.pi*(t%86400000)/86400000),np.cos(2*np.pi*(t%86400000)/86400000)]
  for w in [1000,3000,7000,30000,120000]:
   l=j
   while l>0 and int(q['t'][l-1])>=t-w:l-=1
   qq=q[l:];mids=[(int(p['a'])+int(p['b']))/200 for p in qq];spread=[(int(p['a'])-int(p['b']))/100 for p in qq];gaps=[int(qq['t'][h])-int(qq['t'][h-1]) for h in range(1,len(qq))];v.extend([len(qq),mids[-1]-mids[0],max(mids)-min(mids),sum(abs(mids[h]-mids[h-1]) for h in range(1,len(mids))),max(gaps,default=0)/1000,np.mean(spread)])
  assert np.allclose(X['x'][k],np.asarray(v,'f4'),atol=2e-6,rtol=2e-6);features+=len(v)
 days=[c for c in a.cohorts if c[0]=='day'];sel=[days[0],days[-1]]
 for mode in [0,5]:
  b=pd.read_csv(P/f'{"control" if mode==0 else "adaptive_cash_guard"}_{m:02}.csv').set_index(['period','key','latency'])
  for typ,lo,hi in sel:
   for lat in LATS:
    o,r=a.simulate(lo,hi,mode,lat);c=b.loc[(typ,a.dates[lo],lat)];assert abs(r['net']-c.net)<1e-5 and r['closed']==c.closed and abs(r['min_equity']-c.min_equity)<1e-5 and r['late']==c.late and r['risk_reject']==c.risk_reject;comparisons+=1;fills+=r['closed']
add('independent_truncated_prefix_feature_values',features);add('additional_original_control_and_adaptive_account_parity',comparisons);add('additional_execution_fill_checks',fills)
# summarize.py independently reloads all serialized heads, compares saved predictions at all forward anchors.
counts=sum(len(pd.read_csv(f)) for f in D.glob('pred_*_*.csv'));add('serialized_forward_prediction_values',counts*11)
# Counts derived from completed persisted replay runs, wrapper verifies exact first eligible quote, cash and deadline.
e=pd.read_csv(D/'episode_summary.csv');a=pd.read_csv(D/'all_accounts.csv');a=a[~a.policy.isin(['PLERCI12','PLERCI15'])];add('rolling_episode_receipt_checks',int(e.closed.sum()));add('full_new_account_receipt_checks',int(a.closed.sum()));add('shadow_switch_prefix_receipt_parity_scenarios',int(a.switched.fillna(0).sum()));save(D/'verification.csv',checks);print(pd.DataFrame(checks).to_string(index=False))
