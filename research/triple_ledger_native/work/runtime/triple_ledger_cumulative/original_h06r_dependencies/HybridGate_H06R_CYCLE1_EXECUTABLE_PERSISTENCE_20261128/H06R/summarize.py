import pathlib,pandas as pd,numpy as np,json,hashlib
D=pathlib.Path(__file__).resolve().parent
for stem in ['month','atlas','prob','qa','cal','fit']:
 a=[pd.read_csv(p) for p in sorted(D.glob(f'{stem}_[1-9].csv'))];a=[x for x in a if not x.empty]
 if a:pd.concat(a,ignore_index=True).to_csv(D/f'{stem}_all.csv',index=False)
for m in range(1,10):
 p=D/f'completed_{m}.json';a=json.loads(p.read_text());assert all(hashlib.file_digest(open(D/n,'rb'),'sha256').hexdigest()==h for n,h in a['files'].items())
a=pd.read_csv(D/'month_all.csv');cols=[x for x in a.columns if x not in ['month','config','policy','side','latency_ms']];b=a.groupby(['config','policy','side','latency_ms'])[cols].sum().reset_index();b.to_csv(D/'summary.csv',index=False)
print(b.query('side==-1 and latency_ms==0')[['config','policy','n','known','net_cents','delta_cents','changed']].to_string(index=False))
