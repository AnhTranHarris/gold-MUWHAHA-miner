"""Measure first-use compilation separately, without changing JIT code or cache."""
from time import perf_counter
from pathlib import Path
from functools import wraps
ROWS=[]

def install():
    from numba.core.dispatcher import Dispatcher
    original=Dispatcher._compile_for_args
    @wraps(original)
    def observe(self,*args,**kw):
        start=perf_counter()
        try:return original(self,*args,**kw)
        finally:
            f=self.py_func
            ROWS.append({'function':f.__name__,'file':Path(f.__code__.co_filename).name,
                         'wall_seconds':perf_counter()-start})
    Dispatcher._compile_for_args=observe

def receipt():
    return {'calls':len(ROWS),'wall_seconds':sum(x['wall_seconds'] for x in ROWS),'events':ROWS}
