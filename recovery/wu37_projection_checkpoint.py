from pathlib import Path
import sys,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[1];W=ROOT/'work/lifecycle_population';R=ROOT/'work/runtime/triple_ledger_cumulative'
sys.path[:0]=[str(W),str(R)]
from warm_lifecycle.upstream_recovery import checkpoint_projections
from warm_lifecycle.downstream_owner_checkpoint import line
from warm_lifecycle.observer_context import QT
run=Path(sys.argv[1]);tape=Path(sys.argv[2])
for p in sorted(run.glob('wu37_offers_*.jsonl')):
 start=int(p.stem.split('_')[-1]);state=(run/f'wu35_context_{start}.bin').read_bytes()
 magic,n,base,k=struct.unpack_from('<8sQQQ',state);assert n==start
 active=[struct.unpack_from('<QQ',state,32+16*i)[0] for i in range(k)]
 q=np.memmap(tape,dtype=QT,mode='r',shape=(start,))
 out=checkpoint_projections(q,active,start)
 (run/f'wu37_projection_{start}.json').write_bytes(line(out))
 print(start,len(out))
