from pathlib import Path
import sys,json
import numpy as np
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'c55_wu06'))
from shard import digest
summary={}
for p in sorted(D.glob('m*/received')):
 m=json.loads((p/'shards.json').read_text());next_index=0
 for e in m['shards']:
  a=dict(np.load(p/e['name'],allow_pickle=False));assert digest(a)==e['sha256_arrays'];assert int(a['meta'][0,0])==next_index;next_index+=len(a['meta'])
 progress=json.loads((p/'progress.json').read_text());assert next_index==progress['offers'];assert (p/'maturity.bin').stat().st_size==progress['maturity_records']*7*8
 summary[p.parent.name]=progress
print(json.dumps(summary,indent=2))
(D/'verified_progress.json').write_text(json.dumps(summary,indent=2)+'\n')
