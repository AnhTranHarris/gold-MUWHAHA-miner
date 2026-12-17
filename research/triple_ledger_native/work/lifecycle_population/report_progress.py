"""Compact native settlement report. No shadow labels, replays or inference."""
import argparse,csv,json,datetime,statistics
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('out',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
d=Path(__file__).resolve().parent
pins=json.loads((d.parent/'native_profit_baseline/nine_month_tapes.json').read_text())
progress=json.loads((a.run/'progress.json').read_text())
with (a.run/'trades.csv').open(newline='') as f:
 reader=csv.DictReader(f);fields=reader.fieldnames;trades=[]
 for _,r in zip(range(progress['closed_trades']),reader):trades.append({k:int(v) for k,v in r.items()})
assert len(trades)==progress['closed_trades']
balance=10000000;prev=-1
for r in trades:
 assert r['fill_ordinal']>=prev and r['exit_ordinal']>r['fill_ordinal'] and r['exit_ordinal']<progress['received'] and r['units_001_lot']==1
 balance+=r['net_cents'];assert balance==r['balance_cents'];prev=r['exit_ordinal']
assert balance==int(progress['balance_cents'])
def month(r):return datetime.datetime.fromtimestamp(r['exit_ms']/1000,datetime.timezone.utc).month
rows=[];frontier=0;opening=10000000
for m,pin in pins.items():
 m=int(m);n=pin['quotes'];received=max(0,min(n,progress['received']-frontier));frontier+=n
 r=dict(month=f'2026-{m:02}',quotes_required=n,quotes_received=received,status='COMPLETE' if received==n else 'PARTIAL, NOT MONTHLY RESULT' if received else 'NOT RUN')
 if received:
  rr=[t for t in trades if month(t)==m];v=[t['net_cents'] for t in rr];gp=sum(x for x in v if x>0);gl=sum(x for x in v if x<0);net=sum(v)
  r.update(opening_balance_usd=opening/100,closed_trades=len(v),buys=sum(t['side']==0 for t in rr),sells=sum(t['side']==1 for t in rr),wins=sum(x>0 for x in v),losses=sum(x<0 for x in v),break_even=sum(x==0 for x in v),win_rate_pct=round(100*sum(x>0 for x in v)/len(v),3) if v else None,gross_profit_usd=gp/100,gross_loss_usd=gl/100,net_profit_usd=net/100,profit_factor=round(gp/-gl,4) if gl else None,closing_realized_balance_usd=(opening+net)/100,average_hold_seconds=round(statistics.mean((t['exit_ms']-t['entry_ms'])/1000 for t in rr),3) if rr else None)
  opening+=net
 rows.append(r)
with (a.out/'monthly.csv').open('w',newline='') as f:
 cols=list(dict.fromkeys(k for r in rows for k in r));w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
with (a.out/'trades.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(trades)
(a.out/'progress.json').write_text(json.dumps(progress,indent=2)+'\n')
(a.out/'report.json').write_text(json.dumps(dict(status='INCOMPLETE: no full-period performance conclusion',quotes_required=frontier,quotes_received=progress['received'],initial_balance_usd=100000,realized_balance_usd=balance/100,max_equity_drawdown_usd=progress['max_equity_drawdown_cents']/100,max_equity_drawdown_pct=progress['max_equity_drawdown_pct'],max_positions=progress['max_open_positions'],lot=.01,exit_policy='original inherited native lifecycle; no imposed fixed 30s close',monthly=rows),indent=2)+'\n')
print(json.dumps(rows[0],indent=2))
