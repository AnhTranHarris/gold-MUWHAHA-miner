"""Exact source packets; original causal owners and all model assets retained."""
import os,inspect,hashlib
from pathlib import Path
from collections import Counter
import numpy as np
from . import _source_packets as native
D=Path(__file__).resolve().parent
STATS=Counter();PARITY=os.getenv('TL_SOURCE_PACKET_PARITY')=='1';MODES=('ledger','imitation','hybrid','native','economic','transfer');HEADS=('ledger','imitation','native','economic')
native.configure(np.expm1,np.log1p,np.arcsinh,np.tanh,np.exp)
def pin(path,sha):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=sha:raise RuntimeError('Unqualified source '+str(path))
def check(a,b,name):
    if a.dtype!=b.dtype or a.shape!=b.shape or a.tobytes()!=b.tobytes():
        ix=np.flatnonzero(a.ravel().view('u'+str(a.itemsize))!=b.ravel().view('u'+str(b.itemsize))) if a.dtype==b.dtype and a.shape==b.shape else []
        raise AssertionError((name,len(ix),[(int(i),a.ravel()[i].item(),b.ravel()[i].item()) for i in ix[:12]]))
def domain(x,width,dtype='f4'):
    return type(x) is np.ndarray and x.shape==(1,width) and x.dtype==np.dtype(dtype) and x.flags.c_contiguous and x.flags.aligned and x.dtype.isnative
def install_r5(v):
    from r5_source import OriginalR5
    pin(inspect.getfile(OriginalR5),'c552b9a8ba8b592bbe7e1101538ec9913c5624b776e727f05b57956e837f167e');pin(v.root/'formula.py','88f05bebe221f7ef0f77cd40633c2b7bcacf9789eeaefa8f9475b4b839e6534a');pin(v.root/'evaluate.py','6828886f94fe4978165fdb32634b5b46970010c876f1de5fc13f254cc4762ad1')
    old=v.calculate
    # The previously qualified WU04 basis names are unchanged, checked once
    # against each original frozen coefficient bank; no per-event name rebuild.
    basis_names=v.basis.__call__.__globals__['names']
    pin(inspect.getfile(basis_names),'91e6b54bb9ed3c14d1d0573d1c1ae25f2da179377020ac66da28d4b4895f6270')
    for ext in (False,True):assert np.array_equal(v.coeff[ext]['names'],basis_names(ext))
    bank={ext:tuple(v.coeff[ext][f'{typ}_{s}'] for s in (0,1) for typ in HEADS) for ext in (False,True)}
    for ext,b in bank.items():
        assert all(a.shape==(180 if ext else 101,) and a.dtype==np.float32 and a.flags.c_contiguous and np.isfinite(a).all() for a in b)
    chosen=tuple(MODES.index(v.selection['chosen']['False'][key]) for key in ('buy','sell'))
    def calculate(x,q,f,extended=False):
        if domain(x,234) and len(f)==1 and 0<int(f[0])<=len(q):
            got=native.r5(x,q['b'],q['a'],int(f[0])-1,bool(extended),bank[bool(extended)],chosen)
            if got is not None:
                if PARITY:check(got,old(x,q,f,extended),'R5B' if extended else 'R5A');STATS['r5_parity']+=1
                STATS['r5_native']+=1;return got
        STATS['r5_fallback']+=1;return old(x,q,f,extended)
    v.calculate=calculate

def install(ns):
    mode=os.getenv('TL_SOURCE_PACKET_STAGE','all')
    if mode not in ('r5','v4','v7','all'):raise ValueError(mode)
    if mode in ('r5','all'):install_r5(ns['v3'])
    if mode in ('v4','all'):install_v4(ns['v4'])
    if mode in ('v7','all'):install_v7(ns['v7'])
def receipt():return dict(native=native.stats(),calls=dict(STATS),stage=os.getenv('TL_SOURCE_PACKET_STAGE','all'))

