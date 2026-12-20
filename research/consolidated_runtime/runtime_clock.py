"""Wall and CPU accounting across the whole pipeline, no Python call profiler."""
from pathlib import Path
from collections import defaultdict,Counter
import json,time
stats=defaultdict(Counter);phase_id='early'
def begin(j,end):
 global phase_id
 phase_id='mature' if j>=25000 else 'early';stats[phase_id]['quotes']+=end-j
def phase(name,fn,*a,**kw):
 w=time.perf_counter();c=time.process_time()
 try:return fn(*a,**kw)
 finally:
  v=stats[phase_id];v[name+'_wall']+=time.perf_counter()-w;v[name+'_cpu']+=time.process_time()-c;v[name+'_calls']+=1
def finish(out):
 (Path(out)/'wu40_critical_path.json').write_text(json.dumps({k:dict(v) for k,v in stats.items()},indent=2))
