"""Original 60k native fixture with additive 4B grid clock and hazard callbacks."""
from pathlib import Path
import ast
W=Path(__file__).resolve().parent;p=W/'test_h06r4o_event_native.py';tree=ast.parse(p.read_text());last=tree.body.pop();assert isinstance(last,ast.Expr) and last.value.func.id=='exec';env={'__file__':str(p)};exec(compile(tree,str(p),'exec'),env);s=env['s']
s=s.replace('engine_aovl_h06r4n_event.so','engine_aovl_h06r4b_event.so')
mark=' live4n=HypothesisEvent(new,h,raw/\'month02.bin\',month,n,states)';assert s.count(mark)==1
s=s.replace(mark,mark+"\n from h06r4b_event_connection import HazardEvent\n live4b=HazardEvent(new,h,raw/'month02.bin',month,n)")
s=s.replace(' h,k=config(new,month,capital,lev,q,f,z,e,entry,1,None);'," print('prepare shadow baseline',flush=True)\n h,k=config(new,month,capital,lev,q,f,z,e,entry,1,None);")
s=s.replace(' h,k=config(old,month,capital,lev,q,f,z,e,entry,4,shadow);'," print('prepare protected baseline',flush=True)\n h,k=config(old,month,capital,lev,q,f,z,e,entry,4,shadow);")
s=s.replace(' h,k=config(new,month,capital,lev,q,f,z,e,entry,4,shadow);'," print('prepare 4B candidate',flush=True)\n h,k=config(new,month,capital,lev,q,f,z,e,entry,4,shadow);")
s=s.replace(' try: candidate=run(new,h,k,n)'," print('begin 4B candidate replay',flush=True)\n try: candidate=run(new,h,k,n)")
s=s.replace("print('native event error',live4r.error,flush=True)","print('native event error',live4r.error,live4b.error,flush=True)")
# Run the observer verification immediately after replay, before other
# expensive matured diagnostic passes. Do not modify inherited receipt files.
mark=' exact_run(baseline,candidate)';assert s.count(mark)==1
s=s.replace(mark,mark+"\n report4b=live4b.verify_natural();print('4B EVENT CHECK',json.dumps(report4b),flush=True)\n (W/'h06r4b_event_observation_receipt.json').write_text(json.dumps(dict(status='PASS_4B_EVENT_OBSERVATIONS_ONLY',**report4b),indent=2))")
# Avoid replacing the earlier 4O policy atlas and receipt.
s='\n'.join(line for line in s.splitlines() if "(W/'h06r4o_native_policy_atlas.json').write_text" not in line)+'\n'
s=s.replace('PASS_4O_NATIVE_FULL_HYPOTHESIS_TRANSFER','PASS_4B_EVENT_OBSERVATIONS_ONLY').replace('full_hypothesis=report4o','full_hypothesis=report4o,hazard=report4b').replace('h06r4o_native_receipt.json','h06r4b_event_native_receipt.json')
exec(compile(s,str(W/'test_h06r4r_native.py'),'exec'))
