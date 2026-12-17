import pathlib as pl, glob, zipfile, numpy as np,pandas as pd,json,hashlib
P=pl.Path(__file__).parent;ROOT=P.parent
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]); parts=sorted(P.glob('*part*.bin'));assert len(parts)==10
months={};stats={}; hashes={}
for zfile in sorted(ROOT.glob('R9_*OUTCOME*.zip')):
 with zipfile.ZipFile(zfile) as z:
  for member in z.namelist():
   if member.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv'):
    d=pd.read_csv(z.open(member));m=int(pd.to_datetime(d.entry_time_msc.iloc[len(d)//2],unit='ms').month);months[m]=d
assert set(months)==set(range(1,10))
bounds=np.array([pd.Timestamp(f'2026-{m:02}-01').value//1000000 for m in range(1,10)]+[pd.Timestamp('2026-10-01').value//1000000]); last=-1; n=0
for m in months:
 with open(P/f'month{m:02}.bin','wb'):pass
for p in parts:
 a=np.memmap(p,dtype=Q,mode='r'); assert a[0]['t']>=last;last=int(a[-1]['t']);n+=len(a)
 ix=np.searchsorted(a['t'],bounds)
 for m in range(1,10):
  if ix[m]>ix[m-1]:
   with open(P/f'month{m:02}.bin','ab') as f:a[ix[m-1]:ix[m]].tofile(f)
for m,d in sorted(months.items()):
 a=np.memmap(P/f'month{m:02}.bin',dtype=Q,mode='r'); d=d.sort_values(['entry_time_msc','entry_quote_ordinal','original_row']);stats[m]={'quotes':len(a),'ledger':len(d)}
 for mode in ['entry','exit']:
  ords=d[mode+'_quote_ordinal'].to_numpy('i8')-1;t=d[mode+'_time_msc'].to_numpy('i8');b=np.rint(100*d[mode+'_bid_usd']).astype('i4');ask=np.rint(100*d[mode+'_ask_usd']).astype('i4');ok=(ords>=0)&(ords<len(a));i=np.clip(ords,0,len(a)-1);match=ok&(a['t'][i]==t)&(a['b'][i]==b)&(a['a'][i]==ask)
  # Time-and-price matching independent of ordinal; inspect ties within timestamp.
  ix=np.searchsorted(a['t'],t); hi=np.searchsorted(a['t'],t,side='right');matched=np.zeros(len(d),bool)
  for off in range(int((hi-ix).max())):
   k=np.minimum(ix+off,len(a)-1);matched|=(ix+off<hi)&(a['b'][k]==b)&(a['a'][k]==ask)
  stats[m][mode+'_ordinal_exact']=int(match.sum());stats[m][mode+'_time_price_exact']=int(matched.sum())
  stats[m][mode+'_ord_delta_median']=float(np.median(ix-ords))
 targets=np.c_[d.original_row,d.entry_quote_ordinal,d.entry_time_msc,d.exit_time_msc,np.where(d.side=='BUY',1,-1)].astype('i8');np.savetxt(P/f'target{m:02}.txt',targets,fmt='%d')
 print(m,stats[m],flush=True)
(P/'quote_alignment.json').write_text(json.dumps({'quotes_total':n,'stats':stats,'note':'REAL tester quote stream alternative; original gzip bytes not recovered.'},indent=2));print('total',n,flush=True)
