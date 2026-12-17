import pathlib,hashlib,zipfile,json
D=pathlib.Path(__file__).resolve().parent;B=D.parent
h=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
rows=[]
for p in sorted(B.glob('HybridGate_*20261128.zip')):
 if not any(s in p.name for s in ('ENTRY_FREEZE','_H00_','_H01_','_H02_','_H03_','_H04_','_H05_')):continue
 with zipfile.ZipFile(p) as z:
  n=next(n for n in z.namelist() if n.endswith('SHA256SUMS'));pre=n[:-10];count=0
  for l in z.read(n).decode().splitlines():
   a,k=l.split(maxsplit=1);k=k.lstrip('*');assert hashlib.sha256(z.read(pre+k)).hexdigest()==a,(p,k);count+=1
   if 'ENTRY_FREEZE' in p.name and (k.startswith('entries/') or k in ('load_entries.py','configurations.json')):assert h(B/'HybridGate_ENTRY_FREEZE_V21_20261128'/k)==a
   if '_H03_' in p.name and k.startswith('refine_decisions_'):assert h(B/'HybridGate_H03_COMPETING_LIFECYCLE'/k)==a
   if '_H01_' in p.name and k.startswith('decisions_'):assert h(B/'HybridGate_H01_LIFECYCLE'/k)==a
  rows.append(dict(file=p.name,sha256=h(p),manifest_count=count));print(p.name,count,flush=True)
for a in json.loads((B/'HybridGate_H05_COST_CONDITIONED/dependencies.json').read_text()):
 p=pathlib.Path(a['file']);p=p if p.is_absolute() else B/p;assert h(p)==a['sha256'],p;rows.append(dict(file=str(p),sha256=a['sha256']))
(D/'dependencies.json').write_text(json.dumps(rows,indent=2))
