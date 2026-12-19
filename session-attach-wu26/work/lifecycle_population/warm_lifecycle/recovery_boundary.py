"""A bounded native recovery witness, not a serialized trading runtime.

The reconciliation gate performs no broker actions and refuses ambiguous
position/ticket/account data. A full native restore or verified replay plus
authenticated broker reconciliation is still mandatory before execution.
"""
import ctypes as C
import hashlib,json
import numpy as np
from collections import Counter

HEADER=('version','frontier','open_count','utc_ms','bid_cents','ask_cents','native_rows','start')
POSITION=('engine_id','fill_ordinal','side','units_001_lot','entry_ms','entry_price_cents','phase','request_ordinal','request_ms','due_ms','session_flatten_ms','act7','act9','target','floor','high_mark','low_mark','peak_ordinal','protect','hold_anchor')
ACCOUNT=('balance_cents','peak_cents','min_equity_cents','max_dd_cents','max_dd_pct','min_balance_cents','min_free_margin_cents','min_margin_level','max_margin_cents','max_open_positions','quote_count')

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

class BoundaryCapture:
    def __init__(self,scope):
        self.scope_sha256=digest(scope);self._fn=None
    def read(self,lib,h,end):
        if self._fn is None:
            self._fn=lib.hg_recovery_boundary_v1
            self._fn.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int];self._fn.restype=C.c_int
        head=np.empty(8,'i8');pos=np.empty((1,20),'i8');acc=np.empty(11,'f8')
        if not self._fn(h,head.ctypes.data,pos.ctypes.data,acc.ctypes.data,1):raise RuntimeError('unavailable native recovery boundary')
        meta=dict(zip(HEADER,map(int,head)))
        if meta['version']!=1 or meta['frontier']!=end or not 0<=meta['open_count']<=1 or not np.isfinite(acc).all():raise RuntimeError('native checkpoint boundary mismatch')
        record=dict(meta=meta,positions=[dict(zip(POSITION,map(int,p))) for p in pos[:meta['open_count']]],account=dict(zip(ACCOUNT,map(float,acc))),scope_sha256=self.scope_sha256,native_restore=False,broker_authority=False)
        record['sha256']=digest(record)
        return record
    def verify_previous(self,witness,progress):
        if witness.verified or progress['received']<witness.ordinal:return
        old=witness.old.get('recovery_boundary')
        if old is None:raise RuntimeError('prior checkpoint has no native position witness')
        if old!=progress['recovery_boundary']:raise RuntimeError('native recovery boundary mismatch')

def reconcile(snapshot,expected_identity,observed,confirmed_tickets):
    """Compare a broker observation to independently confirmed execution IDs.
    Positions must originate in a durable authenticated broker acknowledgement,
    not from matching direction/price heuristics or simulation. Read-only gate.
    """
    issues=[]
    body={k:v for k,v in snapshot.items() if k!='sha256'}
    if snapshot.get('sha256')!=digest(body):issues.append('checkpoint_integrity')
    if not isinstance(expected_identity,dict) or not all(expected_identity.get(k) for k in ('broker_server','account_id','symbol')) or observed.get('identity')!=expected_identity:issues.append('account_or_symbol_mismatch')
    if not isinstance(observed.get('utc_ms'),int) or observed['utc_ms']<snapshot['meta']['utc_ms']:issues.append('stale_broker_observation')
    if not observed.get('complete_position_and_order_snapshot'):issues.append('incomplete_broker_observation')
    if observed.get('balance_cents')!=snapshot['account']['balance_cents']:issues.append('broker_balance_mismatch')
    expected={}
    for p in snapshot['positions']:
        t=confirmed_tickets.get(str(p['engine_id']))
        if not t or not t.get('ticket') or t.get('identity')!=expected_identity or any(not isinstance(t.get(k),int) for k in ('side','units_001_lot','entry_ms','entry_price_cents')):
            issues.append('unconfirmed_broker_ticket');continue
        if t['ticket'] in expected:issues.append('duplicate_confirmed_ticket')
        expected[t['ticket']]=(p,t)
    actual=observed.get('positions',[])
    counts=Counter(p.get('ticket') for p in actual)
    if None in counts or any(n!=1 for n in counts.values()):issues.append('duplicate_or_missing_broker_ticket')
    if set(counts)!=set(expected):issues.append('unmatched_broker_positions')
    for p in actual:
        if p.get('ticket') not in expected:continue
        native,t=expected[p['ticket']]
        for k in ('side','units_001_lot'):
            if p.get(k)!=native[k] or t.get(k)!=native[k]:issues.append('position_'+k+'_mismatch')
        for k in ('entry_ms','entry_price_cents'):
            if p.get(k)!=t.get(k):issues.append('broker_'+k+'_mismatch')
        if native['request_ordinal']>=0 or native['request_ms']>=0:issues.append('pending_native_exit_requires_broker_reconciliation')
    if observed.get('pending_orders')!=[]:issues.append('pending_or_unknown_broker_orders')
    return dict(position_reconciliation_passed=not issues,issues=sorted(set(issues)),execution_authorized=False,native_restore=False)
