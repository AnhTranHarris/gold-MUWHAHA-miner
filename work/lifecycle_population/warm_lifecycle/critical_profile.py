"""WU40: measure actual mature critical path, no mechanism or output changes."""
from collections import defaultdict,Counter
from pathlib import Path
from time import perf_counter,process_time
import cProfile,json
P=cProfile.Profile(); stats=defaultdict(Counter); phase_id='early'; started=False
def begin(j,end):
    global phase_id,started
    phase_id='mature' if j>=25000 else 'early'
    stats[phase_id]['quotes']+=end-j
    if phase_id=='mature' and not started:
        started=True;P.enable()
def phase(name,fn,*a,**kw):
    w=perf_counter();c=process_time()
    try:return fn(*a,**kw)
    finally:
        v=stats[phase_id]
        v[name+'_wall']+=perf_counter()-w;v[name+'_cpu']+=process_time()-c;v[name+'_calls']+=1
def finish(out):
    if started:P.disable();P.dump_stats(str(Path(out)/'wu40_mature.pstats'))
    (Path(out)/'wu40_critical_path.json').write_text(json.dumps({k:dict(v) for k,v in stats.items()},indent=2))
