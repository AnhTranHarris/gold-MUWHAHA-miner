from pathlib import Path
import sys,os,time,json,numpy as np
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative'
sys.path.insert(0,str(W/'original_v1'))
from aovl30 import history,QT,CLOCKS
from history_accel import Rolling
q=np.memmap(W.parent/'tl_range05_scratch/raw/month01.bin',QT,'r')
# Compiled-kernel qualification, not trading evidence. All quotes up to
# each original history callback are supplied in their natural order.
ends=np.linspace(1000,500000,250,dtype='i8')
history(q['t'],q['b'],q['a'],10,CLOCKS)
t=time.perf_counter();ref=[history(q['t'],q['b'],q['a'],int(d),CLOCKS) for d in ends];a=time.perf_counter()-t
f=Rolling(history);t=time.perf_counter();got=[f(q['t'],q['b'],q['a'],int(d),CLOCKS) for d in ends];b=time.perf_counter()-t
np.testing.assert_array_equal(ref,got)
r=dict(callbacks=len(ends),terms=250*12*25,quotes=int(ends[-1])+1,original_s=a,rolling_s=b,speedup=a/b,fallback=f.fallback)
(D/'history_benchmark.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
