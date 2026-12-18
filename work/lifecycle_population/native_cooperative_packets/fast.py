"""Native cooperative packets: preserve upstream owners, all paths and causal order."""
import os,inspect,ctypes as C
from collections import Counter
from pathlib import Path
import numpy as np
from native_source_packets.fast import pin,check,domain,MODES
from . import _cooperative as native
D=Path(__file__).resolve().parent
PARITY=os.getenv('TL_COOPERATIVE_PARITY')=='1'
STATS=Counter()
native.configure(np.expm1,np.log1p,np.exp,np.tanh)
def install_cde(v):
    from r5cde_source import OriginalR5CDE
    pin(inspect.getfile(OriginalR5CDE),'2e81b964c8663319ab3ac30ec2cbb5ef30d01165296852ad04bb3eddf8d414fa')
    for f,h in [('lifecycle.py','b705c458b2308f8451b65f3d4da71435fde0cbf3c8dae481d1bcb846994936d1'),('lifecycle_grade.py','f5916642bda1193ec93332fdec1e2b0f6b133778713be6787e620e69db919e13'),('evaluate.py','6828886f94fe4978165fdb32634b5b46970010c876f1de5fc13f254cc4762ad1')]:pin(v.root/f,h)
    old=v.calculate_extra
    bank=tuple(v.life[f'{typ}_{s}_{k}'] for s in range(2) for typ in ('reference','native') for k in range(4))
    assert all(a.shape==(180,5) and a.dtype==np.float32 and a.flags.c_contiguous for a in bank)
    sel=v.selection
    buy,sell=(MODES.index(sel['chosen']['True'][k]) for k in ('buy','sell'))
    th=np.array([v.life_select['thresholds'][k] for k in v.names],'f8')
    assert v.names==('parent','reference_path','reference_economic','native_path','native_economic','cooperative','mixed_authority','parent_path')
    def calculate(x,q,f,parent,base=None):
        if base is not None and domain(x,234) and domain(parent,2) and domain(base,383) and len(f)==1:
            got=native.cde(x,parent,base,bank,buy,sell,float(sel['blend_weight']),float(sel['scale']),th,float(v.life['pivot']))
            if got is not None:
                if PARITY:check(got,old(x,q,f,parent,base),'R5CDE');STATS['cde_parity']+=1
                STATS['cde_native']+=1;return got
        STATS['cde_fallback']+=1;return old(x,q,f,parent,base)
    v.calculate_extra=calculate
def install_v6(v):
    pin(inspect.getfile(type(v)),'ad0e6d59e1f65226fb5f18ea5e2e3fe91238d0ab191eb694ccf8b842d8e14ea2')
    pin(v.root/'dual.py','dc549a20919d6a2ad849f356fc7e0956a126f647dad8b74bcaad0e1dc1fd7b7f');pin(v.root/'stream_features.py','4773ec5dab1cb51422817a52424c4728d123b5c5de52d821045574e91eebafed')
    old=v.calculate;bank=tuple(v.h['models'][f'{k}{i}'] for k in ('a','v') for i in range(2));scaler=v.h['scaler'];cuts=np.ascontiguousarray(v.au['volcuts'],'f8')
    assert tuple(a.shape for a in bank)==((1168,2),(1168,2),(1168,),(1168,)) and all(a.dtype==np.float32 for a in bank)
    def auth(B):return v.au['fit']['Static_fusion'].predict_proba(np.clip(v.au['scaler'].transform(B),-6,6))
    def calculate(raw,x,q,d):
        if domain(raw,30,'f8') and domain(x,228) and domain(q,210) and domain(d,180):
            got=native.v6(raw,x,q,d,v.f['transform'],scaler,bank,auth,v.h['clusters'].predict,cuts,float(v.au['trendcut']))
            if got is not None:
                if PARITY:check(got,old(raw,x,q,d),'V6');STATS['v6_parity']+=1
                STATS['v6_native']+=1;return got
        STATS['v6_fallback']+=1;return old(raw,x,q,d)
    v.calculate=calculate