def install_v4(v):
    pin(inspect.getfile(type(v)),'8a93c72c34d55620bfd342f88f710c5f7890b43855e7733f37fbe516a67a99ce');pin(v.root/'entry_whatif.py','021b4f1033204dd8d1a60b1c7b6a42e6db211f9df7c7edb57d049c37b843efef');pin(v.root/'competing.py','cfcb36d6860467458beb567b3205727fcaec3d79b5ff5211bd8069aeb72a7ee9')
    old=v.calculate
    names=('R1','R2','R3','R4','R5A','R5B','R5B_imitation','R5B_native','R5A_calibrated','R5C','R5D','reference_path','reference_economic','native_path','native_economic','R5E_coop','R5E_mixed','R5E_parent','Fusion_positive','Fusion_economic','Fusion_persistent')
    assert tuple(v.names)==names and tuple(v.comp_names)==('Economic_opportunity','Competing_opportunity','Competing_certainty','Competing_persistence','Ordinal_control')
    assert v.weights.dtype==v.bias.dtype==np.float64 and v.weights.shape==(17,131) and v.bias.shape==(17,) and np.isfinite(v.weights).all() and np.isfinite(v.bias).all()
    th=np.array([list(v.cal['thresholds'][k].values()) for k in v.names],'f8');ct=np.array([list(v.comp_cal['thresholds'][k].values()) for k in v.comp_names],'f8');assert th.shape==(21,4) and ct.shape==(5,4)
    w=v.weights.T;bias=v.bias;threshold=float(v.comp_cal['thresholds']['Competing_opportunity']['0.25'])
    def calculate(x,r1,r3,r4,r5a,r5b,r5cde,ordinals,use_pipeline=False):
        args=(x,r1,r3,r4,r5a,r5b,r5cde);widths=(234,4,6,8,224,383,146)
        if not use_pipeline and all(domain(a,n) for a,n in zip(args,widths)) and len(ordinals)==1 and int(ordinals[0])>=0:
            got=native.v4(*args,int(ordinals[0]),w,bias,th,ct,threshold)
            if got is not None:
                if PARITY:check(got,old(*args,ordinals),'V4');STATS['v4_parity']+=1
                STATS['v4_native']+=1;return got
        STATS['v4_fallback']+=1;return old(*args,ordinals,use_pipeline)
    v.calculate=calculate

def install_v7(v):
    from speed11 import group_exact as G
    pin(inspect.getfile(type(v)),'d4d4f5df7f4de9ace6913757be5612a4fed70413dd220a61c331d92edb35c5d8')
    # This instance's frozen matrices remain the original owner-held objects.
    # Original source function provenance derives from the actual compiled basis/membership functions.
    pin(v.f['basis'].__code__.co_filename,'05a1dac34450462a4dbc25b51f4f3d1efbdbd2cb3522e3c26e68b7c7f19e6213');pin(v.members['memberships'].__code__.co_filename,'d6bd3a4156f0b44aa5b9a6bb80a2ccea67031ef1359fc992a34c4b102b8833d2')
    old=v.calculate
    def desc(t,n):
        c,sc,m=t if len(t)==3 else (None,*t);c=None if c is None else np.ascontiguousarray(c,dtype='i8')
        assert c is None or c.shape==(n,)
        assert sc.mean_.shape==sc.scale_.shape==(n,) and sc.mean_.dtype==sc.scale_.dtype==np.float64 and np.isfinite(sc.mean_).all() and np.isfinite(sc.scale_).all() and (sc.scale_>0).all()
        return c,v.f['basis'],sc,m.predict
    ridge=tuple(desc(v.h[f'{name}{s}'],278 if name=='contrast' else 214) for s in (0,1) for name in ('actual','perfect','contrast'))
    # Reuse the exact previously established grouped LightGBM adapter (and its counters).
    if not hasattr(v,'_speed11_groups'):
        v._speed11_groups={(tag,i):G.Group([m.booster_ for m in (v.h[f'tree{i}'] if tag=='narrow' else v.b['mods'][i])],f'v7_{tag}_{i}') for tag in ('narrow','broad') for i in (0,1)}
    groups=tuple(v._speed11_groups['narrow',i] for i in (0,1));broad=tuple(v._speed11_groups['broad',i] for i in (0,1));b=v.b;assert b['masses'].dtype==b['glob'].dtype==np.float64 and b['masses'].shape==(96,2,6) and b['glob'].shape==(2,6)
    def calculate(raw,v6,geo):
        if domain(raw,30,'f8') and domain(v6,524,'f8') and domain(geo,192):
            got=native.v7(raw,v6,geo,ridge,groups,v.members['memberships'],b['sc'],b['km'],b['masses'],b['glob'],broad)
            if got is not None:
                if PARITY:check(got,old(raw,v6,geo),'V7');STATS['v7_parity']+=1
                STATS['v7_native']+=1;return got
        STATS['v7_fallback']+=1;return old(raw,v6,geo)
    v.calculate=calculate
