import os,zipfile,pathlib,pandas as pd,numpy as np,hashlib,json
root=pathlib.Path(os.environ.get('LEDGER_DATA','/mnt/data')); out=pathlib.Path(__file__).parent
pins={}
for f in sorted(root.glob('*OUTCOME*.zip')):
 pins[f.name]=hashlib.sha256(f.read_bytes()).hexdigest()
 with zipfile.ZipFile(f) as z:
  for name in z.namelist():
   if not name.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv'):continue
   d=pd.read_csv(z.open(name)); m=int(pd.to_datetime(d.entry_time_msc.iloc[len(d)//2],unit='ms').month)
   d=d.sort_values(['entry_time_msc','entry_quote_ordinal','original_row']);a=np.c_[d.original_row,d.entry_quote_ordinal,d.entry_time_msc,d.exit_time_msc,np.where(d.side=='BUY',1,-1)]
   np.savetxt(out/f'target_{m:02}.txt',a,fmt='%d');print(m,len(d))
(out/'source_pins.json').write_text(json.dumps(pins,indent=2))
