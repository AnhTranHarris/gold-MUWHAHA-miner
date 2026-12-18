"""Compare the saved parent, direct state candidate, and the complete projection candidate."""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
def read(p,n):return json.loads((p/n).read_text())
def compare(a,b,trace=False):
 x,y=read(a,'receipt.json'),read(b,'receipt.json')
 tx,ty=x.pop('elapsed_s'),y.pop('elapsed_s')
 stat={k:y.pop(k) for k in ('policy_stream','projection') if k in y}
 dx,dy=(r.pop('policy_delta') for r in (x,y))
 assert {k:v for k,v in dx.items() if k!='oracle_comparisons'}=={k:v for k,v in dy.items() if k!='oracle_comparisons'}
 assert x==y,'lifecycle/native receipt changed'
 assert (a/'trades.csv').read_bytes()==(b/'trades.csv').read_bytes(),'trade journal changed'
 assert y['coverage']['complete'] and y['complete'] and y['external_offer_rows_supplied']==0
 z=read(b,'progress.json')
 out=dict(quotes=y['quotes'],offers=y['offers'],entries=y['entries'],settled=z['closed_trades'],net_cash_usd=round(z['balance_cents']/100-100000,2),
          elapsed_s=[tx,ty],quotes_per_second=[round(y['quotes']/t,2) for t in (tx,ty)],speed_ratio=tx/ty,
          native_receipt_equal=True,trade_journal_equal=True,trade_journal_sha256=hashlib.sha256((b/'trades.csv').read_bytes()).hexdigest(),**stat)
 if trace:
  u,v=(read(p,'source_trace.json') for p in (a,b))
  for t in (u,v):
   for h in t.values():h.pop('callback_seconds')
  assert u==v,'source prediction or adaptive coefficient drift'
  out['source_packets']=sum(h['calls'] for k,h in u.items() if k.startswith('v'))
  out['adaptive_coefficients']=u['learning.final_coefficients'];out['source_trace_equal']=True
  for obj in stat.values():
   for k,val in obj.items():
    if k.endswith('_checks'):assert val==obj[k.replace('_checks','_calls')]>0
 else:
  for obj in stat.values():
   for k,val in obj.items():
    if k.endswith('_checks'):assert val==0
 return out
r=dict(date='2026-12-17',parent_commit='e49862c201b2facc839193640c7e63cfc17bce21',
       status='January engineering QC only; no full-month or live qualification',
       v6_policy_variants=16,v7_policy_variants=24,
       parity30k=compare(D.parent/'policy_delta/qc_parity30k',D/'qc30k',True),
       benchmark100k=compare(D/'qc_parent100k',D/'qc_candidate100k'),
       synthetic_stream_test=(D.parent/'policy_stream/test_results.log').read_text().strip(),
       synthetic_projection_test=(D/'test_results.log').read_text().strip(),
       engine_sha256=hashlib.sha256((D/'engine_policy_projection.so').read_bytes()).hexdigest(),
       limitations=['Original V9–V11 policy routines remain unchanged and may still replay later-bundle matrices; projection packing alone was replaced.',
       'Projection caches hold compact source-policy ABI columns for at most two source bundles, not additional operational ledger records.',
       'Multi-bundle test is synthetic; only January real-quote lifecycle has been qualified.',
       'No profit-performance improvement or deployment approval follows from numeric parity.'])
r['benchmark100k']['population_estimated_hours']=[round(71794750/q/3600,2) for q in r['benchmark100k']['quotes_per_second']]
(D/'qualification.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2))
