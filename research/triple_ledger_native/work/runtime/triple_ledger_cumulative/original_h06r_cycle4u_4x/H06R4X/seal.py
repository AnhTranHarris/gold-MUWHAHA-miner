from pathlib import Path
import pandas as pd,numpy as np,hashlib,json,zipfile
B=Path('/mnt/data');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
T=B/'H06R4T';U=B/'H06R4U';X=B/'H06R4X'
for d in [T,U,X]:
 for m in range(1,10):
  a=json.loads((d/f'complete_{m}.json').read_text());
  if d==T:assert sha(d/f'trace_{m}.npz')==a['trace_sha']
  else:
   for p,v in a.items():assert sha(d/p)==v,(d,p)
 if d==T:
  t=pd.DataFrame([json.loads((d/f'complete_{m}.json').read_text()) for m in range(1,10)]);t.to_csv(d/'trace_receipt.csv',index=False);print('trace',t.sum(numeric_only=True).to_dict())
 else:
  for name in (['score','qa','cal'] if d==U else ['score','qa','equity']):
   aa=[]
   for m in range(1,10):
    try:aa.append(pd.read_csv(d/f'{name}_{m}.csv'))
    except pd.errors.EmptyDataError:pass
   a=pd.concat(aa,ignore_index=True);a.to_csv(d/f'{name}_all.csv',index=False)
   if name=='score':
    if d==U:a=a[a.month>1]
    a.groupby(['config','policy','lat'],as_index=False).sum(numeric_only=True).drop(columns='month').to_csv(d/'summary.csv',index=False)
   if name=='equity':
    a.groupby(['config','policy']).agg(days=('day','count'),censored=('censored','sum'),entries=('entries','sum'),unknown=('unknown','sum'),prefix=('prefix_entries','sum'),closed=('prefix_closed','sum'),breach60=('prefix_breach60','sum'),breach300=('prefix_breach300','sum'),worst_prefix=('prefix_min','min'),worst_dd=('prefix_dd','max'),subset_worst=('known_subset_min','min'),subset_dd=('known_subset_dd','max')).reset_index().to_csv(d/'equity_summary.csv',index=False)
# preserve exact parents and source archive pins, not their bytes
pins={p.name:sha(p) for pat in ['HybridGate_ENTRY_FREEZE_V21*.zip','HybridGate_H06R_CYCLE4P_4S*.zip','HybridGate_H06R_CYCLE4C*.zip','HybridGate_H06R_CYCLE3*.zip','HybridGate_H06R_CYCLE4F*.zip','R9_JAN_COINEXX*.zip','R9_FEB_SEP_COINEXX*.zip'] for p in B.glob(pat)}
for v in [11,12]:
 p=next(Path('/tmp/h06_work/4p').glob(f'AOVL30_v{v}_*.zip'));pins[p.name]=sha(p)
(T/'dependencies.json').write_text(json.dumps(pins,indent=2));(U/'dependencies.json').write_text(json.dumps(pins,indent=2))
for name,dirs in [('HybridGate_H06R_CYCLE4T_R61_EXACT_SELECTED_TRACE_20261128.zip',[T]),('HybridGate_H06R_CYCLE4U_4X_ADAPTIVE_ECONOMIC_CONTRACTS_20261128.zip',[U,X])]:
 files=[p for d in dirs for p in sorted(d.iterdir()) if p.is_file() and p.suffix!='.so'];manifest=''.join(f'{sha(p)}  {p.relative_to(B)}\n' for p in files);out=B/name
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in files:z.write(p,str(p.relative_to(B)))
  z.writestr('SHA256SUMS',manifest)
 with zipfile.ZipFile(out) as z:
  assert z.testzip() is None
  for line in manifest.splitlines():
   s,p=line.split('  ');assert hashlib.sha256(z.read(p)).hexdigest()==s
 print(name,out.stat().st_size,sha(out),len(files),flush=True)
