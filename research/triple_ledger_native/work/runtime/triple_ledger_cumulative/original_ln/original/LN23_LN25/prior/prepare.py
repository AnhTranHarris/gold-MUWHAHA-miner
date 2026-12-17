import os,zipfile,pathlib,pandas as pd,numpy as np,hashlib,json
P=pathlib.Path(__file__).parent;root=pathlib.Path(os.environ.get('LEDGER_DATA','/mnt/data'));pins=json.loads((P/'source_pins.json').read_text());months=set()
for name,sha in pins.items():
 h=hashlib.sha256()
 with open(root/name,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 if h.hexdigest()!=sha:raise ValueError('source hash mismatch '+name)
 if not name.endswith('.zip'):continue
 with zipfile.ZipFile(root/name) as z:
  for member in z.namelist():
   if not member.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv'):continue
   d=pd.read_csv(z.open(member));m=int(pd.to_datetime(d.entry_time_msc.iloc[len(d)//2],unit='ms').month);assert m not in months;months.add(m);d=d.sort_values(['entry_time_msc','entry_quote_ordinal','original_row']);side=np.where(d.side=='BUY',1,-1);a=np.c_[d.original_row,d.entry_quote_ordinal,d.entry_time_msc,d.exit_time_msc,side].astype('i8');np.savetxt(P/f'target_{m:02}.txt',a,fmt='%d');
   print(m,len(a))
assert months==set(range(1,10))
