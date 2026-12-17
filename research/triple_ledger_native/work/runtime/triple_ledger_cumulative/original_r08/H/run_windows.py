import os,sys,subprocess,json
from pathlib import Path
D=Path(__file__).resolve().parent
# Disjoint windows, chronological split before July 20. All reset accounts are diagnostics only.
TRAIN=['2026-07-01:2026-07-04','2026-07-06:2026-07-09','2026-07-09:2026-07-12','2026-07-13:2026-07-16','2026-07-16:2026-07-19']
TEST=['2026-07-20:2026-07-23','2026-07-23:2026-07-26','2026-07-27:2026-08-01']
def run(w,mode,variant=7,cap=500,lat=0,shadow_variant=None):
 stem=f'm07_{cap}_{lat}_predicted_lane{mode}_v{variant}_{w.replace(":","_")}'
 dest=D/'nativeH/integrated_lanes'/stem
 if dest.with_suffix('.json').exists() and dest.with_suffix('.npz').exists() and dest.with_name(stem+'_episodes.bin').exists():return dest
 env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',HG_KEEP_FORECASTS='1',HG_TRAIL_VARIANT=str(variant),HG_TRAIL_CAPITAL=str(cap),HG_TRAIL_LATENCY=str(lat),HG_WINDOW=w,HG_TRAIL_MODE=str(mode))
 if variant>=9:
  env['HG_PRIOR_FILE']=str(D/'nativeH'/f'h{variant}_prior.bin');env['HG_PRIOR_RECEIPT']=str(D/'nativeH'/f'h{variant}_prior.json')
 if mode>=3:
  sv=variant if shadow_variant is None else shadow_variant
  base=run(w,1,sv,cap,lat);env['HG_TRAIL_SHADOW']=str(base.with_name(base.name+'_episodes.bin'))
 with (D/'logs'/f'{stem}.log').open('w') as log:subprocess.run([sys.executable,'-u',str(D/'nativeH/run_clean.py'),'7','--predicted-direction'],env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
 print(stem,json.loads(dest.with_suffix('.json').read_text())['net_cents'],flush=True);return dest
if __name__=='__main__':
 for w in TRAIN if sys.argv[1]=='train' else TEST:
  for mode in (1,4):run(w,mode)
