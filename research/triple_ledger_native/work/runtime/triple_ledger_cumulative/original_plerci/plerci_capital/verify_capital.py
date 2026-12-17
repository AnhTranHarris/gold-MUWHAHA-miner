from fit_capital import *
import fit_opportunity as O,fit_wait as W
import zipfile,hashlib,glob
rng=np.random.default_rng(20261130);rows=[]
# Integrity of exact preserved parent archive, its pins and original quote cache.
pa=D.parent/'plerci_seq'/'HybridGate_PLERCI_08_10_SEQUENTIAL_MONETARY_CAPITAL_20261129.zip'
with zipfile.ZipFile(pa) as z:
 assert z.testzip() is None
 count=0
 for line in z.read('SHA256SUMS').decode().splitlines():
  h,p=line.split(maxsplit=1);assert hashlib.sha256(z.read(p.strip().lstrip('*'))).hexdigest()==h;count+=1
 rows.append(dict(month=0,check='parent_archive_sha256',count=count))
for line in (D.parent/'plerci_seq'/'INPUTS.sha256').read_text().splitlines():
 h,p=line.split(maxsplit=1);assert hashlib.file_digest((D.parent/'plerci_seq'/p.strip()).open('rb'),'sha256').hexdigest()==h
rows.append(dict(month=0,check='upstream_dependency_sha256',count=len((D.parent/'plerci_seq'/'INPUTS.sha256').read_text().splitlines())))
for m in range(1,10):
 q=S.qload(m);assert hashlib.file_digest((S.RAW/f'month{m:02}.bin').open('rb'),'sha256').hexdigest()==S.PIN[f'month{m:02}.bin'];rows.append(dict(month=m,check='original_quote_sha256',count=1))
 if m<2:continue
 v=np.load(S.V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];a=get(m,'entry');ids=rng.choice(len(f),32,replace=False);j=np.maximum(f[ids]-1,0);X=a['x'][ids]
 for i,h in enumerate(ids):assert np.array_equal(cadence(q[:j[i]+1],j[i:i+1],s[h:h+1])[0],X[i])
 rows.append(dict(month=m,check='truncated_entry_cadence_prefix',count=len(ids)))
 for kind in ['entry','opportunity']:
  p=np.load(T/f'pred_{kind}_{m:02}.npz')['pred'][ids];heads=5 if kind=='entry' else 4
  for k in range(heads):
   name=f'{kind}_{m:02}_u{k}.txt' if k<4 else f'{kind}_{m:02}_gap.txt';model=lgb.Booster(model_file=str(D/name));assert np.array_equal(model.predict(X,num_threads=1).astype('f4'),p[:,k])
  rows.append(dict(month=m,check=f'serialized_{kind}_prediction',count=heads*len(ids)))
 if m>=3:
  p=np.load(T/f'pred_wait_{m:02}.npz')['pred'][ids];op=np.load(T/f'pred_opportunity_{m:02}.npz')['pred'][ids]
  for k in range(4):
   model=lgb.Booster(model_file=str(D/f'wait_{m:02}_u{k}.txt'));assert np.array_equal(op[:,k]-np.maximum(0,model.predict(X,num_threads=1).astype('f4')),p[:,k])
  rows.append(dict(month=m,check='serialized_wait_prediction',count=4*len(ids)))
 # Independent Python one-child labels on all three parent execution schedules.
 t=q['t'][f];cost=(np.where(s,q['b'][f],q['a'][f])/50.+q['a'][f]-q['b'][f]+2)/100.;pc=np.load(T/f'pred_opportunity_{m:02}.npz')['pred'];wy,wok=W.wait_y(m)
 def u(x):return np.log1p(x) if x>=0 else x
 for l in [0,250,1000]:
  base=np.column_stack([v[f'hft07_hft09_{l}'],np.zeros(len(f),'i8')]);d=np.load(f'/tmp/plerci_next/diff_{m:02}_residual_{l}.npz');base[d['i']]=d['o'];ct=base[:,4];net=base[:,5]/100.;y,ok=O.labels(t,ct,cost,net,int(q['t'][-1]))
  for i in ids:
   lo=np.searchsorted(t,ct[i],'right');hi=np.searchsorted(t,ct[i]+120000,'right')
   for k,r in enumerate(K):
    cap=cost[i]+r;ia=np.flatnonzero(cost[lo:hi]<=cap+net[i]);ib=np.flatnonzero(cost[lo:hi]<=cap);aa=net[lo+ia[0]] if len(ia) else 0.;bb=net[lo+ib[0]] if len(ib) else 0.;ref=[u(r+net[i]+aa)-u(r+bb),int(len(ib)>0 and len(ia)==0),int(len(ia)>0 and len(ib)==0),net[i]+aa-bb];assert np.allclose(y[i,k],ref,rtol=1e-5,atol=2e-5)
  rows.append(dict(month=m,check='independent_one_child_label',count=len(ids)*4))
 for i in ids:
  lo=np.searchsorted(t,t[i],'right');hi=np.searchsorted(t,t[i]+120000,'right')
  for k,r in enumerate(K):
   cap=cost[i]+r;ix=np.flatnonzero(cost[lo:hi]<=cap);ref=0.
   if len(ix):
    j=lo+ix[0];ref=max(0.,np.interp(cap-cost[j],K,pc[j,:4]))*np.exp(-(t[j]-t[i])/120000.)
   assert abs(wy[i,k]-ref)<1e-5
 rows.append(dict(month=m,check='independent_wait_label',count=len(ids)*4))
 print('VERIFY',m,flush=True)
