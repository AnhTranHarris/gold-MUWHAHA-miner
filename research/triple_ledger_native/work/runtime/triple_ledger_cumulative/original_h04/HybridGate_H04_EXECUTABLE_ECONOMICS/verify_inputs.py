import hashlib,json,zipfile,pathlib,os
D=pathlib.Path(__file__).resolve().parent; B=D.parent
H=B/'HybridGate_H03_COMPETING_LIFECYCLE'; rows=[]
def digest(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
for x in json.loads((H/'dependencies.json').read_text()):
 p=B/x['archive'] if 'archive' in x else pathlib.Path(x['name']); assert digest(p)==x.get('sha256',x.get('hash')),p;rows.append({'file':str(p),'sha256':digest(p)})
for pat in ['HybridGate_ENTRY_FREEZE_V21_20261128.zip','HybridGate_H00_SOURCE_LIFECYCLE_FORENSICS_20261128.zip','HybridGate_H01_CAUSAL_LIFECYCLE_RESEARCH_20261128.zip','HybridGate_H02_DUAL_LOOKBACK_PROBABILITY_GRID_20261128.zip','HybridGate_H03_COMPETING_LIFECYCLE_RESEARCH_20261128.zip']:
 p=B/pat
 with zipfile.ZipFile(p) as z:
  n=next(n for n in z.namelist() if n.endswith('SHA256SUMS')); pre=n[:-len('SHA256SUMS')]; count=0
  for line in z.read(n).decode().splitlines():
   h,k=line.split(maxsplit=1); k=k.lstrip('*'); b=z.read(pre+k); assert hashlib.sha256(b).hexdigest()==h,(p,k);count+=1
   if pat.startswith('HybridGate_H03') and (k.startswith('refine_decisions_') or k=='README.md'):assert hashlib.sha256((H/k).read_bytes()).hexdigest()==h
   if pat.startswith('HybridGate_ENTRY_FREEZE') and (k.startswith('entries/') or k in ('load_entries.py','configurations.json')):assert hashlib.sha256((B/'HybridGate_ENTRY_FREEZE_V21_20261128'/k).read_bytes()).hexdigest()==h
  rows.append({'file':pat,'sha256':digest(p),'manifest_count':count});print(pat,count,flush=True)
(D/'dependencies.json').write_text(json.dumps(rows,indent=2))
