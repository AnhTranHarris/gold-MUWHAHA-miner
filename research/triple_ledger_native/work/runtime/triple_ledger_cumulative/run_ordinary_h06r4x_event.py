"""Run the cumulative original ordinary driver with the new read-only native
4R event callback. Compose the same previous wrapper transformations; do not
rewrite the protected driver or remove any previous consumer.
"""
from pathlib import Path
import ast,os
W=Path(__file__).resolve().parent
path=W/'run_ordinary_h06r4x_observed.py';src=path.read_text();chain=[]
while path.name!='run_ordinary_lifecycle.py':
    chain.append(path.name)
    tree=ast.parse(src);last=tree.body.pop()
    assert isinstance(last,ast.Expr) and isinstance(last.value,ast.Call) and last.value.func.id=='exec'
    c=last.value.args[0];assert c.func.id=='compile'
    env={'__file__':str(path)};exec(compile(tree,str(path),'exec'),env)
    src=env['src'];path=Path(eval(compile(ast.Expression(c.args[1]),str(path),'eval'),env))
    assert path.parent==W and len(chain)<12
assert chain==['run_ordinary_h06r4x_observed.py','run_ordinary_h06r4x_complete_calibration.py','run_ordinary_h06r4x_dispatch.py','run_ordinary_h06r4x.py','run_ordinary_h06r4c_4j.py'],chain
mark='engine_aovl_pretraining_lifecycle.so';assert src.count(mark)==1
src=src.replace(mark,'engine_aovl_h06r4r_event.so')
mark=' candidate=run(new,h,k,n);assert not runtime.errors,runtime.errors;assert not protection.errors,protection.errors;exact_run(baseline,candidate)'
assert src.count(mark)==1
src=src.replace(mark,''' from h06r4r_event_consumer import EventConsumer, EconomicSource, RaceSource
 live4r=EventConsumer(new,h,EconomicSource(RaceSource(source_tape,month)),retain_witness=(os.environ.get('TL_4R_EVENT_AUDIT')=='1'))
 try: candidate=run(new,h,k,n)
 except Exception: print('4R event consumer error',live4r.error,flush=True);raise
 assert not runtime.errors,runtime.errors;assert not protection.errors,protection.errors;exact_run(baseline,candidate)
 print('4R native event callbacks',live4r.calls,flush=True)''')
mark0=" economic_source,economic_receiver,result['h06r4r']=connect_h06r4r_native(race_source,race_receiver)";assert src.count(mark0)==1
src=src.replace(mark0,mark0+"\n result['h06r4r_event_handoff']=live4r.connect_matured(economic_receiver)")
mark=" result['h06r4r_dispatch']['observed_prefix']=h06r4r_dispatch.verify_observed(n-1)";assert src.count(mark)==1
src=src.replace(mark,mark+'''
 result['h06r4r_native_event']=live4r.receipt()
 if live4r.events is not None:result['h06r4r_native_event'].update(live4r.compare_matured(economic_receiver))
 live4r.close()
''')
mark='ordinary_h06r4x_observed_m{month}_{n}_receipt.json';assert src.count(mark)==1
src=src.replace(mark,'ordinary_h06r4x_event_m{month}_{n}_receipt.json')
exec(compile(src,str(path),'exec'),{'__file__':str(path),'__name__':'__main__'})
