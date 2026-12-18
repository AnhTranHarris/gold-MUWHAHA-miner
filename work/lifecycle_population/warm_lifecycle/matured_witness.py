"""Native bounded quote-witness service configuration and exact QC receipts."""
import ctypes as C
import os
from pathlib import Path

LANES=('v12','v13','v13_near','v14','v15','v17','v19')
COUNTS=('requests','witness_hits','witness_builds','fallbacks','verified','original_quote_visits')
WORK=('block_builds','block_hits','new_quote_visits','witness_high_water','block_high_water','expired_witnesses','expired_blocks','maximum_observation_age_ms')

def configure(engine):
    lib=C.CDLL(str(Path(engine).resolve()))
    f=lib.hg_matured_witness_config;f.argtypes=[C.c_int,C.c_int];f.restype=C.c_int
    mode=os.getenv('TL_WITNESS_BLOCKS','1')
    if mode not in ('0','1'):raise ValueError('unsupported witness aggregation mode')
    assert f(int(os.getenv('TL_WITNESS_VERIFY')=='1'),int(mode))

def receipt(engine):
    lib=C.CDLL(str(Path(engine).resolve()))
    f=lib.hg_matured_witness_stats;f.argtypes=[C.POINTER(C.c_uint64),C.c_int];f.restype=C.c_int
    n=len(LANES)*len(COUNTS);a=(C.c_uint64*(n+len(WORK)))();assert f(a,len(a))
    lanes={name:dict(zip(COUNTS,a[i*len(COUNTS):(i+1)*len(COUNTS)])) for i,name in enumerate(LANES)}
    work=dict(zip(WORK,a[n:]))
    for name,r in lanes.items():
        assert r['requests']==r['witness_hits']+r['witness_builds']+r['fallbacks'],(name,r)
        if os.getenv('TL_WITNESS_VERIFY')=='1':assert r['verified']==r['witness_hits']+r['witness_builds'],(name,r)
    assert work['maximum_observation_age_ms']<=120000
    assert work['witness_high_water']<=4096 and work['block_high_water']<=4096
    return dict(lanes=lanes,work=work,blocks=os.getenv('TL_WITNESS_BLOCKS','1')=='1',verify=os.getenv('TL_WITNESS_VERIFY')=='1')
