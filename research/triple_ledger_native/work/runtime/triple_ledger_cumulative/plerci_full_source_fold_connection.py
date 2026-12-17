"""Complete remaining earlier-month source-only deferred learner arguments.
Each month runs independently to release the full source matrix. No fitting.
"""
import json,sys,gc
from pathlib import Path
from plerci01_03_connection import source_arguments
from plerci_recovery_connection import historical_arguments
from plerci_source_capital_sequence_teachers import original_capital_sequence_bindings
from plerci_opportunity_teacher_connection import source_bindings
W=Path(__file__).resolve().parent

def bind_fold(m):
    r=[]
    def use(name,fn,*args):
        b,s=fn(*args);r.append(dict(mechanism=name,**s));print(json.dumps(r[-1]),flush=True);del b;gc.collect()
    if m!=3:
        for kind in (('state','geometry','budget','shock') if m<=4 else ('shock',)):use('PLERCI01-03',source_arguments,m,kind)
    if m==2 or m>=6:use('PLERCI04-07',historical_arguments,m)
    if m==2 or m>=5:use('PLERCI08-11',original_capital_sequence_bindings,m)
    if m>=5:
        for kind in ('opportunity','wait'):use('PLERCI11-12',source_bindings,m,kind)
    (W/f'plerci_remaining_fold_{m:02}_receipt.json').write_text(json.dumps(dict(forward_month=m,records=r,fit_called=False,authority_changed=False),indent=2)+'\n')
    return r
if __name__=='__main__':bind_fold(int(sys.argv[1]))
