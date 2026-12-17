"""Assert the optimized 4E runs preserve every inherited result and all six native teacher sides."""
from pathlib import Path
from collections import defaultdict
import json
W=Path(__file__).resolve().parent
load=lambda name:json.loads((W/name).read_text())
parent=load('ordinary_h06r4d_runtime_m2_30000_receipt.json')
actual=load('ordinary_h06r4e_runtime_m2_30000_receipt.json')
protected=load('h06r4e_active_m2_receipt.json')
assert actual['execution_parity'] and protected['predecessor_execution_parity']
assert not actual['fit_called'] and not actual['authority_changed']
# Ordinary report retains the exact entire parent dictionary, including all
# previous recipient/learning/cash/geometry/protection receipts.
changed=[k for k,v in parent.items() if actual.get(k)!=v]
assert not changed,changed
for r in (actual['h06r4e_runtime'],protected['atlas_runtime']):
    assert r['lanes']==30 and r['recipient_origins']==54 and r['forecast_event_grade_links']>0
    assert r['forecast_event_grade_links']==r['native_forecast_unavailable']
    assert not r['fit_called'] and not r['authority_changed']
for r in (actual['h06r4e_fold'],protected['atlas_fold']):
    assert r['plans']==r['blocked']==54
for r in (actual['h06r4e_reference'],protected['atlas_reference']):
    assert r['bindings']==270 and not r['fit_called']
d=load('h06r4e_runtime_m2_30000_diagnostics.json'); counts=defaultdict(lambda:dict(rows=0,eligible=0,known=0))
for r in d['frozen_scores']:
    # Use just one original forecast challenger for counts, avoiding repeat
    # across five challengers. Recipient identities are distinct observations.
    assert r['available'] and r['sse']>=-1e-7 and r['denominator']>=0
    if r['model']!='actual_base':continue
    k=tuple(r['teacher']);c=counts[k];c['rows']+=1
    if r['target']=='coverage':c['eligible']+=r['denominator']
    if r['target']=='cash':c['known']+=r['denominator']
assert set(counts)=={(b,s) for b in range(3) for s in range(2)}
assert all(c['known']>0 and c['eligible']>=c['known'] for c in counts.values()),counts
assert all(not r['available'] and r['sse'] is None and r['denominator'] is None for r in d['native_scores'])
result=dict(status='PASS_4E_OPTIMIZED_RECEIPT_RECONCILIATION',unchanged_parent_fields=len(parent),changed_parent_fields=changed,ordinary_closed=actual['closed'],ordinary_cash_cents=actual['actual_cash_cents'],protected_closed=protected['closed'],protected_cash_cents=protected['net_cents'],teacher_coverage=[dict(book=b,side=s,**c) for (b,s),c in sorted(counts.items())],native_state_forecasts_available=0,fit_called=False,authority_changed=False)
print(json.dumps(result,indent=2));(W/'h06r4e_optimized_receipt_reconciliation.json').write_text(json.dumps(result,indent=2)+'\n')
