"""Check original and compact executions; no performance metric may silently drift."""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
def pair(suffix):
    r=D/('qc_reference'+suffix);c=D/('qc_candidate'+suffix)
    a,b=(json.loads((x/'receipt.json').read_text()) for x in (r,c))
    timing=[a.pop('elapsed_s'),b.pop('elapsed_s')]
    stats=b.pop('source_compact')
    assert a==b, 'native receipt mismatch'
    x,y=(json.loads((z/'source_trace.json').read_text()) for z in (r,c))
    for traces in (x,y):
        for v in traces.values():v.pop('callback_seconds')
    assert x==y,'source packet mismatch'
    assert (r/'trades.csv').read_bytes()==(c/'trades.csv').read_bytes(),'trade journal mismatch'
    assert a['coverage']['complete'] and a['complete']
    assert a['external_offer_rows_supplied']==0
    p=json.loads((c/'progress.json').read_text())
    return dict(quotes=a['quotes'],offers=a['offers'],entries=a['entries'],closed_trades=p['closed_trades'],
                net_cash_usd=round(p['balance_cents']/100-100000,2),
                elapsed_s=timing,quotes_per_second=[round(a['quotes']/t,2) for t in timing],
                identical_native_receipt=True,identical_journal=True,
                trace_packet_count=sum(v['calls'] for k,v in x.items() if k.startswith('v')),
                trace_methods=len(x),traces=x,
                avoided_source_bytes=stats['avoided_history_appends']*stats['quote_bytes'],
                avoided_teacher_copy_bytes=stats['avoided_teacher_slice_quotes']*stats['quote_bytes'],
                native_stats=stats,rolling120=a['rolling120'],
                learning=a['rolling120_learning'])
q1=pair('');q2=pair('_fulltrace')
assert q2['traces']['v20.bound_stage']['calls']>0
assert q2['traces']['learning.final_coefficients']['calls']>0
doc=dict(status='January engineering qualification only; not promoted to live or monthly execution',
          date='2026-12-17',parent_commit='51614347415394b227c63b1b1dd60981257f5757',
          engine_sha256=hashlib.sha256((D/'engine_source_compact.so').read_bytes()).hexdigest(),
          rolling_book_window_ms=120000,source_history_view_stages=list(range(12,22)),
          v20_prefix_slots_per_array=1025,run1=q1,run2=q2)
(D/'qualification.json').write_text(json.dumps(doc,indent=2)+'\n')
print(json.dumps({k:{a:v[a] for a in ('quotes','offers','entries','closed_trades','net_cash_usd','elapsed_s','trace_packet_count','avoided_teacher_copy_bytes')} for k,v in [('run1',q1),('run2',q2)]},indent=2))
