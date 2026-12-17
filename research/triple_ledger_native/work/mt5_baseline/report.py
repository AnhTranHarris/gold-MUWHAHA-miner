"""Grade only native settled orders; shadow labels are generated after replay.
No teacher quantity is returned to inference. All output is explicitly scoped."""
from pathlib import Path
from datetime import datetime, timezone
import argparse,json,csv
import numpy as np
D=Path(__file__).resolve().parent; RAW=D.parent/'runtime/tl_range05_scratch/raw'
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
ap=argparse.ArgumentParser();ap.add_argument('run',type=Path);args=ap.parse_args()
out=args.run.resolve();p=json.loads((out/'progress.json').read_text())
q=[np.memmap(RAW/f'month{m:02}.bin',QT,'r') for m in range(1,10)]
ends=np.cumsum([len(t) for t in q]);starts=np.r_[0,ends[:-1]]
received=int(p['received']); rows=[]
with (out/'trades.csv').open(newline='') as f:
 for r in csv.DictReader(f):
  z={k:int(v) for k,v in r.items()}
  if z['exit_ordinal']<received:rows.append(z)
def one(i):
 m=int(np.searchsorted(ends,i,side='right'));return q[m][i-starts[m]]
def interval(lo,hi):
 parts=[]
 for i,t in enumerate(q):
  a=max(lo,int(starts[i]));b=min(hi,int(ends[i]))
  if b>a:parts.append(t[a-starts[i]:b-starts[i]])
 return parts
def lower(t):
 for i,src in enumerate(q):
  if t<=src[-1]['t']:return int(starts[i]+np.searchsorted(src['t'],t,'left'))
 return int(ends[-1])
def upper(t):
 for i,src in enumerate(q):
  if t<src[-1]['t']:return int(starts[i]+np.searchsorted(src['t'],t,'right'))
 return int(ends[-1])
balance=10_000_000;prev=-1;graded=[]
for z in rows:
 f,e,s=z['fill_ordinal'],z['exit_ordinal'],z['side'];b,a=one(f),one(e)
 assert f>=prev and e>f and z['units_001_lot']==1 and s in (0,1)
 assert b['t']==z['entry_ms'] and a['t']==z['exit_ms']
 assert e==lower(int(b['t'])+30000)
 net=int(a['b']-b['a']-2 if s==0 else b['b']-a['a']-2)
 assert net==z['net_cents'];balance+=net;assert balance==z['balance_cents'];prev=e
 lo=lower(int(b['t'])+15000);hi=min(upper(int(b['t'])+30000),received)
 # Market data within target interval only. Blank if no observed quote.
 parts=interval(lo,hi)
 buy=max((int(t['b'].max())-int(b['a'])-2 for t in parts),default=None)
 sell=max((int(b['b'])-int(t['a'].min())-2 for t in parts),default=None)
 same=(buy if s==0 else sell);opp=(sell if s==0 else buy)
 best=max(buy,sell) if buy is not None and sell is not None else None
 z.update(entry_utc=datetime.fromtimestamp(z['entry_ms']/1000,timezone.utc).isoformat(),exit_utc=datetime.fromtimestamp(z['exit_ms']/1000,timezone.utc).isoformat(),hold_ms=z['exit_ms']-z['entry_ms'],deadline_overshoot_ms=z['exit_ms']-z['entry_ms']-30000,shadow_buy_cents=buy,shadow_sell_cents=sell,shadow_max_cents=best,chosen_side_peak_cents=same,opposite_side_peak_cents=opp,wrong_direction=(int(same<opp) if same is not None and same!=opp else None),direction_regret_cents=(best-same if best is not None else None),chosen_side_reached_profit=(int(same>0) if same is not None else None),chosen_side_reached_1usd=(int(same>=100) if same is not None else None))
 graded.append(z)
def stats(a):
 v=np.array([z['net_cents'] for z in a],dtype='i8');g=int(v[v>0].sum());l=int(v[v<0].sum());correct=[z['wrong_direction'] for z in a if z['wrong_direction'] is not None];peak=[z['chosen_side_reached_profit'] for z in a if z['chosen_side_reached_profit'] is not None]
 return dict(trades=len(a),buy=sum(z['side']==0 for z in a),sell=sum(z['side']==1 for z in a),wins=int((v>0).sum()),losses=int((v<0).sum()),break_even=int((v==0).sum()),win_rate_pct=float((v>0).mean()*100) if len(v) else None,gross_profit_usd=g/100,gross_loss_usd=l/100,net_profit_usd=int(v.sum())/100,profit_factor=g/-l if l else None,expected_payoff_usd=float(v.mean()/100) if len(v) else None,direction_accuracy_pct=100*(1-sum(correct)/len(correct)) if correct else None,direction_graded=len(correct),positive_peak_rate_pct=100*sum(peak)/len(peak) if peak else None,profit_peak_observations=len(peak),deadline_gap_count=sum(z['deadline_overshoot_ms']>1000 for z in a))
s=stats(graded);complete=bool(p.get('full_complete') and received==int(ends[-1]))
monthly=[]
for i,src in enumerate(q):
 used=max(0,min(received,int(ends[i]))-int(starts[i]))
 if not used:status='not run'
 elif used<len(src):status='partial'
 else:status='all quotes received'
 a=[z for z in graded if starts[i]<=z['fill_ordinal']<ends[i]]
 monthly.append(dict(month=i+1,quotes_received=used,quotes_required=len(src),status=status,**stats(a)))
# Only a full campaign can be presented as the requested baseline.
r=dict(status='COMPLETE NINE-MONTH BASELINE' if complete else 'INCOMPLETE ENGINEERING OR CAMPAIGN PREFIX',initial_balance_usd=100000,final_realized_balance_usd=balance/100,received_quotes=received,required_full_quotes=int(ends[-1]),max_equity_drawdown_usd=p['max_equity_drawdown_cents']/100,max_equity_drawdown_pct=p['max_equity_drawdown_pct'],max_open_positions=p['max_open_positions'],open_at_frontier=p.get('open_at_frontier'),commission_usd_per_trade=.02,lot=.01,simulation_leverage=500,**s,monthly=monthly)
(out/'report.json').write_text(json.dumps(r,indent=2))
if graded:
 with (out/'trades_graded.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(graded[0]));w.writeheader();w.writerows(graded)
with (out/'monthly.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(monthly[0]));w.writeheader();w.writerows(monthly)
print(json.dumps({k:v for k,v in r.items() if k!='monthly'},indent=2))
