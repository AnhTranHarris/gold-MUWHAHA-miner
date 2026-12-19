"""WU19 native borrowed-array dispatch for original independent stage owners.

The active original stage owner is called once, in original row order.
No view or receiver destination crosses the synchronous callback scope.
"""
import ctypes as C,hashlib,os,traceback
from collections import Counter
from pathlib import Path
import numpy as np
from . import _dependency_packet as native
STATS=Counter();STAGE_COUNTS={19:Counter(),20:Counter(),21:Counter()}
DIRECT=os.getenv('TL_DEP_DESTINATION')=='1'
VERIFY=os.getenv('TL_DEP_PACKET_VERIFY')=='1'
PINS={'run_native.py':'a5bc491f983bd6a460ee4158e6f5ac9898f45610f4fdb8482e787e7d9008b836',
      'r132_native_connection.py':'0015c461ebcd5b97879a19749c225f67e5f203914e06ac08aa6a5795902c25c4'}
def pin(p):
    p=Path(p)
    if hashlib.sha256(p.read_bytes()).hexdigest()!=PINS[p.name]:raise RuntimeError('unqualified dependency callback '+str(p))
def audit_views(arrays):
    # Diagnostic only: independently reconstruct original ctypes byte view;
    # no duplicate call to a stateful specialist, never retain these views.
    if VERIFY:
        for a in arrays:
            raw=(C.c_char*a.nbytes).from_address(a.ctypes.data)
            b=np.frombuffer(raw,dtype=a.dtype,count=a.size)
            if a.shape!=b.shape or a.tobytes()!=b.tobytes():raise AssertionError('dependency view bytes')
            STATS['original_view_coordinates_exact']+=a.size
        STATS['original_views_exact']+=len(arrays)
def prepare_direct():
    if not DIRECT:return
    from native_packets import fast,_transport
    src=Path(fast.__file__)
    if hashlib.sha256(src.read_bytes()).hexdigest()!='e8ae88b4f1cd2d9ffbdb031352feb893d0fdc2748ec5a6d3d4c08bb579bc8d4f':
        raise RuntimeError('unqualified allocated stage packet owner')
    if hashlib.sha256(Path(_transport.__file__).read_bytes()).hexdigest()!='a3cdaf2aff97a406ce008d37c3c6c6db34425db8795a7abb6e777f24a57e6baf':
        raise RuntimeError('unqualified original direct transport binary')
    _transport.configure(np.tanh,np.cos,np.sin)
    old=fast.native_call
    def invoke(fn,owner,*args):
        dest=getattr(owner,'_tl_packet_dest',None)
        if dest is not None:
            if fn is fast.native.v19:return _transport.v19(*args,dest)
            if fn is fast.native.v20:return _transport.v20(*args,dest)
        return old(fn,owner,*args)
    fast.native_call=invoke

def deliver(stage,owner,args,dest):
    # Same original three outputs. The packet kernel can write directly to
    # the receiver, otherwise exact original return-and-copy behavior.
    if DIRECT:
        if hasattr(owner,'_tl_packet_dest'):raise RuntimeError('nested dependency destination')
        owner._tl_packet_dest=dest
        try:got=owner.stage(*args)
        finally:del owner._tl_packet_dest
    else:got=owner.stage(*args)
    count=STAGE_COUNTS[stage];count['rows']+=1
    for src,dst in zip(got,dest):
        if src is dst:
            count['direct_output_arrays']+=1;count['output_copy_bytes_avoided']+=dst.nbytes
        else:
            dst[:]=src;count['copied_output_arrays']+=1;count['copied_output_bytes']+=dst.nbytes
    return 1

def callback19(ns):
    def fn(m,origin,d,k,dt,decision,t,pop,eligible,p,x,out,pol,pr):
        try:
            audit_views((p,x))
            return deliver(19,ns['v19'],(m,origin,d,k,dt,decision,t,pop,eligible,p,x),(out,pol,pr))
        except BaseException:ns['errors'].append(traceback.format_exc());return 0
    return fn
def callback20(receiver):
    def fn(m,origin,d,k,dt,decision,t,pop,eligible,p,x,reg,px,out,pol,pr):
        try:
            audit_views((p,x,reg,px))
            return deliver(20,receiver.ref,(m,origin,d,k,dt,decision,t,pop,eligible,p,x,reg,px),(out,pol,pr))
        except Exception as exc:receiver.errors.append(repr(exc));return 0
    return fn
def callback21(ns):
    def fn(m,origin,k,state,eligible,pop,p,r131,du,reg,morph,out,pol,pr):
        try:
            audit_views((p,r131,du,reg,morph))
            return deliver(21,ns['v21'],(m,origin,k,state,eligible,pop,p,r131,du,reg,morph),(out,pol,pr))
        except BaseException:ns['errors'].append(traceback.format_exc());return 0
    return fn
def prepare(ns):
    pin(Path(ns['W'])/'run_native.py')
    prepare_direct()
    if os.getenv('TL_DEP_V21_RENEWAL')=='1':
        from . import specialist_math as math
        math.VERIFY=VERIFY
        math.install_v21(ns['v21'],direct= DIRECT)
        if math.STATS['v21_stage_guard_fallback']:raise RuntimeError('unqualified active V21 stage')

def receipt():
    r=dict(native=native.stats(),stage={str(k):dict(v) for k,v in STAGE_COUNTS.items()},checks=dict(STATS))
    # Transport counters from the original output kernel, not inferred.
    if DIRECT:
        from native_packets import _transport
        r['direct_kernel']=_transport.stats()
    if os.getenv('TL_DEP_V21_RENEWAL')=='1':
        from . import specialist_math
        r['v21_renewal']=dict(specialist_math.STATS)
    return r
