"""Native dependency transport qualification using captured source features.

All nine original frozen decision folds, separate original owner state, all
nine BUY/SELL/absent parent combinations. No account or trading simulation.
"""
import os,sys,json,time,itertools,copy,ctypes as C
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ['TL_DEP_DESTINATION']='1';os.environ['TL_DEP_PACKET_VERIFY']='0';os.environ['TL_PACKET_TRANSPORT']='allocated'
W=Path(__file__).resolve().parent;L=W.parent;R=L.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(R),str(L),str(L/'speed9')]
import numpy as np
from v19_source import OriginalV19
from v20_source import OriginalV20
from v21_source import OriginalV21
from native_packets import fast as F
from speed9 import stage_exact
from warm_lifecycle import dependency_packet as packet,specialist_math as math
from warm_lifecycle.dependency_groups import Call
from native_v5v7 import _native as view_native
import native_dispatch.fast as nd
from native_dispatch import _deep
nd.native=_deep;nd.install_stack();_deep.configure_clip(nd.ORIGINAL_CLIP);np.clip=_deep.clip
def rawview(p,dtype,n):return np.frombuffer((C.c_char*(np.dtype(dtype).itemsize*n)).from_address(p),dtype,count=n)
view_native.configure(rawview,rawview)
refs={19:OriginalV19(),20:OriginalV20(),21:OriginalV21()}
cands={k:copy.copy(v) for k,v in refs.items()}
for k in (19,20):
    name='origin' if k==19 else 'wait'
    setattr(cands[k],name,{})
    for a in (refs[k],cands[k]):F.install_one(a,False)
cands[21].wait={};cands[21].r=dict(refs[21].r)
for a in (refs[21],cands[21]):stage_exact.install_one(a,False)
math.VERIFY=False;math.install_v21(cands[21],direct=True)
assert math.STATS['v21_stage_guard_fallback']==0
packet.prepare_direct()
from types import SimpleNamespace
errors=[];receiver=SimpleNamespace(ref=cands[20],errors=errors)
fn={19:packet.callback19({'v19':cands[19],'errors':errors}),20:packet.callback20(receiver),21:packet.callback21({'v21':cands[21],'errors':errors})}
spec={19:((2,'i4'),(72,'f4')),20:((2,'i4'),(72,'f4'),(84,'f4'),(104,'f4')),21:((2,'i4'),(2,'i4'),(60,'f4'),(84,'f4'),(96,'f4'))}
outs={19:(854,48),20:(696,40),21:(593,38)}
def output(stage):
    w,p=outs[stage];return (np.empty(w,'f8'),np.empty(p,'i4'),np.empty(p,'f4'))
def frame(stage,items):
    n=len(items);buf=(Call*n)();dest=[]
    for i,(scalars,inputs) in enumerate(items):
        for j,v in enumerate(scalars):buf[i].i[j]=int(v)
        for j,v in enumerate(inputs):buf[i].inputs[j]=v.ctypes.data
        ds=output(stage);dest.append(ds)
        for j,v in enumerate(ds):buf[i].outputs[j]=v.ctypes.data
    return buf,dest
def group_control(stage,buf):
    ni=6 if stage==21 else 9;na=len(spec[stage]);v=view_native.view if stage==20 else view_native.arr
    for k in range(len(buf)):
        row=buf[k];args=row.i[:ni];inputs=[v(p,d,n) for p,(n,d) in zip(row.inputs[:na],spec[stage])]
        a,o,pr=refs[stage].stage(*args,*inputs)
        for p,array in zip(row.outputs,(a,o,pr)):
            v(p,array.dtype.str[1:],array.size)[:]=array
def group_candidate(stage,buf):
    assert packet.native.dispatch(stage,C.addressof(buf),len(buf),fn[stage]),errors
def exact(a,b):
    assert a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes(),(a.shape,b.shape)
def states(stage):
    name='origin' if stage==19 else 'wait'
    a=getattr(refs[stage],name);b=getattr(cands[stage],name);assert a.keys()==b.keys()
    for key in a:
        if stage==19:
            for x,y in zip(a[key],b[key]):exact(x,y)
        elif stage==20:exact(a[key],b[key])
        else:assert a[key]==b[key]
    assert not hasattr(cands[stage],'_tl_packet_dest')
f19,f20,f21=[dict(np.load(R/f'v{k}_fixture_capture.npz')) for k in (19,20,21)]
parents=list(itertools.product((-1,0,1),repeat=2));groups=[]
for m in range(1,10):
    js=np.linspace(0,len(f19['stage'][0])-1,9,dtype=int)
    for k in range(3):
        for stage in (19,20,21):
            if stage==21 and k==2:continue
            items=[]
            for i,j in enumerate(js):
                origin=m*100000+i*10;dt=1767225600000+i*3001;p=np.array(parents[i],'i4')
                scal=(m,origin,origin+k,k,dt,dt+k*500+(i%3)*100,dt+k*700+50,i%4,i%2)
                if stage==19:x=(p,np.ascontiguousarray(f19['stage'][k,j]['x']))
                elif stage==20:
                    x=(p,np.ascontiguousarray(f20['stage'][k,j]['x']),f20['reg'][j],f20['passage'][j] if k==0 else np.full(104,np.nan,'f4'))
                else:
                    scal=(m,origin,k,int(f21['state'][(j+k)%len(f21['state'])]),i%2,i%4)
                    x=(p,np.ascontiguousarray(f21['r131'][j]),f21['duration'][j],f21['reg'][j],f21['morph'][j])
                items.append((scal,x))
            # Keep input owners alive, separately allocated native destinations.
            ca,co=frame(stage,items);ba,bo=frame(stage,items)
            groups.append((stage,items,ca,co,ba,bo))
checked={19:0,20:0,21:0}
coordinates=0
for stage,items,ca,co,ba,bo in groups:
    group_control(stage,ca);group_candidate(stage,ba);states(stage)
    for a,b in zip(co,bo):
        for x,y in zip(a,b):exact(x,y);coordinates+=x.size
        checked[stage]+=1
assert not errors and not refs[19].origin and not cands[19].origin and not refs[20].wait and not cands[20].wait and not refs[21].wait and not cands[21].wait
# Explicitly verify the native marshaling signed/large scalar ABI and offset
# guard without requiring an actual trading stage to accept invalid arguments.
stage=19;items=[((-2**40,2**40,0,1,2,3,4,-9,0),(np.array([0,1],'i4'),np.arange(72,dtype='f4')))]
buf,result=frame(stage,items)
def scalar_check(*args):
    assert args[:9]==items[0][0];exact(args[9],items[0][1][0]);exact(args[10],items[0][1][1]);assert not args[9].flags.writeable and not args[10].flags.writeable
    return False
assert not packet.native.dispatch(19,C.addressof(buf),1,scalar_check)
try:packet.native.dispatch(19,0,1,scalar_check)
except ValueError:pass
else:raise AssertionError('null native frame accepted')
diagnostic=packet.receipt()
def run(which):
    start=time.perf_counter()
    for stage,_,ca,co,ba,bo in groups:
        if which=='control':group_control(stage,ca)
        else:group_candidate(stage,ba)
    return time.perf_counter()-start
pairs=[]
for i in range(4):
    if i%2==0:a=run('control');b=run('candidate')
    else:b=run('candidate');a=run('control')
    pairs.append(dict(control_s=a,candidate_s=b,speedup=a/b))
print(json.dumps(dict(folds=9,rows=checked,coordinates_exact=coordinates,diagnostic=diagnostic,pairs=pairs,median_speedup=float(np.median([x['speedup'] for x in pairs]))),indent=2))
