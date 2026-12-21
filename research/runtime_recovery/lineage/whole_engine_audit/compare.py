import sys
from pathlib import Path
import numpy as np
def compare(a,c,tag=None):
 p=Path(a)/'lineage/native_source_graph';q=Path(c)/'lineage/native_source_graph';tag=tag or c;checks={}
 for f in p.glob(a+'.*'):
  if f.suffix=='.json':continue
  g=q/f.name.replace(a+'.',tag+'.')
  if f.suffix=='.npz':
   with np.load(f) as x,np.load(g) as y:
    assert x.files==y.files
    for k in x.files:checks['projection.npz:'+k]=x[k].dtype==y[k].dtype and x[k].shape==y[k].shape and x[k].tobytes()==y[k].tobytes()
  else:checks[f.name.removeprefix(a+'.')]=f.read_bytes()==g.read_bytes()
 print(a,c,sum(checks.values()),len(checks),[k for k,v in checks.items() if not v])
 assert len(checks)==25 and all(checks.values())
 return checks
if __name__=='__main__':compare(*sys.argv[1:])
