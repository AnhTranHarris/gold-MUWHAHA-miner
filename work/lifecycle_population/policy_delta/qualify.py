"""Verify policy equivalence using the saved compact parent and direct V8 oracle."""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
def receipt(p):return json.loads((p/'receipt.json').read_text())
def pair(a,b,trace=False):
    x,y=receipt(a),receipt(b)
    timing=[x.pop('elapsed_s'),y.pop('elapsed_s')]
    stat=y.pop('policy_delta')
    assert x==y,'native/lifecycle receipt drift'
    assert (a/'trades.csv').read_bytes()==(b/'trades.csv').read_bytes(),'settlement journal drift'
    assert y['coverage']['complete'] and y['complete'] and y['external_offer_rows_supplied']==0
    out=dict(quotes=y['quotes'],offers=y['offers'],entries=y['entries'],
             settled=json.loads((b/'progress.json').read_text())['closed_trades'],
             net_cash_usd=round(json.loads((b/'progress.json').read_text())['balance_cents']/100-100000,2),
             elapsed_s=timing,quotes_per_second=[round(y['quotes']/t,2) for t in timing],
             native_receipt_equal=True,trade_journal_equal=True,
             native_delta_stats=stat,avoided_replay_policy_steps=16*(stat['avoided_full_prefix_rows']-stat['committed_rows']))
    if trace:
        x,y=(json.loads((p/'source_trace.json').read_text()) for p in (a,b))
        for t in (x,y):
            for v in t.values():v.pop('callback_seconds')
        assert x==y,'source or learned-state mismatch'
        assert stat['calls']==stat['oracle_comparisons']>0
        out['source_packets']=sum(v['calls'] for k,v in x.items() if k.startswith('v'))
        out['adaptive_coefficients']=x['learning.final_coefficients']
        out['trace_equal']=True
        out['original_v8_policy_fields_compared']=96*stat['oracle_comparisons']
    else:
        assert stat['oracle_comparisons']==0
    return out
a=pair(D.parent/'source_compact/qc_candidate_fulltrace',D/'qc_parity30k',True)
b=pair(D/'qc_reference100k',D/'qc_delta100k')
r=dict(date='2026-12-17',status='January engineering only; no live or full-month qualification',
       parent_commit='c3a0063ba8f5eb2f1382b65aec5bf90002d409aa',
       engine_sha256=hashlib.sha256((D/'engine_policy_delta.so').read_bytes()).hexdigest(),
       synthetic_original_comparison=(D/'test_results.log').read_text().strip(),
       v8_policy_variants=16,parity30k=a,benchmark100k=b)
if (D/'bench_results.log').exists():r['isolated_synthetic_benchmark']=(D/'bench_results.log').read_text().strip()
w=D.parent.parent/'runtime/triple_ledger_cumulative'
r['original_source_sha256']={p:hashlib.sha256((w/p).read_bytes()).hexdigest() for p in ('v8_router.cpp','v8_experts.cpp','original_v6/replay.cpp')}
r['derived_step_header_sha256']=hashlib.sha256((D/'native_overlay/tl_v8_steps_generated.hpp').read_bytes()).hexdigest()
(D/'qualification.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2))
