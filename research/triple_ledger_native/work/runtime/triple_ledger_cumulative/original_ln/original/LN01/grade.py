import pathlib,pandas as pd,numpy as np,json
P=pathlib.Path(__file__).parent

def match(a,b):
 a=np.sort(a);b=np.sort(b);i=j=n=0
 while i<len(a) and j<len(b):
  if a[i]<b[j]-1000:i+=1
  elif a[i]>b[j]+1000:j+=1
  else:n+=1;i+=1;j+=1
 return n
rows=[];ports=[]
for m in range(1,10):
 t=np.loadtxt(P/f'target_{m:02}.txt',dtype='i8');a=pd.read_csv(P/f'trades_{m:02}.csv');q=a[a.kind=='P'];e=a[a.kind=='E'];x=a[a.kind.isin(['X','C'])];f=lambda q:sum(match(q.loc[q.side==d,'fill_ms'].to_numpy(),t[t[:,4]==d,2]) for d in (1,-1));p=pd.read_csv(P/f'port_{m:02}.csv',header=None,names=['capacity','opened','closed','blocked','wins','net_cents']);assert int(p.iloc[0].net_cents)==int(x.net_cents.sum());assert int(p.iloc[0].closed)==len(x)==len(e);assert (p.opened==p.closed).all();assert (p.opened+p.blocked==len(q)).all();p.insert(0,'month',m);ports.append(p)
 n=f(q);g=f(e);rows.append(dict(month=m,ledger=len(t),proposals=len(q),proposal_timing=match(q.fill_ms.to_numpy(),t[:,2]),proposal_joint=n,unmatched_proposals=len(q)-n,executed=len(e),executed_joint=g,net_cents=int(x.net_cents.sum())))
d=pd.DataFrame(rows);p=pd.concat(ports);d.to_csv(P/'evaluation.csv',index=False);p.to_csv(P/'portfolio_evaluation.csv',index=False);print(d.to_string(index=False));print(d.iloc[5:].sum(numeric_only=True).to_dict());print(d.sum(numeric_only=True).to_dict());print('capacity 1 parity 9/9');print(p[p.month>=6].groupby('capacity').sum(numeric_only=True).to_string());
