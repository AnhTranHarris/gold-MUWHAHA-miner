import csv,gzip,itertools,pandas as pd
from pathlib import Path
P=Path(__file__).resolve().parent;rows=[]
for f in sorted(P.parent.glob('GoldMuwahaha_R9_TickLog_REAL_TESTER_*_part*.csv.gz')):
 with gzip.open(f,'rt',newline='') as g:
  r=csv.DictReader(g);cols=r.fieldnames;ct=0;n={k:0 for k in ['last','tick_volume','volume_real']};flags=set();flag_trade=0
  for d in itertools.islice(r,10000):
   ct+=1
   for k in n:n[k]+=float(d[k])!=0
   fl=int(d['flags']);flags.add(fl);flag_trade+=bool(fl&(8|16|32|64))
  rows.append(dict(file=f.name,sampled=ct,nonzero_last=n['last'],nonzero_tick_volume=n['tick_volume'],nonzero_real_volume=n['volume_real'],trade_flag_samples=flag_trade,flags=';'.join(map(str,sorted(flags))),depth_fields=';'.join(k for k in cols if 'depth' in k.lower() or 'book' in k.lower())))
pd.DataFrame(rows).to_csv(P/'results/quote_field_sample.csv',index=False);print(pd.DataFrame(rows).to_string(index=False))