# Complete March post-entry model only, including current-event prefix.
m=3;a=get(m,'exit');ids=rng.choice(len(a['x']),32,replace=False);p=np.load(T/'pred_exit_03.npz')['pred'][ids];v=np.load(S.V/'execution_03.npz');e=S.stressdata(m);q=S.qload(m)
for k in range(5):
 model=lgb.Booster(model_file=str(D/(f'exit_03_u{k}.txt' if k<4 else 'exit_03_gap.txt')));assert np.array_equal(model.predict(a['x'][ids],num_threads=1).astype('f4'),p[:,k])
for h in ids:
 j=int(e['j'][h]);ss=v['correct_side'][e['i'][h]:e['i'][h]+1];assert np.array_equal(cadence(q[:j+1],np.array([j],'i4'),ss)[0],a['x'][h,-38:])
rows.extend([dict(month=3,check='serialized_exit_prediction',count=160),dict(month=3,check='truncated_exit_cadence_prefix',count=32)])
# Independently verify retained changed/failed account trace receipts.
import chain_replay as R
for m in range(3,10):
 q=S.qload(m);v=np.load(S.V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];count=0;sc=0
 for path in T.glob(f'trace_2026-{m:02}-*.npz'):
  z=np.load(path);i=z['i'];o=z['o'];lat=int(path.stem.split('_')[-1]);ff=f[i];ss=s[i];jj=o[:,1];
  if len(jj):
   # rare cross-boundary exits use the next month's first quote.
   qq=q if jj.max()<len(q) else np.concatenate([q,S.qload(m+1)[:1]]);delay=R.delay_vector(qq,ff,ss,lat);assert np.array_equal(o[:,5],np.where(ss,qq['b'][ff]-qq['a'][jj]-2,qq['b'][jj]-qq['a'][ff]-2));assert np.array_equal(o[:,7],qq['t'][jj]-qq['t'][ff]>=30000);assert np.all(qq['t'][jj]>=o[:,3]+delay);prev=jj-1;assert np.all((prev<=o[:,2])|(qq['t'][prev]<o[:,3]+delay)|((o[:,2]<0)&(qq['t'][prev]<=o[:,3])));count+=len(i)
  assert np.sum(z['status']==1)==len(i);sc+=1
 rows.extend([dict(month=m,check='independent_trace_fills',count=count),dict(month=m,check='retained_trace_scenarios',count=sc)])
pd.DataFrame(rows).to_csv(D/'verification.csv',index=False);print(pd.DataFrame(rows).groupby('check')['count'].sum().to_string())
