"""Single current adviser packet; counts are folded at publication, not reconstructed."""
from collections import Counter
import inspect,textwrap
import numpy as np

def install(live):
    original=live.ForwardEntryBank
    # The full equations are inherited, not copied or approximated. Replace only
    # report ordinal addressing and packet initialization at the callback boundary.
    code=textwrap.dedent(inspect.getsource(original.receive))
    old="if k!=self.count or j!=d+1 or k>=len(self.frames):raise ValueError('dynamic adviser identity')"
    assert code.count(old)==1
    code=code.replace(old,"""if k!=self.count or j!=d+1:raise ValueError('dynamic adviser identity')
        k=0
        self.frames[0]=np.zeros((),FRAME);self.advice[0].fill(np.nan);self.loss_advice[0].fill(np.nan)
        self.states[0]=self.loss_states[0]=-2;self.groups[0]=self.loss_groups[0]=-1;self.loss_valid[0]=0""")
    # inspect.dedent leaves method body at 4 spaces, try body at 8 spaces.
    old='C.memmove(p,out.ctypes.data,FRAME.itemsize);self.count+=1;return 1'
    assert code.count(old)==1
    code=code.replace(old,'C.memmove(p,out.ctypes.data,FRAME.itemsize);self.by_fold[self.month]+=1;self.loss_eligible+=int(self.loss_valid[0]);self.count+=1;return 1')
    # Do not copy the module globals: Packet.install binds the authenticated
    # native adviser inference after the current bank class is installed.
    # Its replacement must be observed by the current packet callback.
    ns=original.receive.__globals__;methods={}
    exec(compile(code,'current_source_adviser_packet','exec'),ns,methods)
    class Bank(original):
        def __init__(self,lib,h,capacity,month,v16,v12,**kwargs):
            self.by_fold=Counter();self.loss_eligible=0
            super().__init__(lib,h,capacity,month,v16,v12,**kwargs)
        receive=methods['receive']
        def grow_storage(self,capacity):
            if capacity<len(self.frames):raise ValueError('source capacity reversal')
        def receipt(self,lib,h):
            bind=ns['bind'];P=ns['P'];I=ns['I'];L=ns['L'];ptr=ns['ptr'];x=np.zeros(9,'i8')
            assert bind(lib,'hg3_routes_counts',[P,P,I])(h,ptr(x),len(x))==1
            stats=[bind(lib,'hg_source_active_stat',[P,I],L)(h,k) for k in range(7)]
            print('SOURCE_ACTIVE_ADVISERS',dict(adviser_active=stats[0],adviser_peak_sum=stats[1],route_active=stats[2],route_peak=stats[3],adviser_context_bytes=stats[4],route_context_bytes=stats[5],trace_double_capacity=stats[6],python_packet_capacity=len(self.frames)),flush=True)
            return dict(source_frames=self.count,model_sha256=self.hashes,valid_fields_by_book=x[6:].tolist(),native_publications=x[6:].tolist(),six_directed_forecast_maturity=x[:6].tolist(),no_new_fit=True,loss_model_sha256=self.loss_hashes,loss_fit_cutoff_ms=self.loss_cutoff,independent_loss_eligible=self.loss_eligible,source_catalog=self.catalog.receipt(),folds=self.fold_log,offers_by_fold={str(m):self.by_fold[m] for m in range(1,10) if self.by_fold[m]})
    live.ForwardEntryBank=Bank
