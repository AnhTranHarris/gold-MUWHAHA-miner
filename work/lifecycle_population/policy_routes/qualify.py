from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
def read(p,n):return json.loads((p/n).read_text())
def compare(a,b,trace=False):
 x,y=read(a,'receipt.json'),read(b,'receipt.json');tx=x.pop('elapsed_s');ty=y.pop('elapsed_s');stats=y.pop('direct_routes')
 for k in ('policy_delta','policy_stream','projection'):
  for z in (x,y):
   z[k]={f:v for f,v in z[k].items() if not f.endswith('_checks') and f!='oracle_comparisons'}
 assert x==y,'native receipt drift'
 assert (a/'trades.csv').read_bytes()==(b/'trades.csv').read_bytes()
 assert y['complete'] and y['coverage']['complete'] and y['external_offer_rows_supplied']==0
 p=read(b,'progress.json')
 out=dict(quotes=y['quotes'],offers=y['offers'],entries=y['entries'],settled=p['closed_trades'],net_cash_usd=round(p['balance_cents']/100-100000,2),
 elapsed_s=[tx,ty],quotes_per_second=[y['quotes']/t for t in (tx,ty)],ratio=tx/ty,
 trade_journal_equal=True,native_receipt_equal=True,direct_routes=stats)
 if trace:
  u,v=(read(p,'source_trace.json') for p in (a,b))
  for t in (u,v):
   for h in t.values():h.pop('callback_seconds')
  assert u==v
  out['source_packets']=sum(h['calls'] for k,h in u.items() if k.startswith('v'));out['trace_equal']=True
  for k in ('v9','v10','v11','union'):assert stats[k+'_checks']==stats[k+'_calls']>0
 return out
r=dict(date='2026-12-17',parent_commit='239f154206908fd7b3de291f0254d23505a9a4fd',status='January engineering and frozen later-bundle source fixtures only',
 parity30k=compare(D.parent/'policy_projection/qc30k',D/'qc_final30k',True),
 benchmark100k=compare(D/'qc_parent100k',D/'qc_candidate100k'),
 frozen_bundle_tests=read(D,'fixture_results.json'),union_benchmark=read(D,'union_benchmark.json'),
 reversal_test=(D/'reversal.log').read_text(),native_sha256=hashlib.sha256((D/'native.so').read_bytes()).hexdigest(),
 original_kernel_sha256=hashlib.sha256((D.parent.parent/'native_profit_baseline/native_routes.cpp').read_bytes()).hexdigest(),
 abi_check=(D/'abi_test.log').read_text().strip(),
       limitations=['Only January real-quote execution qualified; later bundles use archived January source fixtures and synthetic stress inputs.','V9 retains original derived decision arrays; only immutable-prefix repacking/checks removed.','Source cache projections can grow within a bundle; none are new operational trade ledger observations.','Throughput is a single paired run, not a statistical benchmark or full population time.'])
r['benchmark100k']['linear_population_hours']=[71794750/q/3600 for q in r['benchmark100k']['quotes_per_second']]
(D/'qualification.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
