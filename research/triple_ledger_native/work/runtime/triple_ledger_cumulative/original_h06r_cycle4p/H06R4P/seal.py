import pathlib,hashlib,json,zipfile,pandas as pd,glob,os
B=pathlib.Path('/mnt/data');T=pathlib.Path('/tmp/h06_work/4p');sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
D=B/'H06R4P';p=pd.DataFrame([json.loads((D/f'complete_{m}.json').read_text()) for m in range(1,10)])
for m,r in p.set_index('month').iterrows():assert sha(D/f'trace_{m}.npz')==r.trace_sha
p.to_csv(D/'trace_receipt.csv',index=False)
# exact source dependencies, hashes verified against freeze
freeze=T.parent/'HybridGate_ENTRY_FREEZE_V21_20261128';pins={pathlib.Path(n).name:k for k,n in [s.split() for s in (freeze/'SOURCE_ARCHIVES.sha256').read_text().splitlines()]};dep={}
for f in T.glob('AOVL30_v*.zip'):
 assert sha(f)==pins[f.name];dep[f.name]=pins[f.name]
for k in ['R9_JAN_COINEXX_HYPOTHETICAL','R9_FEB_SEP_COINEXX']:
 f=next(B.glob(k+'*.zip'));assert sha(f)==pins[f.name];dep[f.name]=pins[f.name]
for k in ['HybridGate_ENTRY_FREEZE_V21','HybridGate_H06R_CYCLE4C','HybridGate_H06R_CYCLE4N','HybridGate_H06R_CYCLE4O']:
 f=next(B.glob(k+'*.zip'));dep[f.name]=sha(f)
(D/'dependencies.json').write_text(json.dumps(dep,indent=2))
for stage,groups in [('Q',['atlas','qa']),('R',['score','cal','qa','forecast']),('S',['score','qa'])]:
 d=B/f'H06R4{stage}';
 for m in range(1,10):
  for n,k in json.loads((d/f'complete_{m}.json').read_text()).items():assert sha(d/n)==k
 for n in groups:
  a=pd.concat([pd.read_csv(d/f'{n}_{m}.csv') for m in range(1,10) if (d/f'{n}_{m}.csv').stat().st_size>1]);a.to_csv(d/f'{n}_all.csv',index=False)
  if n=='score':
   # separate January warmup from evaluation in R; full S includes January reference.
   x=a[a.month>1] if stage=='R' else a
   x.groupby(['config','policy','lat'],as_index=False).sum(numeric_only=True).drop(columns='month').to_csv(d/'summary.csv',index=False)
  if n=='forecast':
   x=a.groupby(['config','model'],as_index=False)[['n','brier_sum']].sum();x['brier']=x.brier_sum/x.n;x.to_csv(d/'forecast_summary.csv',index=False)
  if n=='atlas':
   x=a.groupby(['config','entry_class','group','age_ms','barrier_cents','lat','event'],as_index=False)[['n','cash_cents','elapsed_ms','maintained']].sum();x.to_csv(d/'cohort_summary.csv',index=False)
# create single compact package preserving all four independent stages
out=B/'HybridGate_H06R_CYCLE4P_4S_EXACT_TRACE_COMPETING_EXECUTION_20261128.zip';files=[]
for stage in 'PQRS':
 d=B/f'H06R4{stage}';files+=sorted(p for p in d.iterdir() if p.is_file() and p.name not in ['SHA256SUMS'] and p.suffix!='.so')
manifest=''.join(f'{sha(p)}  {p.relative_to(B)}\n' for p in files)
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in files:z.write(p,str(p.relative_to(B)))
 z.writestr('SHA256SUMS',manifest)
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 for line in manifest.splitlines():
  k,n=line.split('  ');assert hashlib.sha256(z.read(n)).hexdigest()==k
print(out.name,out.stat().st_size,sha(out),len(files))
