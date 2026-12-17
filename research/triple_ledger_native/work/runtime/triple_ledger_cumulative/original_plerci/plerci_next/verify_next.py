"""Independent vectorized receipt and serialized-model reconstruction checks."""
from fit_next import *
import mixed as M
import hashlib
rows=[]
for m in range(2,10):
 q=S.qload(m);assert hashlib.file_digest((S.RAW/f'month{m:02}.bin').open('rb'),'sha256').hexdigest()==S.PIN[f'month{m:02}.bin'];v=np.load(S.V/f'execution_{m:02}.npz');f=v['fill_ordinal'];side=v['correct_side'];a=S.stressdata(m);A,_=S.wide(m,a);p=np.load(T/f'next{m:02}.npz');ix=np.random.default_rng(20261129+m).choice(len(A),64,replace=False);pred=np.zeros((len(ix),12),'f4');tab=np.load(D/f'm{m:02}_leaves.npz');
 for k in range(3):
  l=S.lgb.Booster(model_file=str(D/f'm{m:02}_partition{k}.txt')).predict(A[ix],pred_leaf=True,num_threads=2)
  for j in range(l.shape[1]):pred+=tab[f'{k}_{j}'][l[:,j]]/(3*l.shape[1])
 assert np.array_equal(pred,p['pred'][ix,0,48:]);
 if m<9 and q['t'][-1]-q['t'][f[-1]]<31000:q=np.concatenate([q,S.qload(m+1)[:1]])
 t=np.ascontiguousarray(q['t']);fixed=0;mix=0;parity=0
 def check(o,i,lat):
  u=o[:,14].astype(bool);ff=f[i[u]];ss=side[i[u]];r=o[u];j=r[:,1];rq=r[:,2];rt=r[:,3];dl=M.delay_vector(q,ff,ss,lat);threshold=np.where(rq<0,np.maximum(rt+1,rt+dl),rt+dl);expected=np.maximum(np.searchsorted(t,threshold,'left'),rq+1);assert np.array_equal(j,expected);assert np.array_equal(r[:,5],np.where(ss,q['b'][ff]-q['a'][j]-2,q['b'][j]-q['a'][ff]-2));assert np.array_equal(r[:,7],t[j]-t[ff]>=30000);return int(u.sum())
 for fn in sorted(T.glob(f'diff_{m:02}_*.npz')):
  d=np.load(fn);i=d['i'];o=d['o'];lat=int(fn.stem.rsplit('_',1)[1]);fixed+=check(o,i,lat);base=v[f'hft07_hft09_{lat}'];assert len(i)==len(np.unique(i));assert np.array_equal(o[:,:15],base[i]) if 'control_' in fn.name else True
  if 'control_' in fn.name:assert len(i)==0;parity+=len(base)
 for fn in sorted(T.glob(f'mixed_receipt_{m:02}_*.npz')):
  z=np.load(fn);o=z['o'];assert np.array_equal(z['delay'],M.delay_vector(q,f,side,-2));mix+=check(o,np.arange(len(f)),-2)
 rows.append(dict(month=m,new_serialized_values=len(ix)*12,verified_changed_fixed_fills=fixed,verified_mixed_fills=mix,fixed_control_parity=parity,events=len(A),status='PASS'));print(rows[-1],flush=True)
pd.DataFrame(rows).to_csv(D/'verification.csv',index=False)
