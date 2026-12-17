from pathlib import Path
import json,hashlib,zipfile
P=Path(__file__).resolve().parent;L=P.parent/'LN36';z=L/'LN36_ASYNCHRONOUS_FORWARD_ENTRY_ENGINE_20261127.zip'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
with zipfile.ZipFile(z) as f:
 m=json.loads(f.read('MANIFEST.json'));assert f.testzip() is None;assert all(hashlib.sha256(f.read(k)).hexdigest()==v for k,v in m.items());deps=['research.py','runtime.hpp','forward.hpp','profit_engine.hpp','flow.hpp','event_clock.hpp','virtual_features.hpp','outcome.hpp','ordinal_grade.cpp','results/portable/flow_d.forest','results/portable/flow_c.forest','results/portable/flow_fast.forest'];assert all(sha(L/p)==m[p] for p in deps)
old=json.loads((L/'results/source_pins.json').read_text())['reused_cache'];pins={}
for i in range(1,10):
 for n in [f'month{i:02}.bin',f'rows{i:02}.bin',f'ref{i:02}.csv']:
  p=Path('/tmp/ln35')/n;h=sha(p);assert h==old[n],n;pins[str(p)]=h
 for n in [f'query{i:02}.bin',f'flow{i:02}.bin',f'score{i:02}.npy']:
  p=Path('/tmp/ln36')/n;pins[str(p)]=sha(p)
(P/'results/source_pins.json').write_text(json.dumps(dict(parent=dict(file=z.name,sha256=sha(z),verified=len(m)),dependencies={p:m[p] for p in deps},cache=pins),indent=2));print('verified',len(m),len(deps),len(pins))
