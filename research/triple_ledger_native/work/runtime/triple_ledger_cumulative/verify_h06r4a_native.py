import json, numpy as np
from h06r_cycles123_connection import Cycle123Receiver, freeze, W
from h06r4a_native_connection import GridReceiver, NA, POLICIES, sha
from pathlib import Path
raw=W.parent/'tl_range05_scratch/raw/month02.bin'
pins={Path(n).name:h for h,n in (line.split() for line in (W/'original_hft/HybridGate_ENTRY_FREEZE_V21_20261128/audit/RAW_QUOTES.sha256').read_text().splitlines())};assert sha(raw)==pins[raw.name]
q=np.memmap(raw,freeze.Q,'r');front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness'); receiver=GridReceiver(front); result=receiver.connect(); bindings=0; checks=0
cut=int(front.q['t'][-1])+1
# This prefix is a connection witness, not an original full-month fitting partition.
for key,h in receiver.lanes.items():
    a=receiver.deferred(key,cut,cut); assert len(a['fits'])==4;bindings+=len(a['fits'])+1
    if h['packets']:
        first=min(front.q['t'][p['meta']['ready']] for p in h['packets']); assert not len(receiver.deferred(key,int(first),int(first))['data'][0])
for p in receiver.packets.values():
    f=p['meta']['fill'];end=p['end'];x,o,g,v,rq=p['signed'];ok=v!=NA
    assert np.all(f+rq[ok]+1<=end); assert np.all(f+o[o>0]<=end)
    if p['meta']['book']!=0:
        assert p['reference_domain']=='matured_virtual_comparator'
        if p['reference_known']:assert f+p['reference_request']+1==p['meta']['exit']
    # Verify actual executable signed cash on every known original action.
    ix=f+rq[ok]+1; actual=front.q['b'][f]-front.q['a'][ix]-2 if p['meta']['side'] else front.q['b'][ix]-front.q['a'][f]-2
    np.testing.assert_array_equal(actual,v[ok]);checks+=len(ix)
    np.testing.assert_array_equal(p['objective'][3][ok],-v[ok] if p['meta']['book']==2 else v[ok])
policy_rows=0
for key,h in receiver.lanes.items():
    args=receiver.calibration_arguments(key,cut,int(front.q['t'][0])); assert len(args['policies'])==25
    for row in args['policy_evaluator'](receiver.bank,receiver.gates):
        assert row['reference_domain'] in ('actual_observed_request','matured_virtual_comparator');policy_rows+=1
result.update(frozen_policy_evidence_rows=policy_rows,deferred_original_bindings=bindings,executable_cash_checks=checks,raw_sha256=pins[raw.name],month=front.month,quote_frontier=front.cutoff,reference_bank_only=True,full_month_fit_population=False,ordinary_cumulative_replayed=False)
assert result['recipient_origins']==54 and result['recipient_lanes']==30 and result['known_actions']>0
(W/'h06r4a_native_connection_receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