def vector(a,w,dtype):return type(a) is np.ndarray and a.shape==(w,) and a.dtype==np.dtype(dtype) and a.flags.c_contiguous and a.flags.aligned and a.dtype.isnative
def install_v18(v):
    from v18_source import OriginalV18
    p=Path(inspect.getfile(OriginalV18))
    pin(p,'968e76fb1187574c0788be907d6896967b0f7cdc68946d83d2fd6b278934c5c7')
    pin(p.parent/'v18_memory.so','9a3efd68b0c63021d10259cfbd086c3377aa981e808cde21df4dae40df82aebf');pin(p.parent/'v17_step.so','29a9b985a1b23d08286458e93be130dad0d53ee63830b64acdc4910c3f1c5552')
    old=v.received;methods=(v.features,v.frozen,v.keys)
    addresses=tuple(C.cast(f,C.c_void_p).value for f in (v.mem.v18_probe_step,v.mem.v18_cohort_step,v.step))
    # The inherited router receives a raw pointer to each (strided) pandas
    # row, not a logical copy of its two columns. Preserve its physical
    # two-double read exactly, rather than silently changing trade decisions.
    def route_thresholds(a):
        assert a.shape==(6,2) and a.dtype==np.float64 and (a.flags.c_contiguous or a.flags.f_contiguous)
        flat=a.ravel(order='K');stride=a.strides[0]//a.itemsize
        return np.array([flat[i*stride:i*stride+2] for i in range(6)],'f8')
    cal={m:(np.ascontiguousarray([v.th[mode,m] for mode in range(2)],'f8'),np.ascontiguousarray([v.pth[mode,m] for mode in range(2)],'f8'),np.ascontiguousarray([route_thresholds(v.cth[mode,m]) for mode in range(2)],'f8'),np.ascontiguousarray([v.fb[mode,m] for mode in range(2)],'u1')) for m in range(1,10)}
    oracle=None
    if PARITY:
        oracle=OriginalV18();oldteach=v.teach;oldreset=v.reset
        def teach(d,y):
            oldteach(d,y);oracle.teach(d,y)
            i,*c=v.ids[d];assert v.ids[d]==oracle.ids[d]
            check(v.all.y[i],oracle.all.y[i],'V18 teach all')
            for mode,j in enumerate(c):
                if j>=0:check(v.buff[mode].y[j],oracle.buff[mode].y[j],'V18 teach cohort')
            STATS['v18_teach_parity']+=1
        def reset():oldreset();oracle.reset()
        v.teach=teach;v.reset=reset
    def received(m,d,dt,t,pop,p,g,x):
        if m in cal and dt>=0 and t>=0 and 0<=pop<4 and vector(p,2,'i4') and vector(g,1340,'f8') and vector(x,96,'f4') and np.all((-1<=p)&(p<=1)):
            got=native.v18(v,int(m),d,int(dt),int(t),int(pop),p,g,x,methods,cal[m],addresses)
            STATS['v18_native']+=1
        else:
            got=old(m,d,dt,t,pop,p,g,x);STATS['v18_fallback']+=1
        if oracle is not None:
            expected=oracle.received(m,d,dt,t,pop,p,g,x)
            check(got[0],expected[0],'V18 packet');check(got[1],expected[1],'V18 policies');check(v.slots,oracle.slots,'V18 slots')
            assert v.month==oracle.month and v.ids[d]==oracle.ids[d]
            i,*c=v.ids[d];assert v.all.n==oracle.all.n
            check(v.all.pro[i],oracle.all.pro[i],'V18 probe state')
            for mode,j in enumerate(c):
                assert v.buff[mode].n==oracle.buff[mode].n
                if j>=0:check(v.buff[mode].o[:,j],oracle.buff[mode].o[:,j],'V18 cohort side');check(v.buff[mode].e[:,j],oracle.buff[mode].e[:,j],'V18 cohort evidence')
            STATS['v18_parity']+=1
        return got
    v.received=received
    return oracle
def install(ns):
    stage=os.getenv('TL_COOP_PACKET_STAGE','all')
    if stage not in ('cde','v6','v18','all'):raise ValueError(stage)
    if stage in ('cde','all'):install_cde(ns['v3'])
    if stage in ('v6','all'):install_v6(ns['v6'])
    if stage in ('v18','all'):install_v18(ns['v18'])
def receipt():return dict(native=native.stats(),calls=dict(STATS),stage=os.getenv('TL_COOP_PACKET_STAGE','all'))
