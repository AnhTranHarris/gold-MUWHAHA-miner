import json,os,sys,subprocess,concurrent.futures
from pathlib import Path
D=Path(__file__).resolve().parent;plan=json.loads((D/'plan.json').read_text());a,b=map(int,sys.argv[1:3]);native=sys.argv[3] if len(sys.argv)>3 else '/tmp/h3r/native';H=sys.argv[4] if len(sys.argv)>4 else '/tmp/h3x/h/nativeH'
def go(x):
 out=D/'evidence'/x['id'];out.mkdir(exist_ok=True,parents=True)
 if (out/'receipt.json').exists():return x['id'],'preserved'
 env=dict(os.environ,START_TS=x['start'],SIDE=str(x['side']),AGE_BAND_MIN=str(x.get('age_band_min',0)),CAPITAL=str(x['capital']),LATENCY=str(x['latency']),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
 with (out/'execution.log').open('w') as f:res=subprocess.run([sys.executable,str(D/'collect_stress.py'),native,str(out),H,str(x['anchors'])],env=env,stdout=f,stderr=subprocess.STDOUT)
 if res.returncode:raise RuntimeError((x['id'],res.returncode,(out/'execution.log').read_text()[-3000:]))
 return x['id'],(out/'execution.log').read_text().splitlines()[-1]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
 for r in ex.map(go,plan[a:b]):print(*r,flush=True)
