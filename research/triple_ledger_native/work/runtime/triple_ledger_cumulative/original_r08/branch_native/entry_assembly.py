"""V21 approved R99 broad entry handoff. Original native router only.
Input is regenerated nine-parent offer universe + original fitted-head scores,
not archived selected decisions. Separate explicit retrospective research mode.
"""
from pathlib import Path
import ctypes as C
import hashlib
import numpy as np

HERE=Path(__file__).resolve().parent
RAW=Path('/tmp/hg_entryfix/raw')
OFF=Path('/tmp/hg_feedback/bridge')
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
OFFER=np.dtype([('decision','<i4'),('fill','<i4'),('parent','i1'),('scores','<f4',(7,2))])
P=C.c_void_p
router=C.CDLL(str(HERE/'original_competition.so'))
router.unified_route.argtypes=[C.c_int]+[P]*6+[C.c_int,P]
router.unified_route.restype=C.c_int
paired=C.CDLL(str(HERE/'original_paired.so'))
paired.scan.argtypes=[P,C.c_int,P,C.c_int,P]
paired.scan.restype=None

def ptr(a):return a.ctypes.data

def assemble(m,q,*,conditional_direction=False,return_context=False):
    """Regenerate admission/direction using original R99 frozen policy.
    Preserve original fixed reservations and calibrated fallback. No extra
    authority, weight, actual-capacity rerouting or R62 override is permitted.
    Actual account admission occurs downstream, independently of this policy.
    """
    a=np.fromfile(OFF/f'offers{m}.bin',OFFER)
    a=a[a['fill']<len(q)]
    f=np.ascontiguousarray(a['fill'],'i4');d=np.ascontiguousarray(a['decision'],'i4')
    assert len(f) and (f>0).all() and np.all(f==d+1) and np.all(np.diff(f)>0)
    fb,buy,sell=map(float,(OFF/f'args{m}').read_text().split())
    p=np.ascontiguousarray(a['parent'],'i1');scores=np.ascontiguousarray(a['scores'],'f4')
    assert np.isin(p,[-1,0,1]).all() and np.isfinite(scores).all()
    # Original fallback copies original R61 parent selections unchanged.
    if fb:out=p.copy()
    else:
        dt=np.ascontiguousarray(q['t'][d],'i8');t=np.ascontiguousarray(q['t'][f],'i8')
        # Original mode 1 does not consult the parent mask. Preserve its input
        # nevertheless, and never use archived labels in this call.
        with np.load(f'/tmp/aovl16/input{m}.npz',allow_pickle=False) as z:
            assert np.array_equal(z['f'][:len(f)],f)
            mask=np.ascontiguousarray(z['mask'][:len(f)],'i4')
        th=np.array([buy,sell],'f8');out=np.empty(len(f),'i1')
        n=router.unified_route(len(f),*[ptr(x) for x in (dt,t,p,mask,scores,th)],1,ptr(out))
        assert n==int((out>=0).sum())
    chosen=out>=0;f=np.ascontiguousarray(f[chosen],'i4');original=np.ascontiguousarray(out[chosen],'i1')
    # Same three-slot 30-second reservation convention as the approved freeze.
    ends=np.sort(q['t'][f]+30000)
    assert np.max(np.arange(len(f))-np.searchsorted(ends,q['t'][f-1],'left'),initial=0)<3
    side=original.copy();covered=None
    if conditional_direction:
        # Deliberately retrospective: independent controlled lifecycle study ONLY.
        z=np.empty((len(f),5),'i4');paired.scan(ptr(q),len(q),ptr(f),len(f),ptr(z))
        covered=z[:,0].astype(bool)
        side=np.where(covered&(z[:,1]!=z[:,2]),z[:,2]>z[:,1],original).astype('i1')
    meta=dict(month=m,offers=len(a),selected=len(f),fallback=bool(fb),direction_mode='retrospective_control_only' if conditional_direction else 'original_R99',direction_changes=int((side!=original).sum()),decision_digest=hashlib.sha256(np.column_stack((f,original)).astype('<i4').tobytes()).hexdigest())
    if return_context:
        context=np.ascontiguousarray(np.column_stack([scores[chosen].reshape(-1,14),p[chosen],original]),dtype="f4")
        assert context.shape==(len(f),16) and np.isfinite(context).all()
        return f,side,original,meta,context
    return f,side,original,meta
