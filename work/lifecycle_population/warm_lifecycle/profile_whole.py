"""Export a small diagnostic profile summary; profiler timings are not speed results."""
import pstats,json,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:3]);p=pstats.Stats(str(src))
def row(k,v):
    return dict(file=str(Path(k[0]).name),source_tail='/'.join(Path(k[0]).parts[-3:]),line=k[1],function=k[2],calls=v[1],primitive_calls=v[0],self_seconds=v[2],cumulative_seconds=v[3])
arr=[row(k,v) for k,v in p.stats.items()]
chosen=[x for x in arr if (x['function'] in ('observe','choices','event_policy','_compile_for_args','capture','predict','one') and x['cumulative_seconds']>.40)]
r=dict(total_calls=p.total_calls,primitive_calls=p.prim_calls,total_profile_seconds=p.total_tt,top_self=sorted(arr,key=lambda x:x['self_seconds'],reverse=True)[:35],selected=sorted(chosen,key=lambda x:x['cumulative_seconds'],reverse=True),scope='complete protected 30k August replay, cProfile instrumentation; not comparable to uninstrumented benchmark')
out.write_text(json.dumps(r,indent=2))
