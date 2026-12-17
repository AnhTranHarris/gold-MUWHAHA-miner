"""Original March native fixture exercises nonempty older source teachers."""
from pathlib import Path
W=Path(__file__).resolve().parent
p=W/'test_h06r4t_event_active.py';s=p.read_text().replace('engine_aovl_h06r4t_event.so','engine_aovl_h06r4u_event.so')
mark=' live4t=R61FillConsumer(new,h,quote_tape,month,n)';assert s.count(mark)==1
s=s.replace(mark,mark+"\n from h06r4v_event_connection import LedgerEventConsumer\n live4u=LedgerEventConsumer(new,h,quote_tape,month,n,live4t,live4r.source.race.trace)")
mark='cs,cr,_=connect_h06r4u_native(rec,o);ls,lr,_=connect_h06r4v_native(cr,r99,trace)';assert s.count(mark)==1
s=s.replace(mark,'cs,cr,_=live4u.connect(rec,o);ls,lr,report4v=live4u.connect_ledger(cr,r99,trace)')
mark=" report.update(status='PASS_ACTIVE_R61_FILL_NATIVE'";assert s.count(mark)==1
s=s.replace(mark," assert report4v['nonzero_teacher_paths']>0 and report4v['recipient_lanes']==30 and report4v['recipient_origins']==54\n report.update(ledger=report4v,status='PASS_ACTIVE_R61_LEDGER_NATIVE'")
s=s.replace('h06r4t_event_active_receipt.json','h06r4v_event_active_receipt.json')
exec(compile(s,str(p),'exec'))
