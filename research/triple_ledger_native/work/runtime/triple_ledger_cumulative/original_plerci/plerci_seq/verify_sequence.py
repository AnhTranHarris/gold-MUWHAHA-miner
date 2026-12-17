"""Independent reference checks on causal prefixes, grammar, serialized models and execution receipts."""
from fit_sequence import *
import glob,zipfile
rng=np.random.default_rng(20261129);rows=[]
def reference(q,f,a,s,end,b):
 cash=lambda j:int(q[f]['b']-q[j]['a']-2) if s else int(q[j]['b']-q[f]['a']-2)
 ref=cash(a);code=0;ct=0;last=a
 for j in range(a+1,len(q)):
  if q[j]['t']>end:break
  if q[j]['t']-q[j-1]['t']>2000:return 15
  last=j;v=cash(j);delta=v-ref
  if abs(delta)<b:continue
  code=code*2+1+int(delta>0);ref=v;ct+=1
  if ct==3:return code
 return 15 if end-q[last]['t']>2000 or (last==len(q)-1 and q[last]['t']<end) else code
# Parent archive manifest exact bytes.
pa=D.parent/'plerci_next'/'HybridGate_PLERCI_04_07_RECOVERY_CAPITAL_MIXED_STRESS_20261129.zip'
with zipfile.ZipFile(pa) as z:
 assert z.testzip() is None
 n=0
 for line in z.read('SHA256SUMS').decode().splitlines():
  expected,name=line.split(maxsplit=1);name=name.strip().lstrip('*');assert hashlib.sha256(z.read(name)).hexdigest()==expected;n+=1
 rows.append(dict(month=0,check='parent_archive_payload_sha256',count=n))
for m in range(1,10):
 a=S.stressdata(m);seq=load(m);q=S.qload(m);v=np.load(S.V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];ids=rng.choice(len(a['j']),64,replace=False)
 for h in ids:
  i=a['i'][h];j=int(a['j'][h]);e=int(f[i]);ff=np.array([e],'i4');ss=np.array([s[i]],'i1');off=np.array([0,1],'i4');jj=np.array([j],'i4');X=np.zeros((1,42),'f4');L.prefix(q[:j+1].ctypes.data,ff.ctypes.data,ss.ctypes.data,1,off.ctypes.data,jj.ctypes.data,X.ctypes.data);assert np.array_equal(X[0],seq['x'][h]);
  for k,b in enumerate([25,50,100]):
   for l in range(2):
    cap=int(q['t'][e])+26500;end=cap if l else min(cap,int(q['t'][j])+7000);assert reference(q,e,j,int(s[i]),end,b)==seq['y'][h,k*2+l]
 rows += [dict(month=m,check='truncated_prefix_exact',count=len(ids)),dict(month=m,check='independent_grammar_label',count=6*len(ids))]
 if m==1:continue
 p=dict(np.load(T/f'forecast{m:02}.npz'));A=features(m,a,seq)[ids];pr=np.zeros((len(A),16),'f4');branch={0:np.ones(len(A),'f4')}
 for d in range(3):
  model=lgb.Booster(model_file=str(D/f'm{m:02}_transition{d}.txt'));nxt={}
  for c,pp in branch.items():
   z=model.predict(np.column_stack([A,np.full(len(A),c,'f4')]),num_threads=1).astype('f4');pr[:,c]=pp*z[:,0]
   if d==0:pr[:,15]=pp*z[:,3]
   for k in (0,1):
    child=c*2+1+k
    if d==2:pr[:,child]=pp*z[:,k+1]
    else:nxt[child]=pp*z[:,k+1]
  branch=nxt
 assert np.array_equal(pr,p['prob'][ids]);rows.append(dict(month=m,check='serialized_grammar_probability',count=pr.size))
 for name in ['direct','joint']:
  if name not in p:continue
  X=A if name=='direct' else np.column_stack([A,pr]);preds=[]
  for k in [0,1]:
   model=lgb.Booster(model_file=str(D/f'm{m:02}_{name}_head{k}.txt'));preds.append(model.predict(X,num_threads=1).astype('f4'))
  assert np.array_equal(np.column_stack(preds),p[name][ids,:2]);rows.append(dict(month=m,check=f'serialized_{name}_gain_loss',count=2*len(ids)))
 # All changed fixed and mixed execution receipts. Reconcile source side/cents and earliest eligible fill.
 if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:q=np.concatenate([q,S.qload(m+1)[:1]])
 for file in list(T.glob(f'diff_{m:02}_*.npz'))+list(T.glob(f'mixed_diff_{m:02}_*.npz')):
  z=np.load(file);i=z['i'];o=z['o'];u=o[:,14].astype(bool);i=i[u];o=o[u];e=f[i];x=o[:,1];lat=int(file.stem.split('_')[-1]) if not file.name.startswith('mixed') else None
  if lat is None:
   from chain_replay import delay_vector
   lat=delay_vector(q,e,s[i],-2)
  assert np.array_equal(o[:,5],np.where(s[i],q['b'][e]-q['a'][x]-2,q['b'][x]-q['a'][e]-2));assert np.all(q['t'][x]>=o[:,3]+lat);assert np.array_equal(o[:,7],q['t'][x]-q['t'][e]>=30000);prev=x-1;assert np.all((prev<=o[:,2])|(q['t'][prev]<o[:,3]+lat)|((o[:,2]<0)&(q['t'][prev]<=o[:,3])));rows.append(dict(month=m,check='independent_mixed_receipts' if file.name.startswith('mixed') else 'independent_fixed_receipts',count=len(i)))
 print('VERIFY',m,flush=True)
pd.DataFrame(rows).to_csv(D/'verification.csv',index=False);print(pd.DataFrame(rows).groupby('check')['count'].sum().to_string())
