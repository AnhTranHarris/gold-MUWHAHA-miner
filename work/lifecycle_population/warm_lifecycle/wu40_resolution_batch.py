"""Same-quote H06R4B recipient delivery; independent scalar fallback for checkpoint proof."""
import ctypes as C,json
import numpy as np
from collections import Counter
from . import observer_context as oc,cooperative_recovery as coop
STATS=Counter()
CB=C.CFUNCTYPE(C.c_int,C.POINTER(C.c_int32),C.c_int)
def bind(pipeline):
    b=pipeline.b;ctx=oc.OWNER.ctx
    original=b.resolve
    @CB
    def resolve(rows,n):
        try:
            if n<=0:raise AssertionError('empty settlement packet')
            data=np.ctypeslib.as_array(rows,(n*9,)).reshape(n,9).tolist()
            # Recovery recorder requires original per-event hooks; preserve them.
            if coop.REC.events is not None or any(st.banks for st in b.states.values()):
                for r in data:
                    if not original(*r):return 0
                STATS['scalar_fallback']+=n;return 1
            trade,f,s,_,_,_,settle,_,cash=data[0]
            assert b.last<=settle<b.cutoff
            # All settlements of this active trade, side and current quote have
            # the exact same causal executable cash. Read it once from the
            # original rolling observer context, not from a later quote.
            v=ctx.cash(f,settle,s,record=False);assert v==cash
            for t,ff,ss,j,a,trigger,st,typ,c in data:
                assert (t,ff,ss,st,c)==(trade,f,s,settle,cash)
                assert settle==trigger+1 and (j<trigger if a<6 else j==trigger) and 0<=a<=6 and 0<=typ<3
                k=(trade,s,j,a);assert k not in b.res and (trade,s,j) in b.events
                b.res[k]=(typ,cash,trigger-f,settle)
            # Same ordered observer evidence, including each original record;
            # no evidence coalescing or removal in the final journal.
            if ctx.audit is not None:
                row=json.dumps(['cash',f,settle,s,str(v),None],separators=(',',':'))+'\n'
                ctx.audit.write(row*n)
            ctx.count+=n
            STATS['packets']+=1;STATS['records']+=n
            return 1
        except Exception as exc:b.error=repr(exc);return 0
    fn=b.lib.hg_wu40_bind_4b;fn.argtypes=[C.c_void_p,CB];fn.restype=C.c_int
    assert fn(b.h,resolve)
    b._wu40_batch=resolve
def receipt():
    return dict(STATS)
