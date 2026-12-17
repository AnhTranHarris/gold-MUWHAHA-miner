"""Sequential real January 30k throughput pair; use fresh output directories."""
import pathlib,os,subprocess,time,json,hashlib
D=pathlib.Path(__file__).resolve().parent.parent;Q=D/'speed10_qc'
env=dict(os.environ,TL_V5_TAIL_EXPERIMENT='1')
for k in list(env):
    if 'PARITY' in k or k=='TL_PARALLEL_SPECIALISTS':env.pop(k,None)
for n,la in [('parent','speed9/launch.sh'),('candidate','speed10/launch.sh')]:
    o=Q/n;t=time.monotonic()
    with (Q/(n+'.log')).open('w') as f:r=subprocess.run(['bash',str(D/la),'january',str(o),'--prefix','30000'],env=env,stdout=f,stderr=subprocess.STDOUT)
    wall=time.monotonic()-t
    (Q/(n+'_timing.json')).write_text(json.dumps(dict(wall_seconds=wall,returncode=r.returncode)))
    if r.returncode:raise SystemExit(r.returncode)
    pts=[json.loads(s) for s in (Q/(n+'.log')).read_text().splitlines() if s.startswith('{')]
    rate=(pts[-1]['received']-pts[0]['received'])/(pts[-1]['elapsed_s']-pts[0]['elapsed_s'])
    print(n,'warm quotes/sec',rate,'wall',wall,'journal',hashlib.sha256((o/'trades.csv').read_bytes()).hexdigest(),flush=True)
