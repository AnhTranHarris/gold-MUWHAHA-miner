"""Independent WU31 decode + real received guard continuation QC."""
import argparse,ctypes as C,json,sqlite3,hashlib,copy
from pathlib import Path
import numpy as np
from warm_lifecycle import component_checkpoint as entry,lifecycle_checkpoint as life,downstream_owner_checkpoint as owner
from warm_lifecycle.storage_checkpoint import sha,verify_file
from warm_lifecycle.recovery_boundary import digest
from warm_lifecycle.pending_exit_contract import classify
p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--control',type=Path,required=True);p.add_argument('--binary',type=Path,required=True);p.add_argument('--actual-guard',action='store_true');a=p.parse_args()
r=a.run;lib=C.CDLL(str(a.binary.resolve()));scope=digest(json.loads((r/'restart_scope.json').read_text()));checks=json.loads((r/'downstream_recovery_receipt.json').read_text());assert len(checks)==2
for item in checks:
    end=item['frontier'];assert item['exact'] and item['quote_advances']==0
    for tag in ('actual','corrective'):
        b=item[tag]['boundary'];assert b['scope_sha256']==scope and b['sha256']==digest({k:v for k,v in b.items() if k!='sha256'})
        for kind,module in [('position',entry),('lifecycle',life)]:
            path=r/f'wu31_{tag}_{kind}_{end}.bin';data,m=entry.load(path,scope);assert m==item[tag]['states'][kind]
            _,verify,_=module.bindings(lib);b=C.create_string_buffer(data,len(data));st=(C.c_int64*len(module.NAMES))()
            assert verify(b,len(data),m['stats']['native_rows'],st) and dict(zip(module.NAMES,st))==m['stats']
            assert not verify(b,len(data)-1,m['stats']['native_rows'],st)
    path=r/f'wu31_downstream_{end}.gz';m=item['python'];assert m['scope_sha256']==scope and sha(path)==m['sha256'] and sha(path,True)==m['canonical_sha256']
    d,g=owner.load(path,end);assert len(d)==14 and len(g)==6
    with sqlite3.connect(f'file:{(r/f"wu31_hold_journal_{end}.sqlite").resolve()}?mode=ro',uri=True) as db:
        want=owner.journal_digest(db);assert db.execute('PRAGMA quick_check').fetchone()==('ok',) and want==(item['hold_journal']['sha256'],item['hold_journal']['rows'])
    try:owner.load(path,end+1)
    except ValueError:pass
    else:raise AssertionError('wrong frontier')
    print(json.dumps(dict(frontier=end,independent_native_pair=True,independent_python_owners=len(d),journal_counts=want[1],elapsed_s=item['elapsed_s'])))
with np.load(r/'native_outputs.npz') as x,np.load(a.control/'native_outputs.npz') as y:
    assert x.files==y.files
    eq={k:bool(np.array_equal(x[k],y[k],equal_nan=True)) for k in x.files}
    guard=x['hft_meta'][x['hft_meta'][:,0]==6].tolist()
assert all(eq.values()),eq
assert (r/'trades.csv').read_bytes()==(a.control/'trades.csv').read_bytes()
rr=json.loads((r/'receipt.json').read_text());cc=json.loads((a.control/'receipt.json').read_text())
out=dict(native_arrays_exact=len(eq),trades_exact=True,full_downstream_receipts_exact=rr['ln']==cc['ln'],actual_guard_qualified=False,whole_runtime_restore=False)
if not a.actual_guard:
    assert out['full_downstream_receipts_exact']
    assert (r/'hft08_guard_trace.bin').read_bytes()==(a.control/'hft08_guard_trace.bin').read_bytes()
    out['guard_trace_exact']=True
else:
    assert len(guard)==1
    _,trade,fill,side,request,*_=guard[0]
    before,after=[v['actual']['boundary'] for v in checks]
    b=before['positions'][0];p=after['positions'][0]
    assert b['engine_id']==p['engine_id']==trade and b['fill_ordinal']==p['fill_ordinal']==fill and b['request_ordinal']==-1
    assert p['request_ordinal']==request and after['meta']['frontier']==request+1
    import csv
    with (r/'trades.csv').open() as f:tr=[row for row in csv.DictReader(f) if int(row['id'])==trade]
    assert len(tr)==1 and int(tr[0]['exit_ordinal'])==request+1
    assert rr['ln']['hft08_active_guard']['native_exit_requests']==1
    # Simulated contract tests only, using the actual recovered pending
    # request. These are not broker observations or trade authority.
    ident=dict(broker_server='FIXTURE',account_id='FIXTURE',symbol='XAUUSD')
    conf=dict(identity=ident,engine_id=trade,fill_ordinal=fill,request_ordinal=request,side=side,units_001_lot=p['units_001_lot'],ticket='fixture-ticket',durable_close_intent_id='fixture-intent')
    obs=dict(identity=ident,complete_position_order_deal_snapshot=True,utc_ms=after['meta']['utc_ms'],positions=[dict(ticket='fixture-ticket',side=side,units_001_lot=p['units_001_lot'])],pending_orders=[],close_deals=[])
    res=classify(after,ident,obs,conf);assert res['state']=='AWAITING_BROKER_CONFIRMATION' and not res['auto_retry_authorized']
    settled=copy.deepcopy(obs);settled['positions']=[];settled['utc_ms']=int(tr[0]['exit_ms']);settled['close_deals']=[dict(ticket='fixture-ticket',durable_close_intent_id='fixture-intent',kind='close',units_001_lot=p['units_001_lot'],deal_id='fixture-deal',utc_ms=settled['utc_ms'])]
    assert classify(after,ident,settled,conf)['state']=='BROKER_CLOSE_EVIDENCE_MATCHED'
    for change in ('missing','duplicate','wrong_ticket','partial','stale','order'):
        z=copy.deepcopy(settled)
        if change=='missing':z['close_deals']=[]
        if change=='duplicate':z['close_deals']*=2
        if change=='wrong_ticket':z['close_deals'][0]['ticket']='wrong'
        if change=='partial':z['close_deals'][0]['units_001_lot']=0
        if change=='stale':z['utc_ms']=p['request_ms']-1
        if change=='order':z['pending_orders']=[{}]
        assert classify(after,ident,z,conf)['state']=='BLOCKED'
    out.update(actual_guard_qualified=True,guard_request=request,settlement=request+1,trade=trade,broker_reconciliation_fixture_cases=8,authenticated_broker_reconciliation=False,guard_stats=rr['ln']['hft08_active_guard'])
print(json.dumps(out))
