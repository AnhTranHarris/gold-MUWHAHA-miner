"""Independent prefix, execution and serialized-score checks. No model fitting."""
from fit_cliff import *
from fit_pool import targets
import hashlib
rows=[]; count=0; tracecount=0; prefix=0; pooled=0; sourcecount=0
for m in range(3,10):
 q=R.qload(m); v=np.load(R.V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];ts=q['t'];n=len(q)
 # independent quote-label verification, using all saved valid label rows
 for file in sorted(T.glob(f'train_2026-{m:02}-*.npz')):
  a=dict(np.load(file));g=a['g'];j=a['j'];ff=f[g];lat=int(file.stem.rsplit('_',1)[1]);delay=R.delay_vector(q,ff,s[g],lat); ready=np.maximum(j+1,np.searchsorted(ts,ts[j]+delay,'left'));assert np.array_equal(ready,a['ready']) and (ready<n).all();val=np.where(s[g],q['b'][ff]-q['a'][ready]-2,q['b'][ready]-q['a'][ff]-2)/100.;assert np.array_equal(val,a['close']) and (a['mature']>=ts[ready]).all();count+=len(g)
  # at least one prefix check per retained cohort, never look beyond j
  for i in np.linspace(0,len(g)-1,min(3,len(g)),dtype=int) if len(g) else []:
   st=int(ff[i]);k=int(j[i]);z=q[:k+1];x=a['x'][i];t=z['t'][k];p=z[st:k+1];pn=(p['b']-p['a'][0]-2 if not s[g[i]] else p['b'][0]-p['a']-2)/100.;mark=pn[-1];peak=pn.max();low=pn.min();peakj=st+pn.argmax();expect=[int(s[g[i]]),(t-z['t'][st])/1000,mark,peak,low,peak-mark,(t-z['t'][peakj])/1000];assert np.allclose(x[:7],expect,atol=2e-4);assert np.isclose(x[8],x[7]+mark,atol=2e-4);assert np.isclose(x[12],(z['a'][k]-z['b'][k])/100,atol=1e-5);assert np.isclose(x[13],(t-z['t'][k-1])/1000,atol=1e-4)
   for w,off in [(250,18),(1000,21),(3000,24)]:
    lo=np.searchsorted(z['t'],t-w,'left');mid=(z['a'][lo:k+1]+z['b'][lo:k+1])*.005;dif=np.diff(mid);d=(mid[-1]-mid[0])*(-1 if s[g[i]] else 1);travel=abs(dif).sum();gap=np.diff(z['t'][lo:k+1]);assert np.allclose(x[off:off+3],[d,(gap.max() if len(gap) else 0)*.001,d/travel if travel else 0],atol=3e-4)
   prefix+=1
 for file in sorted(T.glob(f'trace_*_2026-{m:02}-*.npz')):
  a=np.load(file);o=a['o'];g=a['i'];ff=f[g];jj=o[:,1];rt=o[:,3];rq=o[:,2];lat=int(file.stem.rsplit('_',1)[1]);delay=R.delay_vector(q,ff,s[g],lat);expected=np.maximum(np.searchsorted(ts,rt+delay,'left'),np.where(rq>=0,rq+1,np.searchsorted(ts,rt,'right')));assert (jj<n).all() and np.array_equal(jj,expected);assert np.array_equal(o[:,5],np.where(s[g],q['b'][ff]-q['a'][jj]-2,q['b'][jj]-q['a'][ff]-2));tracecount+=len(g)
 if m>=4:
  # verify independent retained model vectors, including the zero-eligible September cohort using previous data
  a=load(m);X=a['x'] if len(a['x']) else load(m-1)['x'];X=np.ascontiguousarray(X[np.linspace(0,len(X)-1,128,dtype=int)]); 
  for name,prefixname in [(f'model_{m:02}.npz',f'm{m:02}'),(f'pool_{m:02}.npz',f'pool{m:02}')]:
   b=dict(np.load(D/name));S.configure_cliff(b['nodes'].ctypes.data,b['roots'].ctypes.data,b['ends'].ctypes.data,1,0)
   for k in range(3):
    model=lgb.Booster(model_file=str(D/f'{prefixname}_head{k}.txt'));v0=model.predict(X,num_threads=3);v1=np.array([S.test_score(k,x.ctypes.data) for x in X]);assert np.max(abs(v0-v1))<1e-9;pooled+=len(X)
 print('VERIFIED',m,flush=True)
rows=[dict(check='dense_close_label_first_eligible_quote',count=count,result='PASS'),dict(check='independent_truncated_prefix_feature_values',count=prefix,result='PASS'),dict(check='retained_execution_receipts',count=tracecount,result='PASS'),dict(check='independent_serialized_model_score_parity',count=pooled,result='PASS')];R.N.save_csv(D/'verification.csv',pd.DataFrame(rows));print(pd.DataFrame(rows).to_string(index=False))
