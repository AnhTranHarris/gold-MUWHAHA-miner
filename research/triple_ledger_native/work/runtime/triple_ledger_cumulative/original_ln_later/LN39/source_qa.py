import hashlib,json,zipfile
from pathlib import Path
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent;ROOT=P.parent;R=P/'results';Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);result=[]
for path in sorted(ROOT.glob('R9_*OUTCOME*.zip')):
 with zipfile.ZipFile(path) as z:
  for n in z.namelist():
   if not n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv'):continue
   d=pd.read_csv(z.open(n));m=pd.to_datetime(d.entry_time_msc.iloc[len(d)//2],unit='ms').month;q=np.memmap(f'/tmp/ln35/month{m:02}.bin',Q,'r');r=pd.read_csv(f'/tmp/ln35/ref{m:02}.csv');cols=list(r.columns);assert r.sort_values(cols).reset_index(drop=True).equals(d[cols].sort_values(cols).reset_index(drop=True)),m
   for label in ['entry','exit']:
    i=d[label+'_quote_ordinal'].to_numpy('i8')-1;assert (i>=0).all() and (i<len(q)).all();assert np.array_equal(q['t'][i],d[label+'_time_msc']);assert np.array_equal(q['b'][i],np.rint(d[label+'_bid_usd']*100));assert np.array_equal(q['a'][i],np.rint(d[label+'_ask_usd']*100))
   result.append(dict(month=int(m),entries=len(d),exits=len(d),cached_ref_verified=True))
assert sum(x['entries'] for x in result)==272352 and len(result)==9
(R/'source_qa.json').write_text(json.dumps(result,indent=2));print(result,flush=True)
