from fit import *
import glob
rng=np.random.default_rng(8371);rows=[];execrows=[]
for m in (3,4,5,6):
 q=qload(m);t=q['t'];a=np.load(E/f'target{m:02}.npz');v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];z=np.load(T/f'label{m:02}.npz');g=np.load(T/f'pred{m:02}.npz')['pred'];ix=rng.choice(len(a['j']),128,replace=False);j=a['j'][ix];ids=a['i'][ix];p=np.empty((len(ix),16),'f4');L.pressure(q.ctypes.data,s.ctypes.data,np.ascontiguousarray(ids).ctypes.data,np.ascontiguousarray(j).ctypes.data,len(ix),p.ctypes.data);np.testing.assert_array_equal(p,z['extra'][ix]);
 for h,ii in enumerate(ix):
  i=ids[h];o=j[h];st=f[i];vv=lambda ord:(q['b'][st]-q['a'][ord]-2 if s[i] else q['b'][ord]-q['a'][st]-2);base=vv(o)
  # Direct numpy label reference on each horizon, independent of native label loops.
  for k,H in enumerate([3000,7000,30000]):
   lim=min(int(t[st])+29999,int(t[o])+H);end=int(np.searchsorted(t,lim,side='right'));jj=np.arange(o+1,end);gap=np.flatnonzero(np.diff(t[o:end+1])>2000);firstgap=o+1+gap[0] if len(gap) else len(q);jj=jj[jj<firstgap];values=vv(jj);r=np.flatnonzero(values>=0);recovered=len(r)>0
   if recovered:values=values[:r[0]+1]
   low=min(base,values.min(initial=base));known=recovered or (end<len(q) and firstgap>end)
   expected=np.r_[base-low>=np.array([25,50,100,200]),recovered].astype('u1');np.testing.assert_array_equal(z['y'][ii,k*5:k*5+5],expected);assert bool(z['valid'][ii,k])==bool(known and a['valid'][ii]),(m,ii,k)
  # pressure reference with explicit truncated observed quote windows, never using q[o+1:].
  expected=[]
  for W in (250,1000,3000,7000):
   l=int(np.searchsorted(t[:o+1],t[o]-W,'left'));gg=np.flatnonzero(np.diff(t[l:o+1])>2000);l=l+gg[-1]+1 if len(gg) else l;mid=q['a'][l:o+1]+q['b'][l:o+1];d=np.diff(mid)*(-1 if s[i] else 1);expected.extend([((d>0).sum()-(d<0).sum())/max(1,(d!=0).sum()),((-1 if s[i] else 1)*(mid[-1]-mid[0]))/max(1,np.abs(d).sum()),(mid.max()-mid.min())*.005,((q['a'][o]-q['b'][o])-(q['a'][l]-q['b'][l]))*.01])
  np.testing.assert_allclose(p[h],expected,atol=2e-6,rtol=1e-6)
 x=a['x'][ix];geo=geometry(m)[ix]
 np.testing.assert_allclose(np.load(D/f'grid_{m:02}.npy')[key(x)],g[ix,0],atol=1e-6)
 for k in (1,2,3):
  X=x if k==1 else np.column_stack((x,geo)) if k==2 else np.column_stack((x,geo,p));model=lgb.Booster(model_file=str(D/f'tree_{m:02}_{k}.txt'));leaves=model.predict(X,pred_leaf=True,num_threads=3);tab=np.load(D/f'leaf_{m:02}_{k}.npz');pred=sum(tab[str(r)][leaves[:,r]] for r in range(leaves.shape[1]))/leaves.shape[1];np.testing.assert_allclose(pred,g[ix,k],atol=1e-6)
 rows.append(dict(month=m,anchors=len(ix),label_horizons=len(ix)*3,pressure_prefix_checks=len(ix),serialized_risk_predictions=len(ix)*4,pass_status='PASS'))
 if m<9 and t[-1]-t[f[-1]]<31000:q=np.concatenate([q,qload(m+1)[:1]]);t=q['t']
 for path in sorted(D.glob(f'diff_{m:02}_*.npz')):
  k=path.stem;lat=int(k.rsplit('_',1)[-1]);u=np.load(path);ii=u['i'];o=u['o'];assert len(ii)==len(o);ff=f[ii];ss=s[ii];a0=o[:,14].astype(bool);e=o[a0,1];req=o[a0,3];ordr=o[a0,2];expected=np.maximum(np.searchsorted(t,req+lat,'left'),np.where(ordr>=0,ordr+1,np.searchsorted(t,req,'right')));assert np.array_equal(expected,e);assert np.array_equal(o[a0,5],np.where(ss[a0],q['b'][ff[a0]]-q['a'][e]-2,q['b'][e]-q['a'][ff[a0]]-2));execrows.append(dict(month=m,scenario=k,changed=len(ii),verified_fills=len(e),pass_status='PASS'))
 print('QC',m,rows[-1],flush=True)
pd.DataFrame(rows).to_csv(D/'verification.csv',index=False);pd.DataFrame(execrows).to_csv(D/'execution_verification.csv',index=False)
