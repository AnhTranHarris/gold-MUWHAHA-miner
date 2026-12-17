"""Independent prefix-invariance and first-eligible-execution checks."""
from precompute import *
import pandas as pd,hashlib
rng=np.random.default_rng(20261129);rows=[]
for m in range(1,10):
 q,g,f,s,r,timer,covered=load(m);n=len(q);z=dict(np.load(CACHE/f'scores{m:02}.npz'));n7=n9=0;maxerr=0.
 if m>1:
  pre=A.prefix(q);mod=dict(np.load(A.D/f'model_{m}.npz'));pm=dict(np.load(A.D/f'persist_model_{m}.npz'));m9=dict(np.load(M.D/f'model_{m}.npz'))
  # Include committed and uncommitted anchors, not just successful trades.
  chosen=np.flatnonzero((z['ch7']>0).any(1));nonchosen=np.flatnonzero(~(z['ch7']>0).any(1));sample=np.r_[rng.choice(chosen,min(20,len(chosen)),False),rng.choice(nonchosen,min(20,len(nonchosen)),False)]
  for h in sample:
   i=np.searchsorted(z['off7'],h,'right')-1;j=int(z['j7'][h]);ff=f[i:i+1];ss=s[i:i+1];jj=np.array([j],'i4');x0=A.P.H.extract(q,ff,ss,False);x1=A.P.H.extract(q[:j+1],ff,ss,False);a=x0['x'][x0['o']==j-ff[0]];b=x1['x'][x1['o']==j-ff[0]];assert len(a)==len(b)==1;np.testing.assert_array_equal(a,b);p0=predict7(q,pre,a,ss,ff,jj,mod,pm);p1=predict7(q[:j+1],tuple(v[:j+1] for v in pre),b,ss,ff,jj,mod,pm);assert np.array_equal(p0,p1) and np.array_equal(p0[0],z['ch7'][h]);n7+=1
  for h in rng.choice(len(z['j9']),min(40,len(z['j9'])),False):
   i=np.searchsorted(z['off9'],h,'right')-1;j=int(z['j9'][h]);ff=f[i:i+1];ss=s[i:i+1];jj=np.array([j],'i4');x0=M.U.scan(q,pre,ff,ss,jj,jj);x1=M.U.scan(q[:j+1],tuple(v[:j+1] for v in pre),ff,ss,jj,jj);np.testing.assert_array_equal(x0['x'],x1['x']);p,a,t=M.predict(x1,m9['tc'],m9['co1'],m9['ac1'],m9['t1'],1);sc=a[:,:,0]-a[:,0:1,0]+.5*(a[:,:,2]-a[:,0:1,2])+.12*a[:,:,4]+.20*p[:,9:10]*np.maximum(0,t[:,0:1]-5)*(M.TARGET[None,:]>=500);err=float(np.max(np.abs(sc[0]-z['score9'][h])));maxerr=max(maxerr,err);np.testing.assert_allclose(sc[0],z['score9'][h],atol=2e-5,rtol=1e-5);np.testing.assert_allclose(a[0,:,0],z['pred9'][h],atol=2e-5,rtol=1e-5);n9+=1
 e=np.load(ROOT/f'execution_{m:02}.npz');assert np.array_equal(e['fill_ordinal'],f) and np.array_equal(e['correct_side'],s);assert np.array_equal(e['fill_ms'],q['t'][f]);nfill=0;nl=0;ng=0;maxage=0;maxlate=0
 if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:
  nxt=np.memmap(RAW/f'month{m+1:02}.bin',dtype=Q,mode='r');q=np.concatenate([q,nxt[:1]])
 for k in e.files:
  if k in ['fill_ordinal','correct_side','original_side','fill_ms','common','oracle_covered']:continue
  a=e[k];lat=int(k.rsplit('_',1)[1]);u=a[:,14]>0;x=a[u,1];rq=a[u,2];rt=a[u,3];ff=f[u];ss=s[u];exp=np.maximum(np.where(rq>=0,rq+1,np.searchsorted(q['t'],rt,'right')),np.searchsorted(q['t'],rt+lat,'left'));np.testing.assert_array_equal(x,exp);v=np.where(ss==0,q['b'][x]-q['a'][ff]-2,q['b'][ff]-q['a'][x]-2);np.testing.assert_array_equal(v,a[u,5]);ages=q['t'][x]-q['t'][ff];np.testing.assert_array_equal(ages>=30000,a[u,7].astype(bool));assert (a[:,13]<=3).all();nfill+=len(x);nl+=int(a[u,7].sum());ng+=int(a[u,6].sum());maxage=max(maxage,int(ages.max(initial=0)));maxlate=max(maxlate,int(ages[ages>=30000].max(initial=0)))
 rows.append(dict(month=m,quotes=n,entries=len(f),hft07_prefix_checks=n7,hft09_prefix_checks=n9,hft09_max_score_error=maxerr,first_executable_quote_checks=nfill,late_across_scenarios=nl,gap_across_scenarios=ng,max_hold_ms=maxage,max_late_hold_ms=maxlate));print(rows[-1],flush=True)
pd.DataFrame(rows).to_csv(ROOT/'independent_verification.csv',index=False)
