"""Focused ordinary native path: run unchanged engine through execution parity,
then exercise R5 capture before other unrelated receiver families. No fitting.
"""
from pathlib import Path
import json,os
W=Path(__file__).resolve().parent
p=W/'run_triple_ledger.py';s=p.read_text()
mark='     book_inputs=runtime.learners(ids)\n';assert s.count(mark)==1
s=s.replace(mark,mark+'''     from r5_family_connection import Family
     family=Family();family.capture(new,h,book_inputs,n-1);family.capture_probes(new,h,q,n-1)
     witness=output/'r5_family_native_witness.npz'
     proof=family.publish(witness,month,n-1,False,source_tape)
     proof.update(month=month,quotes=n,closed=int(candidate[2][1]),execution_parity=True,focused_only=True,full_cumulative_replay=False)
     (output/'r5_family_native_receipt.json').write_text(json.dumps(proof,indent=2)+'\\n');print(json.dumps(proof),flush=True)
     return proof
''')
ns={'__file__':str(p),'__name__':'r5_focused_ordinary'};exec(compile(s,str(p),'exec'),ns)
ns['run_month'](1,12000)
