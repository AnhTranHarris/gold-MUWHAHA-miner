"""Compute exact warm throughput and strict receipt/journal parity on fresh runs."""
from pathlib import Path
import json,hashlib,subprocess,sys,os,time
D=Path(__file__).resolve().parent.parent;Q=D/'speed11_qc'
env=dict(os.environ,TL_V5_TAIL_EXPERIMENT='1')
for k in list(env):
    if 'PARITY' in k or k=='TL_PARALLEL_SPECIALISTS':env.pop(k,None)
for name,la in [('parent','speed10/launch.sh'),('candidate','speed11/launch.sh')]:
    o=Q/name
    if not (o/'receipt.json').is_file():
        t=time.monotonic()
        with (Q/(name+'.log')).open('w') as f:r=subprocess.run(['bash',str(D/la),'january',str(o),'--prefix','30000'],env=env,stdout=f,stderr=subprocess.STDOUT)
        (Q/(name+'_timing.json')).write_text(json.dumps(dict(wall_seconds=time.monotonic()-t,returncode=r.returncode)))
        if r.returncode:raise SystemExit(r.returncode)
    pts=[json.loads(s) for s in (Q/(name+'.log')).read_text().splitlines() if s.startswith('{')]
    rate=(pts[-1]['received']-pts[0]['received'])/(pts[-1]['elapsed_s']-pts[0]['elapsed_s'])
    print(name,'warm quotes/sec',rate,'engine elapsed',pts[-1]['elapsed_s'],'journal',hashlib.sha256((o/'trades.csv').read_bytes()).hexdigest(),flush=True)
p=Q/'parent';c=Q/'candidate'
assert (p/'trades.csv').read_bytes()==(c/'trades.csv').read_bytes()
a=json.loads((p/'receipt.json').read_text());b=json.loads((c/'receipt.json').read_text());a.pop('elapsed_s');b.pop('elapsed_s');assert a==b
