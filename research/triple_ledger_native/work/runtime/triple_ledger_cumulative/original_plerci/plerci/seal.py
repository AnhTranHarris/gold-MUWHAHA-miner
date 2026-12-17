from pathlib import Path
import zipfile,hashlib,csv,io
D=Path(__file__).resolve().parent;T=Path('/tmp/plerci');dst=D/'HybridGate_PLERCI_PROFIT_RELAPSE_CAPITAL_SHOCK_20261129.zip'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
rows=[];blobs={};manifest=[]
for p in sorted(T.glob('diff_*.npz')):
 h=sha(p);rows.append((p.name,h,'receipt_deltas/'+h+'.npz'));blobs.setdefault(h,p)
with (D/'receipt_index.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['scenario','sha256','archive_path']);w.writerows(rows)
with zipfile.ZipFile(dst,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
 for p in sorted(D.iterdir()):
  if p.is_file() and p.suffix in ('.py','.cpp','.csv','.txt','.npz','.sha256','.md'):
   z.write(p,p.name);manifest.append(f'{sha(p)}  {p.name}')
 for h,p in blobs.items():
  name='receipt_deltas/'+h+'.npz';z.write(p,name);manifest.append(f'{h}  {name}')
 z.writestr('SHA256SUMS','\n'.join(manifest)+'\n')
with zipfile.ZipFile(dst) as z:
 for line in z.read('SHA256SUMS').decode().splitlines():
  h,name=line.split('  ',1);assert hashlib.sha256(z.read(name)).hexdigest()==h
 print('VERIFIED',len(z.namelist()),'members',len(blobs),'unique deltas',len(rows),'scenarios',dst.stat().st_size,'bytes',sha(dst),flush=True)
