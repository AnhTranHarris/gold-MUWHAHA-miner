"""Exercise the complete state consumer with explicit empty contract states.
No trained native state, coefficients, calibration optimization or new authority.
Separate interface test, never a native model performance result.
"""
from pathlib import Path
import ast
W=Path(__file__).resolve().parent
p=W/'test_h06r4w_event_native.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);s=env['s']
s=s.replace('from h06r4w_event_connection import MemoryEventConsumer','from h06r4w_runtime_connection import CompleteMemoryConsumer').replace('live4u=MemoryEventConsumer(','live4u=CompleteMemoryConsumer(')
mark=' live4u=CompleteMemoryConsumer(new,h,raw/\'month02.bin\',month,n,live4t,live4r.source.race.trace)';assert s.count(mark)==1
s=s.replace(mark,mark+"""
 from h06r4w_event_dispatch import MemoryState
 from h06r4v_event_connection import FitIdentity,LANES,MappingProxyType
 for key in LANES:
  for origin,t in [('own',key[:2]),('peer',key[2:])]:
   if t[0]<0:continue
   i=FitIdentity('native',key,origin,t,'memory',month,0)
   live4u.bind_memory_bank(MemoryState(i,None,MappingProxyType({}),MappingProxyType({'loss':None,'profit':None})))
 assert len(live4u.memory_banks)==54
""")
mark=' from h06r4w_event_dispatch import connect_observed_bindings\n report4w.update(connect_observed_bindings(mr))';assert s.count(mark)==1
s=s.replace(mark,"""
 assert report4w['native_advisory_paths']>0 and report4w['native_bank_reads']>0
 lanes=set();coords=0
 for p in mr.cache.values():
  if p is None:continue
  for lane,a in p['native_memory_advisory'].items():
   lanes.add(lane);assert a['choice']==-1 and np.all(a['scores']==-1e9)
   np.testing.assert_array_equal(a['memory'],p['observed_memory']);coords+=8
   assert a['grade']['request']==int(p['native_inputs']['r'][0])
 assert len(lanes)==54
 report4w.update(empty_interface_only=True,empty_state_recipient_origins=len(lanes),empty_state_memory_coordinates=coords,trained_native_states=0)
""")
s=s.replace("status='PASS_NATIVE_MEMORY_EVENT_4W'","status='PASS_4W_EMPTY_STATE_INTERFACE_RUNTIME'").replace('h06r4w_event_candidate_receipt.json','h06r4w_empty_state_runtime_receipt.json')
exec(compile(s,str(W/'test_h06r4r_native.py'),'exec'))
