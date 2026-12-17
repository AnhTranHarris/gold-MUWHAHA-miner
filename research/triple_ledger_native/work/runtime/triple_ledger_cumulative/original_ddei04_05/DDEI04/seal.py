import pathlib,hashlib,json,zipfile,pandas as pd
B=pathlib.Path('/mnt/data');ds=[B/'DDEI04',B/'DDEI05'];sha=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest();ct=0
for d in ds:
 for m in range(1 if d==ds[0] else 2,10):
  for n,v in json.loads((d/f'complete_{m}.json').read_text()).items():assert sha(d/n)==v,(d,n);ct+=1
 for k in ['score','forecast','qa']+(['cal'] if d==ds[0] else ['atlas']):
  parts=[]
  for m in range(1 if d==ds[0] else 2,10):
   try:parts.append(pd.read_csv(d/f'{k}_{m}.csv'))
   except pd.errors.EmptyDataError:pass
  z=pd.concat(parts,ignore_index=True);z.to_csv(d/f'{k}_all.csv',index=False)
  group={'score':['config','policy','lat'],'forecast':['config','mode'],'atlas':['config','age','side','role','relation','geometry','near']}.get(k)
  if group:
   z=z[z.month>1].groupby(group,as_index=False).sum(numeric_only=True).drop(columns='month',errors='ignore');z.to_csv(d/f'{k}_summary.csv',index=False)
parents=json.loads((B/'DDEI01B/dependencies.json').read_text());assert all(sha(B/n)==v for n,v in parents.items());parents['HybridGate_DDEI01B_03_DIRECTIONAL_LIFECYCLE_20261128.zip']=sha(B/'HybridGate_DDEI01B_03_DIRECTIONAL_LIFECYCLE_20261128.zip');orig={}
for name,p in [('V16_scan.cpp',pathlib.Path('/tmp/h06_work/4p/AOVL30_v16/scan.cpp')),('R61_trace.cpp',B/'H06R4T/trace.cpp'),('DDEI01B_run.py',B/'DDEI01B/run.py'),('H06R4U_run.py',B/'H06R4U/run.py')]:orig[name]=sha(p)
(ds[0]/'dependencies.json').write_text(json.dumps({'archives':parents,'source_fingerprints':orig},indent=2))
files=[p for d in ds for p in sorted(d.iterdir()) if p.is_file() and p.suffix in ['.cpp','.py','.md','.csv','.json','.npz']];manifest=ds[0]/'SHA256SUMS';manifest.write_text(''.join(f'{sha(p)}  {p.relative_to(B)}\n' for p in files));out=B/'HybridGate_DDEI04_05_ORIGINAL_FEATURE_ADVANCED_GEOMETRY_20261128.zip'
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in files+[manifest]:z.write(p,p.relative_to(B))
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 for line in z.read('DDEI04/SHA256SUMS').decode().splitlines():v,n=line.split('  ');assert hashlib.sha256(z.read(n)).hexdigest()==v
print('monthly file checks',ct,'archive hashes',len(files),'bytes',out.stat().st_size,'sha',sha(out))
