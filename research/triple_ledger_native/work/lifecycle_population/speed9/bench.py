"""Sequential end-to-end 30k chronological qualification, no timing instrumentation."""
from pathlib import Path
import os,time,subprocess,json,hashlib
D=Path(__file__).resolve().parent.parent;Q=D/'speed9_qc'
env=dict(os.environ,TL_V5_TAIL_EXPERIMENT='1')
for k in ('TL_PARALLEL_SPECIALISTS','TL_SPEED9_STAGE_PARITY','TL_SPEED9_GEOMETRY_PARITY'):
    env.pop(k,None)
for name,launch in [('baseline','speed8/launch.sh'),('speed9','speed9/launch.sh'),('speed9_o3','speed9/launch_o3.sh')]:
    out=Q/name;log=Q/(name+'.log');t=time.monotonic()
    with log.open('w') as f:r=subprocess.run(['bash',str(D/launch),'january',str(out),'--prefix','30000'],env=env,stdout=f,stderr=subprocess.STDOUT)
    wall=time.monotonic()-t
    (Q/(name+'_timing.json')).write_text(json.dumps(dict(wall_seconds=wall,returncode=r.returncode)))
    if r.returncode:raise SystemExit(r.returncode)
    pts=[json.loads(s) for s in log.read_text().splitlines() if s.startswith('{')]
    rate=(pts[-1]['received']-pts[0]['received'])/(pts[-1]['elapsed_s']-pts[0]['elapsed_s'])
    print(name,'warm quotes/sec',rate,'wall',wall,'journal sha',hashlib.sha256((out/'trades.csv').read_bytes()).hexdigest(),flush=True)
