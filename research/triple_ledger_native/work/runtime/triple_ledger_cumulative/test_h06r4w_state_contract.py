"""State validator contract tests, not fitted-model performance tests."""
from h06r4w_runtime_connection import CompleteMemoryConsumer,validate_native_state
from h06r4w_event_dispatch import MemoryState
from h06r4w_chronological_dispatch import MemoryContractSource,source_fold
from h06r4v_event_connection import FitIdentity,TeacherIdentity,TeacherState,LANES,MappingProxyType
from dataclasses import replace
from pathlib import Path
import json
W=Path(__file__).resolve().parent;raw=W.parent/'tl_range05_scratch/raw'
# Use genuine frozen original source state, never recast it as native.
src=MemoryContractSource(raw/'month02.bin',2);prior=MemoryContractSource(raw/'month01.bin',1)
_,_,reference=source_fold(src,prior,None,0)
reference=replace(reference,gates=MappingProxyType(src.gates['memory']))
def reject(state,month):
    try:validate_native_state(state,month)
    except ValueError:return 1
    raise AssertionError('invalid memory state accepted')
rejected=reject(reference,2);identities=0
# A deliberately empty interface-only cold-start record exercises the positive
# validator path without fabricating any coefficient or claiming fitted state.
for key in LANES:
    for origin,t in [('own',key[:2]),('peer',key[2:])]:
        if t[0]<0:continue
        i=FitIdentity('native',key,origin,t,'memory',2,0)
        empty=MemoryState(i,None,MappingProxyType({}),MappingProxyType({'loss':None,'profit':None}))
        assert validate_native_state(empty,2)==(key,origin);identities+=1
        rejected+=reject(replace(empty,identity=replace(i,teacher=(t[0],1-t[1]))),2)
        rejected+=reject(replace(empty,identity=replace(i,month=3)),3)
        rejected+=reject(replace(empty,gates=None),2)
        rejected+=reject(replace(empty,identity=replace(i,domain='source')),2)
assert identities==54
receipt=dict(status='PASS_4W_STATE_INTERFACE',native_identity_contracts=identities,invalid_states_rejected=rejected,fit_called=False,coefficients_fabricated=False,positive_tests='empty interface-only cold-start record; no trained native states installed')
(W/'h06r4w_state_contract_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
