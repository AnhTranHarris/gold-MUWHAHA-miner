import pathlib,hashlib,json,zipfile,pandas as pd
B=pathlib.Path('/mnt/data');ds=[B/x for x in ['DDEI01B','DDEI02','DDEI03']];sha=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest();ct=0
for d in ds:
 for m in range(1,10):
  for n,v in json.loads((d/f'complete_{m}.json').read_text()).items():assert sha(d/n)==v,(d,n);ct+=1
 for k in (['atlas','qa'] if d==ds[0] else ['score','cal','forecast'] if d==ds[1] else ['score','qa','cohort']):
  parts=[]
  for m in range(1,10):
   try:parts.append(pd.read_csv(d/f'{k}_{m}.csv'))
   except pd.errors.EmptyDataError:pass
  z=pd.concat(parts,ignore_index=True);z.to_csv(d/f'{k}_all.csv',index=False)
  group={'atlas':['config','age','side','relation','state'],'score':['config','policy','lat'],'forecast':['config','model'],'cohort':['config','policy','relation']}.get(k)
  if group:
   if d==ds[1]:z=z[z.month>1]
   z.groupby(group,as_index=False).sum(numeric_only=True).drop(columns='month',errors='ignore').to_csv(d/f'{k}_summary.csv',index=False)
# exact existing parent archive identities, no new copies
parents=['HybridGate_DDEI01A_ENTRY_INTELLIGENCE_RECOVERY_20261128.zip','HybridGate_ENTRY_FREEZE_V21_20261128.zip','HybridGate_H06R_CYCLE4C_APEEG_FULL_HARVEST_STRESS_20261128.zip','HybridGate_H06R_CYCLE4P_4S_EXACT_TRACE_COMPETING_EXECUTION_20261128.zip','HybridGate_H06R_CYCLE4T_R61_EXACT_SELECTED_TRACE_20261128.zip','HybridGate_H06R_CYCLE4U_4X_ADAPTIVE_ECONOMIC_CONTRACTS_20261128.zip','R9_JAN_COINEXX_HYPOTHETICAL_OUTCOME_OVERLAY_V1_20261122.zip','R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip']
assert all((B/n).is_file() for n in parents);(ds[0]/'dependencies.json').write_text(json.dumps({n:sha(B/n) for n in parents},indent=2))
files=[p for d in ds for p in sorted(d.iterdir()) if p.is_file() and p.suffix in ['.cpp','.so','.py','.md','.csv','.json','.npz']];manifest=ds[0]/'SHA256SUMS';manifest.write_text(''.join(f'{sha(p)}  {p.relative_to(B)}\n' for p in files));out=B/'HybridGate_DDEI01B_03_DIRECTIONAL_LIFECYCLE_20261128.zip'
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in files+[manifest]:z.write(p,p.relative_to(B))
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 for line in z.read('DDEI01B/SHA256SUMS').decode().splitlines():v,n=line.split('  ');assert hashlib.sha256(z.read(n)).hexdigest()==v
print('monthly file checks',ct,'archive hashes',len(files),'bytes',out.stat().st_size,'sha',sha(out))
