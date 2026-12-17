"""Compare only runtime engineering outputs; never use these populations for fitting."""
from pathlib import Path
import numpy as np, json, sys
D=Path(__file__).resolve().parent.parent
def compare(parent, candidate):
 a,b=D/parent,D/candidate
 with np.load(a/'native.npz') as x,np.load(b/'native.npz') as y:
  assert set(x.files)==set(y.files)
  for k in x.files:np.testing.assert_array_equal(x[k],y[k],err_msg=k)
  terminal=len(x.files)
 def read(p):
  p=p/'received';return p,[p/e['name'] for e in json.loads((p/'shards.json').read_text())['shards']]
 pa,aa=read(a);pb,bb=read(b)
 assert (pa/'maturity.bin').read_bytes()==(pb/'maturity.bin').read_bytes()
 with np.load(aa[0]) as f:keys=f.files
 for k in keys:
  def concat(paths):
   arrays=[]
   for p in paths:
    with np.load(p) as f:arrays.append(f[k])
   return np.concatenate(arrays,axis=0)
  np.testing.assert_array_equal(concat(aa),concat(bb),err_msg=k)
 return dict(parent=parent,candidate=candidate,terminal_arrays=terminal,received_channels=len(keys),maturity_bytes=(pa/'maturity.bin').stat().st_size,exact=True)
if __name__=='__main__':
 tests=[('m09_24000_profit-baseline_4.0_fast_wu02_v9_v17','m09_24000_profit-baseline_4.0_fast_wu02_v9_v17_r2'),('m02_10000_profit-baseline_4.0_fast_wu02_v9_v17','m02_10000_profit-baseline_4.0_fast_wu02_v9_v17_r2_r4'),('m02_10000_profit-baseline_4.0_fast_wu02_v9_v17','m02_10000_profit-baseline_4.0_fast_wu02_v9_v17_r2_r4_v5')]
 if len(sys.argv)>1:tests.append(('m09_24000_profit-baseline_4.0_fast_wu02_v9_v17','m09_24000_profit-baseline_4.0_fast_wu02_v9_v17_r2_r4_v5_r1'))
 r=[compare(*t) for t in tests];print(json.dumps(r,indent=2));(D/'wu03/native_parity.json').write_text(json.dumps(r,indent=2)+'\n')
