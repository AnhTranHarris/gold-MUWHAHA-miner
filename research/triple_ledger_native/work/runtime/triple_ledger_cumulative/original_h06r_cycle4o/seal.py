import pathlib,pandas as pd,hashlib,json,zipfile
B=pathlib.Path('/mnt/data');sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
parents=['HybridGate_ENTRY_FREEZE_V21_20261128.zip','R9_JAN_COINEXX_HYPOTHETICAL_OUTCOME_OVERLAY_V1_20261122.zip','R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip']
parents+= [p.name for p in B.glob('HybridGate_H06R_CYCLE4*.zip') if p.name.split('CYCLE4')[1][0] in 'CGHJKLM']
for t,tag in [('N','DYNAMIC_ENTRY_HYPOTHESIS'),('O','FULL_HYPOTHESIS_TRANSFER')]:
 d=B/f'H06R4{t}';checks=0
 for m in range(1,10):
  for n,v in json.loads((d/f'complete_{m}.json').read_text()).items():assert sha(d/n)==v,(t,n);checks+=1
 for n in ['score','atlas','qa']+(['cal'] if t=='N' else []):
  fs=[]
  for m in range(1,10):
   try:fs.append(pd.read_csv(d/f'{n}_{m}.csv'))
   except pd.errors.EmptyDataError:pass
  pd.concat(fs).to_csv(d/f'{n}_all.csv',index=False)
 s=pd.read_csv(d/'score_all.csv');s[s.month>1].drop(columns='month').groupby(['config','policy','lat'],as_index=False).sum(numeric_only=True).to_csv(d/'summary.csv',index=False)
 a=pd.read_csv(d/'atlas_all.csv');a.drop(columns='month').groupby(['config','age_ms','group','pressure','velocity'],as_index=False).sum(numeric_only=True).to_csv(d/'cohort_summary.csv',index=False)
 deps={n:sha(B/n) for n in parents};(d/'dependencies.json').write_text(json.dumps(deps,indent=2));files=sorted(p for p in d.iterdir() if p.is_file() and p.name!='SHA256SUMS' and p.suffix!='.so');(d/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in files));files.append(d/'SHA256SUMS')
 zpath=B/f'HybridGate_H06R_CYCLE4{t}_{tag}_20261128.zip'
 with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in files:z.write(p,p.name)
 with zipfile.ZipFile(zpath) as z:
  assert z.testzip() is None
  for l in z.read('SHA256SUMS').decode().splitlines():v,n=l.split('  ',1);assert hashlib.sha256(z.read(n)).hexdigest()==v
 print(zpath.name,zpath.stat().st_size,sha(zpath),'hashes',len(files)-1,'checkpoint',checks,flush=True);parents.append(zpath.name)
