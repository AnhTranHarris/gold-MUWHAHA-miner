import hashlib,json,zipfile,pathlib
D=pathlib.Path(__file__).resolve().parent; B=D.parent; H=B/'HybridGate_H04_EXECUTABLE_ECONOMICS'; rows=[]
def dig(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
for a in json.loads((H/'dependencies.json').read_text()):
 p=pathlib.Path(a['file']);p=p if p.is_absolute() else B/p
 assert dig(p)==a['sha256'],p; rows.append(a)
for p in sorted(B.glob('HybridGate_*20261128.zip')):
 if not any(x in p.name for x in ('ENTRY_FREEZE','_H00_','_H01_','_H02_','_H03_','_H04_')):continue
 with zipfile.ZipFile(p) as z:
  n=next(n for n in z.namelist() if n.endswith('SHA256SUMS'));prefix=n[:-10];c=0
  for line in z.read(n).decode().splitlines():
   h,k=line.split(maxsplit=1);k=k.lstrip('*');assert hashlib.sha256(z.read(prefix+k)).hexdigest()==h,(p,k);c+=1
   if '_H03_' in p.name and k.startswith('refine_decisions_'):assert dig(B/'HybridGate_H03_COMPETING_LIFECYCLE'/k)==h
   if '_H01_' in p.name and k.startswith('decisions_'):assert dig(B/'HybridGate_H01_LIFECYCLE'/k)==h
   if 'ENTRY_FREEZE' in p.name and (k.startswith('entries/') or k in ['load_entries.py','configurations.json']):assert dig(B/'HybridGate_ENTRY_FREEZE_V21_20261128'/k)==h
  rows.append(dict(file=p.name,sha256=dig(p),manifest_count=c));print(p.name,c,flush=True)
(D/'dependencies.json').write_text(json.dumps(rows,indent=2))
