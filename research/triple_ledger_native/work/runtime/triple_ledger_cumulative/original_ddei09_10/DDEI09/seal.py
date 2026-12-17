from pathlib import Path
import hashlib,json,zipfile
B=Path(__file__).resolve().parent.parent;W=Path('/tmp/ddeiwork');Q=Path('/tmp/ddei07raw');D=B/'DDEI09';E=B/'DDEI10'
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
parent=B/'HybridGate_DDEI07_08_LEDGER_MORPHOLOGY_ASYMMETRIC_BUDGETS_20261128.zip';n=0
with zipfile.ZipFile(parent) as z:
 assert z.testzip() is None
 for line in z.read('DDEI07/SHA256SUMS').decode().splitlines():
  h,p=line.split(maxsplit=1);assert hashlib.sha256(z.read(p)).hexdigest()==h;assert sha(B/p)==h;n+=1
p=json.loads((B/'DDEI07/dependencies.json').read_text());counts={}
for k,base in [('archives',B),('raw',Q),('working_decisions',W)]:
 for name,h in p[k].items():assert sha(base/name)==h,(k,name)
 counts[k]=len(p[k])
cache={str(f.relative_to(W)):sha(f) for f in sorted((W/'07').glob('*.npz'))}
new=0
for d,months in [(D,range(2,10)),(E,range(1,10))]:
 for m in months:
  for fn,h in json.loads((d/f'complete_{m}.json').read_text()).items():assert sha(d/fn)==h;new+=1
(D/'dependencies.json').write_text(json.dumps(dict(parent_archive=parent.name,parent_sha=sha(parent),parent_pins=n,verified=counts,prior_dependencies=p,cache_hashes=cache,checkpoint_pins=new),indent=2))
files=sorted(f for d in [D,E] for f in d.iterdir() if f.is_file() and f.suffix in ['.py','.cpp','.csv','.json','.md','.npz'] and f.name!='SHA256SUMS')
manifest=''.join(f'{sha(f)}  {f.relative_to(B)}\n' for f in files);(D/'SHA256SUMS').write_text(manifest)
out=B/'HybridGate_DDEI09_10_MORPHOLOGY_ABLATION_ECONOMIC_RESERVE_20261128.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for f in files+[D/'SHA256SUMS']:z.write(f,f.relative_to(B))
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 for line in manifest.splitlines():
  h,fn=line.split(maxsplit=1);assert hashlib.sha256(z.read(fn)).hexdigest()==h
print('parent',n,'dependencies',counts,'monthly pins',new,'archive files',len(files),'bytes',out.stat().st_size,'SHA256',sha(out))
