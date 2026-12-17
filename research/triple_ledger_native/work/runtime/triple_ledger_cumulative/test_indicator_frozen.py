"""Exact source-population and variant registry checks, no fitting."""
import hashlib,json,numpy as np
from pathlib import Path
W=Path(__file__).resolve().parent
z=np.load(W/'v16_archive_union_all_months.npz');rows=[]
for m in range(1,10):
 f=z[f'f{m}'];p=z[f'p{m}'];ms=z[f'mask{m}'];sel=p[:,0]>=0;assert np.array_equal(sel,((ms&1)!=0).any(1));sf=f[sel];ss=p[sel,0];assert np.all(np.diff(sf)>0) and np.isin(ss,[0,1]).all();assert ((ms[sel,ss]&1)!=0).all();rows.append(dict(month=m,source_fills=len(sf),source_fill_sha256=hashlib.sha256(sf.tobytes()).hexdigest()))
assert sum(a['source_fills'] for a in rows)==398167
v=np.load(W/'indicator_variants.npy');counts=[]
for i,w in enumerate([320,416,360,112]):
 cover=np.zeros(w,'i4')
 for b,k,o,n,h in v[v[:,0]==i]:cover[o:o+n]+=1
 assert (cover==1).all();counts.append(int((v[:,0]==i).sum()))
res=dict(status='PASS',source_population=398167,source_months=rows,variant_counts_by_bank=counts,registry_count=len(v),kind_names=['original rolling return/range/variation','elapsed-time EMA/DEMA','DEMA MACD difference/histogram/change','directional balance','quote/inverse-spread/time weighted equilibrium','MACD-efficiency interaction','developing candle','completed/live ATR','prior-close displacement','Fibonacci geometry','adaptive grid','adaptive lattice','spread/time context','adaptive event filter','developing band/EMA/range','adjacent filter velocity contrast','LN04_R1 geometry subset']);(W/'indicator_registry_receipt.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
