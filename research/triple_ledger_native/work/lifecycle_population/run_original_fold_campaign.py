"""Run each full pinned original monthly model fold on a sustained local host.
Explicit original-fold baseline only. Account cash carries after flat settlement.
Do NOT use it to claim native learner state survives across calendar folds.
"""
from pathlib import Path
import argparse,csv,json,subprocess,os,sys
D=Path(__file__).resolve().parent
PIN=json.loads((D.parent/'native_profit_baseline/nine_month_tapes.json').read_text())
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True)
ap.add_argument('--original-fold-baseline',action='store_true',required=True,
 help='acknowledge original independent monthly learner initializers; cash is carried only across a flat boundary')
a=ap.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
balance=10_000_000
def report():
 rows=[]
 opening=10_000_000
 for m in range(1,10):
  p=out/f'm{m:02}'
  r=dict(month=f'2026-{m:02}',quotes_required=PIN[str(m)]['quotes'],quotes_received=0,status='NOT RUN')
  if (p/'progress.json').exists():
   t=json.loads((p/'progress.json').read_text())
   r['quotes_received']=t['received']
   r['status']='COMPLETE' if t.get('complete') and t['received']==r['quotes_required'] else 'PARTIAL'
   with (p/'trades.csv').open(newline='') as f:
    rr=list(csv.DictReader(f))[:t['closed_trades']]
   assert len(rr)==t['closed_trades']
   c=opening;prior=-1;v=[]
   for x in rr:
    assert int(x['units_001_lot'])==1 and int(x['fill_ordinal'])>=prior and int(x['exit_ordinal'])<t['received']
    prior=int(x['exit_ordinal']);net=int(x['net_cents']);c+=net;v.append(net)
    assert c==int(x['balance_cents'])
   assert c==int(t['balance_cents'])
   gp=sum(x for x in v if x>0);gl=sum(x for x in v if x<0);w=sum(x>0 for x in v)
   r.update(opening_balance_usd=opening/100,closed_trades=len(v),wins=w,losses=sum(x<0 for x in v),breakeven=sum(x==0 for x in v),win_rate_pct=100*w/len(v) if v else None,gross_profit_usd=gp/100,gross_loss_usd=gl/100,net_profit_usd=sum(v)/100,profit_factor=gp/-gl if gl else None,closing_realized_balance_usd=c/100,max_equity_drawdown_usd=t['max_equity_drawdown_cents']/100,max_equity_drawdown_pct=t['max_equity_drawdown_pct'])
   opening=c
  rows.append(r)
 fields=list(dict.fromkeys(k for r in rows for k in r));tmp=out/'monthly.csv.tmp'
 with tmp.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
 tmp.replace(out/'monthly.csv')
 (out/'scope.json').write_text(json.dumps(dict(original_monthly_initialization=True,continuous_native_learner_across_months=False,account_cash_carry=True,full_population_complete=all(r['status']=='COMPLETE' for r in rows),quotes_required=sum(r['quotes_required'] for r in rows),quotes_received=sum(r['quotes_received'] for r in rows)),indent=2))
for m in range(1,10):
 p=out/f'm{m:02}';p.mkdir(exist_ok=True)
 if (p/'trades.csv').exists():
  t=json.loads((p/'progress.json').read_text())
  if not t.get('complete') or t['received']!=PIN[str(m)]['quotes']:raise SystemExit('Existing partial fold requires original native process or deterministic replay into a new destination; no false resume.')
 else:
  cmd=[str(D/'run_coinexx_january.sh'),str(p)] if m==1 else [str(D/'run_coinexx_protected_month.sh'),'--month',str(m),'--out',str(p),'--starting-balance-cents',str(balance)]
  try:subprocess.run(cmd,check=True)
  finally:report()
  t=json.loads((p/'progress.json').read_text())
 assert t.get('complete') and t['received']==PIN[str(m)]['quotes'] and not t.get('engineering') and t['max_open_positions']<=1
 if t.get('open_at_frontier',t.get('terminal_open',-1))!=0 or t.get('corrective_terminal_open',0)!=0:raise SystemExit('Open positions at month frontier: stop before changing original fold; do not force-close or discard position.')
 balance=int(t['balance_cents']);report()
