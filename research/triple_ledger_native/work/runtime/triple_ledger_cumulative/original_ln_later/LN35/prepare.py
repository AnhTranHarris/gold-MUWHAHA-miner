import pathlib as pl, zipfile, numpy as np,pandas as pd,json,hashlib,sys
P=pl.Path(__file__).parent; ROOT=P.parent; W=pl.Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/ln35')
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]); parts=sorted(W.glob('*part*.bin')); assert len(parts)==10
months={};stats={};pins={}
for zfile in sorted(ROOT.glob('R9_*OUTCOME*.zip')):
 with zipfile.ZipFile(zfile) as z:
  for member in z.namelist():
   if member.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv'):
    d=pd.read_csv(z.open(member));m=int(pd.to_datetime(d.entry_time_msc.iloc[len(d)//2],unit='ms').month);months[m]=d
assert set(months)==set(range(1,10))
bounds=np.array([pd.Timestamp(f'2026-{m:02}-01').value//1000000 for m in range(1,10)]+[pd.Timestamp('2026-10-01').value//1000000]); last=-1;n=0
for m in months:(W/f'month{m:02}.bin').write_bytes(b'')
for p in parts:
 a=np.memmap(p,dtype=Q,mode='r');assert a[0]['t']>=last;last=int(a[-1]['t']);n+=len(a);ix=np.searchsorted(a['t'],bounds)
 for m in range(1,10):
  if ix[m]>ix[m-1]:
   with open(W/f'month{m:02}.bin','ab') as f:a[ix[m-1]:ix[m]].tofile(f)
for m,d in sorted(months.items()):
 a=np.memmap(W/f'month{m:02}.bin',dtype=Q,mode='r');d=d.sort_values(['entry_time_msc','entry_quote_ordinal','original_row']);stats[m]={'quotes':len(a),'ledger':len(d)}
 for mode in ['entry','exit']:
  ix=d[mode+'_quote_ordinal'].to_numpy('i8')-1; assert (ix>=0).all() and (ix<len(a)).all();match=(a['t'][ix]==d[mode+'_time_msc'].to_numpy('i8'))&(a['b'][ix]==np.rint(100*d[mode+'_bid_usd']).astype('i4'))&(a['a'][ix]==np.rint(100*d[mode+'_ask_usd']).astype('i4'));stats[m][mode+'_exact']=int(match.sum());assert match.all()
 d[['original_row','entry_time_msc','side','leg']].to_csv(W/f'ref{m:02}.csv',index=False)
 print(m,stats[m],flush=True)
for pattern in ['LN34/*.zip','LN33_FIXED_ENTRY/*.zip']:
 for p in ROOT.glob(pattern):
  with zipfile.ZipFile(p) as z:
   manifest=json.loads(z.read('MANIFEST.json'));assert all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in manifest.items());pins[p.name]={'members':len(manifest),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
(P/'source_qa.json').write_text(json.dumps(dict(total=n,months=stats,parents=pins),indent=2))
