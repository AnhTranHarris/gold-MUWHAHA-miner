"""Original protected 60k fixture with native 4R event loop callback."""
from pathlib import Path
W=Path(__file__).resolve().parent
s=(W/'test_h06r4r_native.py').read_text()
# Source replacement is additive, original fixture source is immutable.
assert s.count('engine_aovl_pretraining_lifecycle.so')==1
s=s.replace('engine_aovl_pretraining_lifecycle.so','engine_aovl_h06r4r_event.so')
mark='activate(new,h);candidate=run(new,h,k,n);exact_run(baseline,candidate)'
assert s.count(mark)==1
s=s.replace(mark,'''activate(new,h)
 from h06r4r_event_consumer import EventConsumer, EconomicSource, RaceSource
 live4r=EventConsumer(new,h,EconomicSource(RaceSource(raw/'month02.bin',month)),retain_witness=True)
 try: candidate=run(new,h,k,n)
 except Exception: print('native event error',live4r.error,flush=True);raise
 exact_run(baseline,candidate)
 print('native quote-event callbacks',live4r.calls,flush=True)''')
mark0=' prior4r=EconomicSource(';assert s.count(mark0)==1
s=s.replace(mark0," event_handoff=live4r.connect_matured(receiver)\n prior4r=EconomicSource(")
mark=' st1=np.empty_like(st);o1=np.empty_like(o);d1=np.empty_like(d);';assert s.count(mark)==1
s=s.replace(mark,''' event_report=live4r.receipt();event_report.update(live4r.compare_matured(receiver));event_report['matured_handoff']=event_handoff;live4r.close()
 assert event_report['recipient_lanes']==30 and event_report['book_sides']==6 and event_report['native_quote_callbacks']>0 and event_report['matured_recipient_lanes']==30
 assert event_report['native_bank_reads']==0 and not event_report['fit_called']
'''+mark)
mark=" (W/'h06r4r_native_receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result),flush=True)";assert s.count(mark)==1
s=s.replace(mark," result.update(status='PASS_NATIVE_QUOTE_EVENT_4R',event_consumer=event_report);(W/'h06r4r_event_native_receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result),flush=True)")
exec(compile(s,str(W/'test_h06r4r_native.py'),'exec'))
