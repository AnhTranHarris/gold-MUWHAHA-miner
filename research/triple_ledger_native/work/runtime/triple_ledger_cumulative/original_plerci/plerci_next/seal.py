"""Compact preservation with independent SHA256 manifest and deduplicated receipt deltas."""
from pathlib import Path
import zipfile,hashlib,io,numpy as np,pandas as pd
D=Path(__file__).resolve().parent;T=Path('/tmp/plerci_next');dest=D/'HybridGate_PLERCI_04_07_RECOVERY_CAPITAL_MIXED_STRESS_20261129.zip';tmp=dest.with_suffix('.tmp');manifest=[];index=[];seen={}
with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
 def add(name,b):
  h=hashlib.sha256(b).hexdigest();z.writestr(name,b);manifest.append(f'{h}  {name}');return h
 def receipt(name,b):
  h=hashlib.sha256(b).hexdigest();path=f'receipts/{h}.npz'
  if h not in seen:add(path,b);seen[h]=path
  index.append(dict(scenario=name,sha256=h,archive_path=path))
 for f in sorted(D.iterdir()):
  if f.is_file() and f.suffix in ('.csv','.py','.cpp','.md','.txt','.npz','.sha256') and f.name!='receipt_index.csv':add(f.name,f.read_bytes())
 for p in sorted(T.glob('diff_*.npz')):
  if '_control_' in p.name or '_parent_budget_' in p.name:continue
  receipt(p.name,p.read_bytes())
 for m in range(2,10):
  base=np.load(T/f'mixed_receipt_{m:02}_control.npz');o=base['o'];d=base['delay'];receipt(f'mixed_receipt_{m:02}_control.npz',(T/f'mixed_receipt_{m:02}_control.npz').read_bytes())
  for pol in ('parent_budget','residual'):
   p=T/f'mixed_receipt_{m:02}_{pol}.npz';a=np.load(p);assert np.array_equal(a['delay'],d);j=np.flatnonzero((a['o']!=o).any(1));b=io.BytesIO();np.savez(b,i=j.astype('i4'),o=a['o'][j]);receipt(p.name.replace('receipt','delta'),b.getvalue())
 ix=pd.DataFrame(index);b=ix.to_csv(index=False).encode();add('receipt_index.csv',b);(D/'receipt_index.csv').write_bytes(b)
 z.writestr('SHA256SUMS','\n'.join(manifest)+'\n')
with zipfile.ZipFile(tmp) as z:
 assert z.testzip() is None
 for line in z.read('SHA256SUMS').decode().splitlines():
  h,name=line.split('  ',1);assert hashlib.sha256(z.read(name)).hexdigest()==h
 print('ZIP VERIFIED',len(z.namelist()),len(manifest),len(index),len(seen),tmp.stat().st_size)
tmp.replace(dest)
