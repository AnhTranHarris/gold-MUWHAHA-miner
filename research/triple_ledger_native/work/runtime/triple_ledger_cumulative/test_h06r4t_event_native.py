"""Focused regression retains all 4R/4S tests and connects original 4T fill trace to 4V."""
from pathlib import Path
import ast
W=Path(__file__).resolve().parent
def unwrap(s,path):
    tree=ast.parse(s);last=tree.body.pop();assert isinstance(last,ast.Expr) and isinstance(last.value,ast.Call) and last.value.func.id=='exec'
    env={'__file__':str(path)};exec(compile(tree,str(path),'exec'),env);return env['s']
s=unwrap((W/'test_h06r4s_event_native.py').read_text(),W/'test_h06r4s_event_native.py')
s=unwrap(s,W/'test_h06r4r_event_native.py')
s=s.replace('engine_aovl_h06r4r_event.so','engine_aovl_h06r4t_event.so')
mark=" live4s=TransferEventConsumer(live4r.source,live4r.journal);live4r.sink=live4s.receive";assert s.count(mark)==1
s=s.replace(mark,mark+"\n from h06r4t_event_connection import R61FillConsumer,verify_downstream\n live4t=R61FillConsumer(new,h,raw/'month02.bin',month,n)")
mark=" live4r.close()";assert s.count(mark)==1
s=s.replace(mark,mark+'''
 r61_trace,r61_receiver,report4t=live4t.connect(book,n-1)
 assert report4t['recipient_lanes']==30 and report4t['recipient_origins']==54 and report4t['matched_matured_links']>0
 for key in r61_receiver.histories:
  assert all(a['own_observed']['teacher']==key[:2] and (a['peer_observed'] is None or a['peer_observed']['teacher']==key[2:]) for a in r61_receiver.event_target_inputs(key,n-1))
 from h06r4u_pretraining import connect_h06r4u_native
 from h06r4v_pretraining import connect_h06r4v_native
 cs,cr,report4u=connect_h06r4u_native(r61_receiver,o)
 ls,lr,report4v=connect_h06r4v_native(cr,source,r61_trace)
 report4t.update(verify_downstream(r61_trace,lr))
 assert report4t['downstream_4v_event_projection_paths']>0
''')
s=s.replace("status='PASS_NATIVE_QUOTE_EVENT_4S',event_consumer=event_report,transfer=event_transfer","status='PASS_NATIVE_FILL_EVENT_4T',event_consumer=event_report,transfer=event_transfer,trace=report4t").replace('h06r4s_event_native_receipt.json','h06r4t_event_native_receipt.json')
exec(compile(s,str(W/'test_h06r4r_native.py'),'exec'))
