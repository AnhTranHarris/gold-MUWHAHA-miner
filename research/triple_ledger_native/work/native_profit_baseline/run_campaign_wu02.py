"""Run complete monthly populations only; halt at incomplete work unit."""
from pathlib import Path
import os,sys,subprocess,argparse,json
D=Path(__file__).resolve().parent;W=D.parent/'runtime/triple_ledger_cumulative'
a=argparse.ArgumentParser();a.add_argument('--profit-weight',type=float,default=4.);a.add_argument('--work-unit-seconds',type=float,default=0);a.add_argument('--control-file',type=Path);args=a.parse_args()
pins=json.loads((D/'nine_month_tapes.json').read_text())
env=dict(os.environ,LD_LIBRARY_PATH=str(W)+(':'+os.environ['LD_LIBRARY_PATH'] if os.environ.get('LD_LIBRARY_PATH') else ''))
for m in range(1,10):
 n=pins[str(m)]['quotes'];folder=D/f'm{m:02}_{n}_profit-baseline_{args.profit_weight}_fast'
 r=folder/'receipt.json'
 if not r.exists():subprocess.run([sys.executable,str(D/'run_wu02.py'),str(m),'--mode','profit-baseline','--accelerated','--wu02','--v9-exact','--v17-exact','--transactional','--profit-weight',str(args.profit_weight),'--work-unit-seconds',str(args.work_unit_seconds)]+(['--control-file',str(args.control_file.resolve())] if args.control_file else []),env=env,check=True)
 if not r.exists():
  print(f'Month {m} incomplete. Resume same month with sufficient execution budget; no training or next month.',flush=True);sys.exit(0)
 d=json.loads(r.read_text());assert d['full_month'] and d['quotes']==n and d['loss_decision_authority']==0 and d['profit_weight']==args.profit_weight
 subprocess.run([sys.executable,str(D/'grade_full.py'),str(folder)],env=env,check=True)
print('All nine complete monthly populations acquired. Loss authority remains zero; no automatic fit or reactivation.',flush=True)
