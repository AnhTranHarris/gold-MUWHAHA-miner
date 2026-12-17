"""One genuine February source/native integration witness; no fit or selection."""
import json, inspect, ast
from pathlib import Path
import numpy as np
from h06r_prior_handoffs import *

def run(tape,out):
    tape=Path(tape);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    q=np.memmap(tape,freeze.Q,'r');assert len(q)==PINS[2]['quotes']
    front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness')
    path=out/'month02_29999_diagnostic.npz';proof=publish(front,tape,path,False)
    decision_ms=1772323200000 # 2026-03-01 UTC
    try:reopen(path,tape,proof['history_sha256'],decision_ms)
    except ValueError:rejected=True
    else:raise AssertionError('diagnostic promoted to complete month')
    receiver=reopen(path,tape,proof['history_sha256'],decision_ms,diagnostic=True)
    folds=OriginalFolds(tape,3);native=NativeFolds(receiver,folds,decision_ms,diagnostic=True)
    cycles={};keys=[ast.literal_eval(x['key']) for x in receiver.lane_map]
    for cycle in (1,2,3):
        configs=CONFIGS if cycle==3 else CONFIGS[:3];counts=calibrations=rows=held=0
        for k in keys:
            for config in configs:
                a=native.cycle(cycle,k,config);counts+=len(a['fits']);rows+=a['fit_rows'];held+=a['calibration_rows'];calibrations+=callable(a.get('calibration'))
                assert not a['fit_called'] and not a['training_eligible'];assert all(isinstance(x,inspect.BoundArguments) for x in a['fits'].values())
        cycles[str(cycle)]=dict(native_fit_bindings=counts,calibration_interfaces=calibrations,fit_recipient_rows=rows,calibration_recipient_rows=held,native_receipt=receiver.connect(cycle))
    counts=policies=rows=held=0
    for k in keys:
        a=native.grid_plan(k);counts+=len(a['fits'])+1;policies+=len(a['calibration']['policies']);rows+=a['fit_rows'];held+=a['calibration_rows'];assert not a['fit_called'] and not a['training_eligible']
    original={}
    attach=H06RPrior(out,tape.parent,3,decision_ms).attach(receiver,native.grid)
    assert attach['recipient_origins']==54 and not attach['complete_native_prior_available'];assert counts==270 and policies==1350 and proof['native_paths']==195
    result=dict(publication=proof,cycles=cycles,grid4a=dict(fit_and_memory_bindings=counts,policy_interfaces=policies,fit_recipient_rows=rows,calibration_recipient_rows=held),original_folds=original,attachment=attach,diagnostic_rejected_as_full=rejected,full_original_tape_sha256=digest(tape),full_original_quote_rows=len(q),native_quote_rows=len(receiver.q),native_full_month=False,fit_called=False,calibration_selection_called=False,authority_changed=False)
    (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
    import sys
    run(*sys.argv[1:])
