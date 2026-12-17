import pathlib,sys,importlib.util,numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent
spec=importlib.util.spec_from_file_location('u4',D/'run.py');u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u);h=u.h
rows=[]
for m in range(1,10):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');z=np.load(u.W/f'primary_{m}.npz');r=np.load(D/f'decisions_{m}.npz');rr=r['R99 broad_memory_combined'] if m>1 else r['R99 broad_reference'];cash,known,_=h.grade(q,gap,z['f'],z['s'],rr);assert np.array_equal(r['R99 broad_indices'],z['ix']);t=z['t'];dt=z['dt'];s=z['s'];oracle=z['oracle'];mem=z['mem'];count=0
 for i in np.linspace(0,len(t)-1,100,dtype=int):
  vals=[]
  for w in [120000,1800000]:
   ok=(t+32000<dt[i])&(t+32000>=dt[i]-w)&(s==s[i])&known;v=cash[ok];o=oracle[ok];cor=(o>0)&(o>v);n=len(v);c=int(cor.sum());vals.extend([np.log1p(n)/8,np.tanh(v.sum()/max(n,1)/100),c/max(n,1),np.tanh((o[cor]-v[cor]).sum()/max(c,1)/100)])
  np.testing.assert_allclose(mem[i],vals,rtol=1e-6,atol=1e-7);count+=8
 rows.append(dict(month=m,checks=count,paths=len(t),actual_known=int(known.sum()),superior_positive=int((known&(oracle>0)&(oracle>cash)).sum())))
pd.DataFrame(rows).to_csv(D/'memory_qa.csv',index=False);print(rows)
