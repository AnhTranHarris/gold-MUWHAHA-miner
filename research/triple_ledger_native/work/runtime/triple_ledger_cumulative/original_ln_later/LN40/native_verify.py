import numpy as np,pandas as pd,pathlib as pl,json
P=pl.Path(__file__).resolve().parent;W=pl.Path('/tmp/ln40');R=P/'results';Y=np.dtype([('ord','<i8'),('t','<i8'),('s','<i4',(4,)),('out','<i4')]);result=[]
for m in range(1,10):
 x=np.fromfile(W/f'native{m:02}.bin',Y);vote=pd.read_csv(R/f'vote3_{m:02}.csv.gz');r={'month':m,'events':len(x)}
 for j,n in enumerate([36,37,38,39]):
  d=pd.read_csv(P.parent/f'LN{n}'/'results'/f'{"ordinal_confirmed" if n==36 else "native"}_{m:02}.csv.gz');a=x[x['s'][:,j]!=0];a=a[a['ord']+1<len(np.memmap(f'/tmp/ln35/month{m:02}.bin',dtype='V16',mode='r'))];assert np.array_equal(a['ord']+1,d.fill_quote_ordinal_zero_based) and np.array_equal(a['s'][:,j],d.side) and np.array_equal(a['t'],d.decision_time_msc),(m,n,len(a),len(d));r[f'LN{n}']=len(a)
 a=x[(x['out']!=0)&(x['ord']+1<len(np.memmap(f'/tmp/ln35/month{m:02}.bin',dtype='V16',mode='r')))];assert np.array_equal(a['ord']+1,vote.fill_quote_ordinal) and np.array_equal(a['out'],vote.side) and np.array_equal(a['t'],vote.decision_time_msc),(m,'voter');r['vote3']=len(a);result.append(r);print(r,flush=True)
(R/'native_verify.json').write_text(json.dumps(result,indent=2))
