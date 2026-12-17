"""Cumulative ordinary event driver with original 4S transfer consumer."""
from pathlib import Path
W=Path(__file__).resolve().parent
src=(W/'run_ordinary_h06r4x_event.py').read_text()
mark=" live4r=EventConsumer(new,h,EconomicSource(RaceSource(source_tape,month)),retain_witness=(os.environ.get('TL_4R_EVENT_AUDIT')=='1'))";assert src.count(mark)==1
src=src.replace(mark,mark+'''\n from h06r4s_event_connection import TransferEventConsumer
 live4s=TransferEventConsumer(live4r.source,live4r.journal);live4r.sink=live4s.receive''')
# Insert handoff immediately after original 4S receiver construction, before
# any downstream H06R consumers. Keep 4R event journal alive until that point.
mark=' live4r.close()';assert src.count(mark)==1;src=src.replace(mark,'')
mark="exec(compile(src,str(path),'exec'),{'__file__':str(path),'__name__':'__main__'})";assert src.count(mark)==1
addition='''mark=" transfer_source,transfer_receiver,result['h06r4s']=connect_h06r4s_native(economic_source,economic_receiver)";assert src.count(mark)==1
src=src.replace(mark,mark+"\\n result['h06r4s_native_event']=live4s.connect_matured(transfer_receiver)\\n live4r.close()")
'''
src=src.replace(mark,addition+mark).replace('ordinary_h06r4x_event_m{month}_{n}_receipt.json','ordinary_h06r4x_event_transfer_m{month}_{n}_receipt.json')
exec(compile(src,str(W/'run_ordinary_h06r4x_event.py'),'exec'),{'__file__':str(W/'run_ordinary_h06r4x_event.py'),'__name__':'__main__'})
