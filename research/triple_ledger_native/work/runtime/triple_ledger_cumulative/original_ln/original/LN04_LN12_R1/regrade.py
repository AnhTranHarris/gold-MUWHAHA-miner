import pathlib as pl, json, pandas as pd, numpy as np
P=pl.Path(__file__).resolve().parent; O=P/'trained'; G=pd.read_csv(O/'grades.csv'); assert len(G)==10
models=['LN04_R1','LN12_R1']
def match(a,b,idx):
 i=j=0;found=[]
 while i<len(a) and j<len(b):
  d=int(a[i])-int(b[j])
  if d< -1000:i+=1
  elif d>1000:j+=1
  else:found.append(int(idx[j]));i+=1;j+=1
 return set(found)
summary=[];overlap=[]
for m in range(5,10):
 t=np.loadtxt(P/f'target{m:02}.txt',dtype='i8',ndmin=2);sets={}
 for name in models:
  p=pd.read_csv(O/f'{name}_proposals_{m:02}.csv.gz');assert (p.fill_time_msc>p.decision_time_msc).all();assert p.fill_time_msc.is_monotonic_increasing; assert p.side.isin([-1,1]).all();matched=set()
  for side in [-1,1]:
   s=t[:,4]==side;matched|=match(p.loc[p.side==side,'fill_time_msc'].to_numpy(),t[s,2],np.flatnonzero(s))
  timing=len(match(p.fill_time_msc.to_numpy(),t[:,2],np.arange(len(t))));r=G[(G.model==name)&(G.month==m)].iloc[0];assert len(matched)==r.joint and timing==r.timing and len(p)==r.proposals
  sets[name]=matched;summary.append(dict(model=name,month=m,reference=len(t),proposals=len(p),joint=len(matched),timing=timing,recall=len(matched)/len(t),precision=len(matched)/len(p),volume_ratio=len(p)/len(t)))
 a,b=[sets[x] for x in models];overlap.append(dict(month=m,reference=len(t),both=len(a&b),ln04_only=len(a-b),ln12_only=len(b-a),union=len(a|b)))
pd.DataFrame(summary).to_csv(O/'independent_regrade.csv',index=False);pd.DataFrame(overlap).to_csv(O/'two_model_overlap.csv',index=False)
print('independent grade PASS all 10 rows');print(pd.DataFrame(summary).query('month>=6').groupby('model')[['reference','proposals','joint','timing']].sum().to_string());print(pd.DataFrame(overlap).query('month>=6').sum().to_string())
