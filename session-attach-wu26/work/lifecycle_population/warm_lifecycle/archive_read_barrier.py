"""Engineering negative test for historical input independence, Python IO only.

Does not rename or modify any archived data. Designed to fail noisily rather
than substituting records. Frozen model weights/calibration files are allowed.
"""
import atexit,json,os,re,sys
from collections import Counter

def install():
    stats=Counter()
    # No archive quote tape, historical selected trace, or packed source
    # opportunity/decision files may be opened by the received runtime.
    def hook(event,args):
        if event!='open' or not args:return
        path=args[0]
        if isinstance(path,int) or not isinstance(path,(str,bytes,os.PathLike)):return
        path=os.fsdecode(path).replace('\\','/')
        name=path.rsplit('/',1)[-1]
        denied=(
            re.fullmatch(r'month\d{2}\.bin',name) and ('/tl_range05_scratch/raw/' in path or '/raw_wu05/' in path)
            or re.fullmatch(r'trace_\d+\.npz',name) and ('H06R4P/' in path or 'H06R4T/' in path)
            or re.fullmatch(r'policy_decisions_\d+_\d+\.npz',name)
            or re.fullmatch(r'(decisions|changes|refine_decisions|selective_decisions)_\d+\.npz',name)
            or re.fullmatch(r'(forecast|reference_full)_\d+\.csv',name)
        )
        if denied:
            stats['denied']+=1
            raise PermissionError('received runtime attempted historical input: '+path)
    sys.addaudithook(hook)
    @atexit.register
    def report():
        print('ARCHIVE_READ_BARRIER '+json.dumps(dict(enabled=True,scope='Python open audit events for pinned tapes and selected trade decisions/traces',denied=stats['denied'])),flush=True)
