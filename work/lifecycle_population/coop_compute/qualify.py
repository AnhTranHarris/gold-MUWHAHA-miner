from pathlib import Path
import json, hashlib
D=Path(__file__).resolve().parent
def read(p,n):return json.loads((p/n).read_text())
def compare(a,b,trace=False):
 x,y=read(a,'receipt.json'),read(b,'receipt.json');tx=x.pop('elapsed_s');ty=y.pop('elapsed_s');stats=y.pop('coop_compute')
 for k in ('policy_delta','policy_stream','projection','direct_routes'):
  for z in (x,y):
   z[k]={f:v for f,v in z[k].items() if not f.endswith('_checks') and f!='oracle_comparisons'}
 assert x==y,'native receipt drift'
 assert (a/'trades.csv').read_bytes()==(b/'trades.csv').read_bytes()
 assert y['complete'] and y['coverage']['complete'] and y['external_offer_rows_supplied']==0
 p=read(b,'progress.json')
 out=dict(quotes=y['quotes'],offers=y['offers'],entries=y['entries'],settled=p['closed_trades'],net_cash_usd=round(p['balance_cents']/100-100000,2),elapsed_s=[tx,ty],quotes_per_second=[y['quotes']/t for t in (tx,ty)],ratio=tx/ty,trade_journal_equal=True,native_receipt_equal=True,coop_compute=stats)
 if trace:
  u,v=(read(p,'source_trace.json') for p in (a,b))
  for t in (u,v):
   for h in t.values():h.pop('callback_seconds')
  assert u==v
  out['source_packets']=sum(h['calls'] for k,h in u.items() if k.startswith('v'));out['trace_equal']=True
 return out
r=dict(date='2026-12-17',parent_commit='4413604b74eabd382dbd1e250b5f42c4116cc769',status='January quote engineering plus frozen later-bundle source fixtures; not production qualification',parity30k=compare(D.parent/'policy_routes/qc_final30k',D/'qc30k',True),benchmark100k=compare(D/'parent100k',D/'candidate100k'),fixtures=read(D,'fixtures.json'),native_sha256=hashlib.sha256((D/'native.so').read_bytes()).hexdigest(),limitations=['The 30k timing includes extra per-call parity and concurrent fixture testing; not a throughput comparison.','The 100k benchmark is a single serial paired run on the same host, including initialization.','No later-month account replay, profitability improvement, or MT5 walk-forward qualification claimed.','Original cold-start fallbacks remain as pinned; later months use their own frozen models.'])
r['benchmark100k']['linear_population_hours']=[71794750/q/3600 for q in r['benchmark100k']['quotes_per_second']]
if (D/'component_benchmark.json').exists():r['component_benchmark']=read(D,'component_benchmark.json')
r['settings']={k:read(D/'candidate100k','receipt.json')[k] for k in ('starting_capital','lot','positions','exit_policy','profit_weight','loss_entry_authority','rolling120')}
(D/'qualification.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
