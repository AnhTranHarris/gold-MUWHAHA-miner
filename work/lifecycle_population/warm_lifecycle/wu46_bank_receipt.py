import ctypes as C
def receipt(engine):
    lib=C.CDLL(str(engine));fn=lib.hg_wu46_bank_stats
    fn.argtypes=[C.POINTER(C.c_uint64)];fn.restype=C.c_int
    a=(C.c_uint64*4)();assert fn(a)
    r=dict(zip(('direct_role_switches','default_context_exchanges','paired_blocks','settlement_default_deliveries'),a))
    assert r['direct_role_switches']>0 and r['paired_blocks']>0
    return r
