"""Isolated independent H06R4B witness optimization from WU17.
Original trajectory, original surface inference and all original observer state
remain active. Only the witnessed received-prefix bar reconstruction changes.
"""
import inspect,hashlib,textwrap
from pathlib import Path
from .incremental_grid import witness,STATS

def install(verify=False):
    import h06r4b_event_connection as m
    base=m.HazardEvent;original=base.observe
    if hashlib.sha256(Path(inspect.getfile(original)).read_bytes()).hexdigest()!='1c561a64e10cbd3098cb23106a0c9d507a0027e3566bd7cfdc706b62dddde027':
        raise RuntimeError('H06R4B original witness pin mismatch')
    src=textwrap.dedent(inspect.getsource(original))
    a="e=grid.make(ptr(self.q),j+1)\n   try:xx,oo,gg,*_=grid_scan(e,[f],[s],[j-f],False)\n   finally:grid.destroy(e)"
    if src.count(a)!=1:raise RuntimeError('H06R4B original witness hook mismatch')
    def check(self,f,s,j):return witness(self.q,f,s,j,m.grid,m.grid_scan,verify)
    g=dict(original.__globals__,_wu18_witness=check)
    exec(compile(src.replace(a,'xx,oo,gg=_wu18_witness(self,f,s,j)'),'<WU18 independent physical-prefix witness>','exec'),g)
    base.observe=g['observe']
    return original

def receipt():return dict(STATS)
