import csv,zipfile,hashlib,sys,re,os
from pathlib import Path
R=Path(__file__).resolve().parent;M=Path('/mnt/data');part=int(sys.argv[1]);assert 1<=part<=5
rows=list(csv.DictReader((R/'source_archive_receipt.csv').open()))
def group(n):
 if n.startswith('R9_'):return 1
 if n.startswith('HybridGate_'):return 5
 v=int(re.match(r'AOVL30_v(\d+)_',n).group(1))
 if 'training_samples' in n:return 0
 return 1 if v<=4 else 2 if v<=10 else 3 if v<=16 else 4 if v<=19 else 5
selected=[r for r in rows if group(r['archive'])==part];assert selected
path=M/f'HybridGate_ENTRY_SOURCE_VAULT_P{part:02}_20261128.zip';tmp=path.with_suffix('.tmp');manifest=''.join(f"{r['sha256']}  archives/{r['archive']}\n" for r in selected)
with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_STORED) as z:
 for r in selected:z.write(M/r['archive'],'archives/'+r['archive'])
 z.writestr('SHA256SUMS',manifest);z.writestr('README.txt',f'Independent source vault part {part}/5. Extract archives as needed, verify SHA256SUMS, do not concatenate ZIP parts. Raw quotes not included. The separate v21 bounded training archive is not duplicated.\n')
with zipfile.ZipFile(tmp) as z:
 for r in selected:
  with z.open('archives/'+r['archive']) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==r['sha256']
os.replace(tmp,path);print(path.name,path.stat().st_size,len(selected),hashlib.file_digest(path.open('rb'),'sha256').hexdigest(),flush=True)
