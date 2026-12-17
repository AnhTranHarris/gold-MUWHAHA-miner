import sys,pathlib,json,hashlib,zipfile
P=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'LN43'))
from prepare import *
P=pathlib.Path(__file__).resolve().parent;W=P.parent/'raw';receipt=json.load(open(P/'source_receipt.json'));parent=json.load(open(P.parent/'LN43/MANIFEST.json'));assert len(parent)==receipt['parent_members']
for name,d in parent.items():
 f=P.parent/'LN43'/name;assert f.stat().st_size==d['bytes'];assert hashlib.file_digest(f.open('rb'),'sha256').hexdigest()==d['sha256']
for dirname in ['LN35','LN36','LN41','LN42']:
 p=P.parent/dirname;man=json.load(open(p/'MANIFEST.json'))
 for name,d in man.items():
  # Source manifests of the preceding stages use either an object or a SHA string.
  sha=d['sha256'] if isinstance(d,dict) else d
  assert hashlib.file_digest((p/name).open('rb'),'sha256').hexdigest()==sha,(dirname,name)
for m,d in receipt['months'].items():
 f=W/f'month{int(m):02}.bin';assert f.stat().st_size==d['rows']*16;assert hashlib.file_digest(f.open('rb'),'sha256').hexdigest()==d['sha256']
print('parent source manifests and all monthly SHA pins verified')
