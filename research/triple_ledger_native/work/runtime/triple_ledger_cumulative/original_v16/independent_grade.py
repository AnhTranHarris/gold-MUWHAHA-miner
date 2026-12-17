import numpy as np,pandas as pd,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl16');d=pd.read_csv(O/'verified_monthly.csv');receipt=[]
for (m,mode),group in d.groupby(['month','schedule']):
 y=np.fromfile(T/f'y{m}.bin','i4').reshape(-1,5)
 with np.load(T/f'input{m}.npz') as src:
  f=src['f'];dt=src['dt'];t=src['t']
 for kind in ('decisions','policy_decisions'):
  with np.load(O/f'{kind}_{mode}_{m}.npz') as z:
   assert np.array_equal(z['f'],f)
   for name in z.files:
    if not name.endswith('_chosen'):continue
    model=name[:-7];take=np.unpackbits(z[name],count=len(y)).astype(bool);sell=np.unpackbits(z[model+'_sell'],count=len(y)).astype(bool);assert not (sell&~take).any();i=np.nonzero(take)[0];side=sell[i].astype(int);ok=y[i,0].astype(bool);q=y[i,1+side].astype('i8');positive=ok&(q>0);negative=ok&(q<0);zero=ok&(q==0);r=group[group.model==model].iloc[0];expected={'trades':len(i),'wins':positive.sum(),'strict':ok.sum(),'unknown':(~ok).sum(),'losses':negative.sum(),'be':zero.sum(),'net_cents':q[ok].sum(),'gross_profit':q[positive].sum(),'gross_loss':q[negative].sum(),'wins20':(ok&(q>20)).sum()}
    for s,n in [(0,'buy'),(1,'sell')]:
     e=side==s;expected.update({n+'_trades':e.sum(),n+'_wins':(e&positive).sum(),n+'_net':q[e&ok].sum()})
    assert all(int(r[k])==int(v) for k,v in expected.items()),(m,mode,model)
    # Independent active-position queue; every entry consumes a 30s reservation, never future oracle release.
    active=[]
    for j in i:
     active=[end for end in active if end>=dt[j]];assert len(active)<3 and t[j]-dt[j]<=2000;active.append(t[j]+30000)
    assert len(np.unique(f[i]))==len(i);receipt.append(dict(month=m,schedule=mode,model=model,metrics=len(expected),trades=len(i)))
pd.DataFrame(receipt).to_csv(O/'independent_grade_receipt.csv',index=False);print('independent',len(receipt),'scorecards',sum(r['metrics'] for r in receipt),'metric matches')
