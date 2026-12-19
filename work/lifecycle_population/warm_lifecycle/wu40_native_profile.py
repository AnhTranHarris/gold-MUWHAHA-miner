"""Engineering measurement only: separate native role and temporal phase."""
import ctypes as C
import json
from pathlib import Path
import numpy as np
names=('prefill_opportunity','entry_specialists','ledger_and_sensing','protective_shadows','order_execution','position_lifecycle','admission','aovl_postquote','downstream_and_recovery')
def report(lib,h,corrective,out):
    fn=lib.hg_wu40_native_profile;fn.argtypes=[C.c_void_p,C.c_void_p];fn.restype=C.c_int
    res={}
    for role,handle in (('actual',h),('independent_corrective',corrective)):
        a=np.zeros((2,9),'u8');assert fn(handle,a.ctypes.data)
        res[role]={phase:dict(zip(names,(row/1e9).tolist())) for phase,row in zip(('early','mature'),a)}
    (Path(out)/'wu40_native_stages.json').write_text(json.dumps(res,indent=2))
