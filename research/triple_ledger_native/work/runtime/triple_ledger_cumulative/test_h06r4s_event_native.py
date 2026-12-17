"""Original focused lifecycle, 4R event-to-learner + 4S native event transfer."""
from pathlib import Path
W=Path(__file__).resolve().parent
s=(W/'test_h06r4r_event_native.py').read_text()
# Existing wrapper is composed without modifying its protected bytes.
mark='live4r=EventConsumer(new,h,EconomicSource(RaceSource(raw/\'month02.bin\',month)),retain_witness=True)';assert s.count(mark)==1
s=s.replace(mark,mark+'''\n from h06r4s_event_connection import TransferEventConsumer
 live4s=TransferEventConsumer(live4r.source,live4r.journal);live4r.sink=live4s.receive''')
mark="event_report['matured_handoff']=event_handoff;live4r.close()";assert s.count(mark)==1
s=s.replace(mark,"""event_report['matured_handoff']=event_handoff
 from h06r4s_pretraining import connect_h06r4s_native
 transfer_source,transfer_receiver,transfer_report=connect_h06r4s_native(source4r,receiver)
 event_transfer=live4s.connect_matured(transfer_receiver);assert event_transfer['recipient_lanes']==30 and event_transfer['recipient_origins']==54 and event_transfer['native_bank_reads']==0
 for key in transfer_receiver.histories:
  assert all(a['request_provenance']=='native_4R_event_to_4S_transfer' and (b is None or b['request_provenance']=='native_4R_event_to_4S_transfer') for _,a,b,_ in transfer_receiver.read(key,n-1))
 live4r.close()""")
# Inner wrapper's result uses the 4R verification as part of the 4S regression.
s=s.replace("status='PASS_NATIVE_QUOTE_EVENT_4R',event_consumer=event_report","status='PASS_NATIVE_QUOTE_EVENT_4S',event_consumer=event_report,transfer=event_transfer").replace('h06r4r_event_native_receipt.json','h06r4s_event_native_receipt.json')
exec(compile(s,str(W/'test_h06r4r_event_native.py'),'exec'))
