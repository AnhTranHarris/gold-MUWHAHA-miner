"""V15 & V17-regime source-exact scalar scoring, independent model heads."""
import ast,ctypes as C,hashlib,os,types
from collections import Counter
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
P=C.c_void_p;F=C.c_float;F4=np.dtype('f4')
LIB=C.CDLL(str(ROOT/'_cooperative_score_packet.so'))
V15=LIB.tl_v15_score;V15.argtypes=[P,P,P,F,F,F,F,P];V15.restype=C.c_int
REG=LIB.tl_v17_regime_score;REG.argtypes=[P,P,P,P,F,P];REG.restype=C.c_int
STATS=Counter()
VERIFY=os.getenv('TL_COOPERATIVE_SCORE_VERIFY')=='1'
def valid(a,shape):
    return type(a) is np.ndarray and a.dtype==F4 and a.shape==shape and a.flags.c_contiguous and a.flags.aligned
def exact(a,b,label):
    if a.dtype!=b.dtype or a.shape!=b.shape or a.tobytes()!=b.tobytes():raise AssertionError(label)
def pin(path,h):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=h:raise RuntimeError(f'unqualified source: {path}')
def native_v15(raw,craw,t):
    r=np.empty(11,'f4');cp=np.concatenate(craw,axis=1)
    if not V15(raw[0].ctypes.data,raw[1].ctypes.data,cp.ctypes.data,*t,r.ctypes.data):raise RuntimeError('V15 score ABI')
    return r[:8].reshape(4,1,2),r[8:].reshape(1,3)
def reference_v15(raw,craw,t):
    pr=np.empty((4,1,2),'f4');cost=np.empty((1,3),'f4')
    for k,cp in enumerate(craw):cost[:,k]=np.clip(.026*cp[:,0]+.025*cp[:,1],-.02,.12)
    for s in (0,1):
        p,ac,V=raw[s][:,:7],raw[s][:,7:10],raw[s][:,10:]
        vv=np.clip(V[:,0],0,1);ww=np.clip(p[:,0],0,1);mm=np.clip(p[:,1],0,1)
        cash=.5+.5*np.array([t[2*s]],'f4');failure=np.clip(p[:,3],0,1)
        exclusive=np.clip(p[:,4],0,1);best=np.clip(p[:,5],0,1);a0=np.clip(ac[:,0],0,1)
        a1=.5+.5*np.array([t[2*s+1]],'f4')
        pr[0,:,s]=.68*ww+.17*mm+.15*cash
        pr[1,:,s]=.57*ww+.18*mm+.18*cash-.04*failure+.07*exclusive
        pr[2,:,s]=.55*ww+.15*mm+.12*cash+.07*a0+.04*a1+.04*vv+.03*best
        pr[3,:,s]=.39*ww+.17*mm+.33*cash+.06*a1+.05*vv
    return pr,cost
def v15_mode(b,cx,H):
    # Original bank products, unchanged shapes/order; raw fields remain independent.
    if not(valid(b[0],(1,173)) and valid(b[1],(1,173)) and valid(cx,(1,157))):
        STATS['v15_fallback']+=1;return None
    craw=[cx@H[f'cost{k}'] for k in range(3)]
    raw=[];t=[]
    for s in (0,1):
        p=b[s]@H[f'global_{s}'];ac=b[s]@H[f'actual_{s}'];v=b[s]@H[f'perfect_{s}']
        if not(valid(p,(1,7)) and valid(ac,(1,3)) and valid(v,(1,1))):
            STATS['v15_fallback']+=1;return None
        # Keep original per-head, one-element NumPy tanh arithmetic.
        t.extend((np.tanh(p[:,2])[0],np.tanh(ac[:,2])[0]))
        raw.append(np.column_stack([p,ac,v]))
    if not all(valid(cp,(1,2)) for cp in craw):
        STATS['v15_fallback']+=1;return None
    pr,cost=native_v15(raw,craw,t)
    if VERIFY:
        a,c=reference_v15(raw,craw,t);exact(pr,a,'V15 scores');exact(cost,c,'V15 costs')
        STATS['v15_fields_verified']+=11
    STATS['v15_schedule_packets']+=1;STATS['v15_independent_products_retained']+=9
    # This counts the original 7 clip calls per side + three cost clip calls.
    STATS['v15_clip_dispatches_native']+=17
    return pr,cost,raw,craw
def regime_reference(g,ac,v,d,rt):
    q=g[:,1]+4*(g[:,0]-rt)+.3*g[:,3]+.3*g[:,2]+.3*(v-.5)+.3*(ac[:,0]-rt)
    c=d[:,0]+.3*d[:,1]+.08*(v-.5)
    return np.concatenate((q,c))
def regime_packet(g,ac,v,d,rt):
    if not(valid(g,(1,4)) and valid(ac,(1,2)) and valid(v,(1,)) and valid(d,(1,2)) and type(rt) is float):
        STATS['regime_fallback']+=1;return None
    r=np.empty(2,'f4')
    if not REG(g.ctypes.data,ac.ctypes.data,v.ctypes.data,d.ctypes.data,rt,r.ctypes.data):raise RuntimeError('regime scoring ABI')
    if VERIFY:exact(r,regime_reference(g,ac,v,d,rt),'regime score/correction');STATS['regime_fields_verified']+=2
    STATS['regime_side_packets']+=1;STATS['regime_independent_products_retained']+=4;STATS['regime_offset_subtractions_avoided']+=1
    return r
def install_regime(v):
    original=v.reg;path=Path(original.__code__.co_filename)
    pin(path,'91c1687e55eb91ea670c6c44e4d31fd3045a1b5b593858f659462ddc0e695b41')
    node=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='predict2')
    loop=next(n for n in node.body if isinstance(n,ast.For))
    cut=next(i for i,n in enumerate(loop.body) if isinstance(n,ast.For))
    loop.body=ast.parse('\n'.join(f'{x}=H[f"{k}{{s}}"]' for x,k in {'W':'global','Ac':'actual','V':'virtual','C0':'paired'}.items())).body+loop.body[cut:]
    node.body=[n for n in node.body if not (isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Attribute) and n.value.func.attr=='savez_compressed')]
    def code():
        d={};exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(path),'exec'),d);return d['predict2'].__code__
    base=code()
    assert all(getattr(base,k)==getattr(original.__code__,k) for k in ('co_code','co_consts','co_names','co_varnames')),'unqualified regime frozen source'
    chunk=next(n for n in loop.body if isinstance(n,ast.For))
    original_tail=chunk.body[-2:]
    assert [ast.unparse(n.targets[0]) for n in original_tail]==['quality[j, s]','corr[j, s]']
    n=ast.parse('''
_tl_result=_tl_regime_packet(g,ac,v,d,rt)
if _tl_result is None:
    pass
else:
    quality[j,s]=_tl_result[0]
    corr[j,s]=_tl_result[1]
''').body
    n[-1].body=original_tail;chunk.body[-2:]=n
    scope=original.__globals__
    if '_tl_regime_packet' in scope:raise RuntimeError('regime installed twice')
    scope['_tl_regime_packet']=regime_packet
    # Preserve the original globals: geometry adapter uses this exact scope.
    v.reg=types.FunctionType(code(),scope,original.__name__)
