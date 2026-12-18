"""Exclusive outer-stage wall/CPU timing and native quote-pair counters.
The trace is separate from the uninstrumented throughput qualification.
"""
import ctypes as C
from collections import Counter
from pathlib import Path
from time import perf_counter_ns,process_time_ns
N=Counter();WALL=Counter();CPU=Counter()
def phase(name,fn,*args,**kwargs):
    w=perf_counter_ns();c=process_time_ns()
    try:return fn(*args,**kwargs)
    finally:
        WALL[name]+=perf_counter_ns()-w
        CPU[name]+=process_time_ns()-c
        N[name]+=1
def receipt(engine):
    lib=C.CDLL(str(Path(engine).resolve()))
    f=lib.hg_causal_scheduler_stats;f.argtypes=[C.POINTER(C.c_uint64),C.c_int];f.restype=C.c_int
    a=(C.c_uint64*16)();assert f(a,16)
    names=('owner_select','actual_advance','offer_handoff','observer_advance','matured_delivery','ambient_restore','pair_total','reserved')
    native={name:dict(calls=a[k],wall_seconds=a[k+8]/1e9) for k,name in enumerate(names)}
    result=dict(native=native,outer={name:dict(calls=N[name],wall_seconds=WALL[name]/1e9,cpu_seconds=CPU[name]/1e9) for name in N})

    if hasattr(lib,'hg_causal_v5_packet_stats'):
        packet=lib.hg_causal_v5_packet_stats
        packet.argtypes=[C.POINTER(C.c_uint64),C.c_int];packet.restype=C.c_int
        counts=(C.c_uint64*4)();assert packet(counts,4)
        result['v5_projection']=dict(zip(('packets','historical_rows_shared','duplicate_probe_inspections_avoided','verified_packets'),counts))
    return result

# The original C callbacks remain the underlying owners. Only diagnostic
# runs wrap each active callback once, after all qualified adapters are
# installed and before the native bind. Extra crossing overhead is measured
# as part of the diagnostic and excluded from speed approval.
import re,threading
LOCAL=threading.local();CALLS=Counter();EXCLUSIVE=Counter();INCLUSIVE=Counter();CALLBACK_CPU=Counter()
def timed_callback(name,fn):
    def wrapped(*args,**kwargs):
        stack=getattr(LOCAL,'stack',None)
        if stack is None:stack=[];LOCAL.stack=stack
        start=perf_counter_ns();cpu=process_time_ns();entry=[0,0];stack.append(entry)
        try:return fn(*args,**kwargs)
        finally:
            w=perf_counter_ns()-start;c=process_time_ns()-cpu
            assert stack.pop() is entry
            CALLS[name]+=1;INCLUSIVE[name]+=w;EXCLUSIVE[name]+=w-entry[0];CALLBACK_CPU[name]+=c-entry[1]
            if stack:stack[-1][0]+=w;stack[-1][1]+=c
    return wrapped
def install_callbacks(ns):
    # Bind only callbacks actually named in the native setup plus explicit
    # late-stage V21 consumers. The accepted ABI and original instance are
    # preserved; no model callback is fused, skipped, reset or rescheduled.
    names=set(ns['setup'].__code__.co_names)|{'v21_cb','v21_target'}
    for name in sorted(names):
        fn=ns.get(name)
        if not isinstance(fn,C._CFuncPtr) or fn.restype is not C.c_int or fn.argtypes is None:continue
        signature=C.CFUNCTYPE(fn.restype,*fn.argtypes)
        if not isinstance(fn,signature):continue
        ns[name]=signature(timed_callback(name,fn))
    return ns
def callback_receipt():
    return {name:dict(calls=CALLS[name],inclusive_wall_s=INCLUSIVE[name]/1e9,exclusive_wall_s=EXCLUSIVE[name]/1e9,exclusive_cpu_s=CALLBACK_CPU[name]/1e9) for name in sorted(CALLS,key=EXCLUSIVE.get,reverse=True)}
