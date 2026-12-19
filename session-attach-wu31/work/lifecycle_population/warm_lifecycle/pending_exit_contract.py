"""Read-only pending-exit reconciliation, no MT5 order or execution authority.

A recovered native request is NOT a broker acknowledgement. No retry,
replacement, synthetic settlement, or new entry is permitted on ambiguity.
The caller must supply independently authenticated broker evidence, not a
simulated journal row in production. This module never authenticates it.
"""
from .recovery_boundary import digest

def classify(snapshot,identity,observed,confirmed):
    def result(state,issues=(),deal=None):
        return dict(state=state,issues=sorted(set(issues)),deal=deal,execution_authorized=False,
                    auto_retry_authorized=False,settlement_applied=False,authenticated_broker_verified=False)
    body={k:v for k,v in snapshot.items() if k!='sha256'}
    if snapshot.get('sha256')!=digest(body):return result('BLOCKED',['checkpoint_integrity'])
    positions=snapshot.get('positions',[])
    if len(positions)!=1:return result('BLOCKED',['expected_single_pending_position'])
    p=positions[0];req=p['request_ordinal'];tm=p['request_ms']
    if req<0 or tm<0 or req>=snapshot['meta']['frontier']:return result('BLOCKED',['no_received_exit_request'])
    if not all(identity.get(k) for k in ('broker_server','account_id','symbol')) or observed.get('identity')!=identity or confirmed.get('identity')!=identity:
        return result('BLOCKED',['account_or_symbol_mismatch'])
    if not observed.get('complete_position_order_deal_snapshot') or type(observed.get('utc_ms')) is not int or observed['utc_ms']<max(tm,snapshot['meta']['utc_ms']):
        return result('BLOCKED',['stale_or_incomplete_broker_snapshot'])
    if (confirmed.get('engine_id'),confirmed.get('fill_ordinal'),confirmed.get('request_ordinal'),confirmed.get('side'),confirmed.get('units_001_lot'))!=(p['engine_id'],p['fill_ordinal'],req,p['side'],p['units_001_lot']):
        return result('BLOCKED',['unconfirmed_execution_identity'])
    ticket=confirmed.get('ticket');intent=confirmed.get('durable_close_intent_id')
    if not ticket or not intent:return result('BLOCKED',['missing_confirmed_ticket_or_intent'])
    pos=observed.get('positions');orders=observed.get('pending_orders');deals=observed.get('close_deals')
    if not all(isinstance(a,list) for a in (pos,orders,deals)):return result('BLOCKED',['invalid_broker_payload'])
    if len(pos)>1 or any(x.get('ticket')!=ticket for x in pos):return result('BLOCKED',['unmatched_position'])
    if orders:return result('BLOCKED',['pending_or_unknown_broker_order'])
    if pos:
        if pos[0].get('side')!=p['side'] or pos[0].get('units_001_lot')!=p['units_001_lot']:
            return result('BLOCKED',['position_changed_or_partial_close'])
        if deals:return result('BLOCKED',['close_deal_conflicts_with_open_position'])
        return result('AWAITING_BROKER_CONFIRMATION')
    if len(deals)!=1:return result('BLOCKED',['missing_or_duplicate_close_deal'])
    d=deals[0]
    if (d.get('ticket')!=ticket or d.get('durable_close_intent_id')!=intent or d.get('kind')!='close' or d.get('units_001_lot')!=p['units_001_lot'] or not d.get('deal_id') or type(d.get('utc_ms'))is not int or not tm<=d['utc_ms']<=observed['utc_ms']):
        return result('BLOCKED',['unmatched_or_partial_settlement'])
    # Identification evidence only: native balances/PNL are not replaced by
    # this function. External broker authentication and transactional commit
    # are mandatory before a production supervisor can advance.
    return result('BROKER_CLOSE_EVIDENCE_MATCHED',deal=d['deal_id'])
