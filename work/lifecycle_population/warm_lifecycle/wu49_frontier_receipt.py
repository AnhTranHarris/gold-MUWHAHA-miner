import ctypes as C
def receipt(lib):
    f=lib.hg_wu49_stats
    f.argtypes=[C.c_void_p];f.restype=C.c_int
    data=(C.c_uint64*3)()
    if f(C.addressof(data))!=1:raise RuntimeError('frontier scheduler receipt')
    return dict(zip(('deadline_checks','skipped_pending_passes','avoided_pending_visits'),map(int,data)))
