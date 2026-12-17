"""No-model state schema and invalid state rejection; never fit."""
from dataclasses import replace
from types import MappingProxyType
from h06r4b_native_folds import untrained_states,validate_state,W
import json
s=list(untrained_states(2));assert len(s)==54
n=0
for v in s:
 assert validate_state(v,2)==(v.identity.lane,v.identity.origin)
 for st in [replace(v,identity=replace(v.identity,decision_month=3)),replace(v,identity=replace(v.identity,teacher=(v.identity.teacher[0],1-v.identity.teacher[1]))),replace(v,gates=MappingProxyType(dict(v.gates,cost_joint=10)))]:
  try:validate_state(st,2);raise AssertionError('accepted invalid state')
  except ValueError:n+=1
r=dict(valid_empty_states=len(s),invalid_states_rejected=n,fit_called=False,scope='state contract only; no learned model')
print(json.dumps(r));(W/'h06r4b_state_guard_receipt.json').write_text(json.dumps(r,indent=2))
