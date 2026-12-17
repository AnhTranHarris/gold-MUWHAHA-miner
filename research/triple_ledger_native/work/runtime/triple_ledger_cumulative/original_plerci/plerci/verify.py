from shock import *
rng=np.random.default_rng(381);rows=[]
for m in range(1,10):
 a=stressdata(m);q=qload(m);v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];valid=np.flatnonzero(a['valid']);sample=rng.choice(valid,32,replace=False);checks=0
 for h in sample:
  i=a['i'][h];j=int(a['j'][h]);ff=f[i:i+1];ss=s[i:i+1];ord=np.full((1,8),-1,'i4');typ=np.full((1,8),-1,'i1');x=np.zeros((1,8,36),'f4');S.events(q.ctypes.data,j+1,ff.ctypes.data,ss.ctypes.data,1,ord.ctypes.data,typ.ctypes.data,x.ctypes.data);lo=a['off'][i];hi=h+1;n=hi-lo;assert np.array_equal(ord[0,:n],a['j'][lo:hi]);assert np.array_equal(typ[0,:n],a['typ'][lo:hi]);assert np.array_equal(x[0,:n],a['x'][lo:hi]);o=np.array([0,1],'i4');jj=np.array([j],'i4');g=np.empty((1,24),'f4');G.geom(q.ctypes.data,j+1,ff.ctypes.data,ss.ctypes.data,1,o.ctypes.data,jj.ctypes.data,g.ctypes.data);assert np.allclose(g[0],a['geo'][h],atol=1e-6,rtol=1e-6);checks+=1
  for k,l in enumerate([0,250,1000]):
   idx=max(j+1,np.searchsorted(q['t'],q['t'][j]+l,'left'));assert idx<len(q);c=(q['b'][ff[0]]-q['a'][idx] if ss[0] else q['b'][idx]-q['a'][ff[0]])-2;assert abs(c/100-a['y'][h,k])<1e-4;assert abs(v[f'hft07_hft09_{l}'][i,5]/100-a['y'][h,k+3])<1e-4
 ser=0
 if m>1:
  A,_=wide(m,a);pred=np.load(T/f'shock{m:02}.npz')['pred'][:,0]
  for r in range(4):
   for side in range(2):
    ix=rng.choice(np.flatnonzero((role(a['typ'])==r)&(a['x'][:,16]==side)),8,replace=False);Z=A[ix];p=f'shock_m{m:02}_r{r}_s{side}';out=np.zeros((8,48),'f4')
    for k in range(2):out[:,k]=lgb.Booster(model_file=str(D/f'{p}_head{k}.txt')).predict(Z,num_threads=1)
    leaf=lgb.Booster(model_file=str(D/f'{p}_partition.txt')).predict(Z,pred_leaf=True,num_threads=1);tab=np.load(D/f'{p}_leaf.npz');
    for k in range(leaf.shape[1]):out[:,2:]+=tab[str(k)][leaf[:,k]]/leaf.shape[1]
    assert np.allclose(out,pred[ix],atol=2e-5,rtol=2e-6);ser+=len(ix)*48
 rows.append(dict(month=m,prefix_checks=checks,paired_label_checks=checks*6,serialized_outputs=ser,events=len(a['j']),valid=int(a['valid'].sum()),status='PASS'));print(rows[-1],flush=True)
pd.DataFrame(rows).to_csv(D/'verification.csv',index=False)
