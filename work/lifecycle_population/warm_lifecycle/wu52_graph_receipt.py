import ctypes as C
def receipt(engine):
    lib=C.CDLL(str(engine))
    fn=lib.hg_wu52_calendar_stats;fn.argtypes=[C.POINTER(C.c_uint64)];fn.restype=C.c_int
    data=(C.c_uint64*54)();assert fn(data)
    names=('original_pending_visits','scheduled_visits','heap_pushes','rebuilds','frontiers','verified_frontiers')
    return {str(k+11):dict(zip(names,list(data)[6*k:6*k+6])) for k in range(9)}
