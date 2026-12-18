"""Protected native V12/V18 mature trajectory accumulator and QC receipt."""
import ctypes as C
import os
from pathlib import Path

LANES=('v12','v18')
COUNTS=('requests','hits','builds','fallbacks','verified','original_visits')
WORK=('new_visits','high_water','expired','maximum_observation_age_ms','fallback_visits')

def configure(engine):
    lib=C.CDLL(str(Path(engine).resolve()))
    f=lib.hg_matured_trajectory_config;f.argtypes=[C.c_int];f.restype=C.c_int
    assert f(int(os.getenv('TL_TRAJECTORY_VERIFY')=='1'))

def receipt(engine):
    lib=C.CDLL(str(Path(engine).resolve()))
    f=lib.hg_matured_trajectory_stats;f.argtypes=[C.POINTER(C.c_uint64),C.c_int];f.restype=C.c_int
    n=len(LANES)*len(COUNTS);a=(C.c_uint64*(n+len(WORK)))();assert f(a,len(a))
    lanes={name:dict(zip(COUNTS,a[i*len(COUNTS):(i+1)*len(COUNTS)])) for i,name in enumerate(LANES)}
    work=dict(zip(WORK,a[n:]))
    for name,r in lanes.items():
        assert r['requests']==r['hits']+r['builds']+r['fallbacks'],(name,r)
        if os.getenv('TL_TRAJECTORY_VERIFY')=='1':assert r['verified']==r['hits']+r['builds'],(name,r)
    assert work['maximum_observation_age_ms']<=120000 and work['high_water']<=4096
    return dict(lanes=lanes,work=work,mode='selective',verify=os.getenv('TL_TRAJECTORY_VERIFY')=='1')
