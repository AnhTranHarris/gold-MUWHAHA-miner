"""Verify retained native V11 union against archived original C++ router.
Use exact threshold tables; no LightGBM required for policy-only comparison.
"""
from pathlib import Path
import ast,ctypes as C,sys
import numpy as np,pandas as pd
root=Path(sys.argv[1]); lib=Path(sys.argv[2]);parent=Path(sys.argv[3])
P=C.c_void_p;I=C.c_int
tree=ast.parse((root/'v11_event_source.py').read_text())
cls=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='OriginalEvents')
cls.body=[x for x in cls.body if isinstance(x,ast.FunctionDef) and x.name in ('route','policy')]
scope=dict(np=np,ptr=lambda x:P(x.ctypes.data))
exec(compile(ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[])),str(root/'v11_event_source.py'),'exec'),scope)
o=scope['OriginalEvents']();o.th={};o.nth={}
r=C.CDLL(str(root/'v11_router.so'))
o.merge=r.merge_route;o.pressure=r.merge_pressure
o.merge.restype=o.pressure.restype=I
o.merge.argtypes=[I,I]+[P]*5+[C.c_double]+[P]*7+[I,P,P]
o.pressure.argtypes=[I,I]+[P]*5+[C.c_double]+[P]*7+[C.c_double,P,P]
cal=pd.read_csv(root/'original_v11/event_calibration.csv');c=pd.read_csv(root/'original_v11/competitive_calibration.csv')
names=['R50_clock','R51_quality','R52_cash','R53_probe_union','R54_volume','R55_polarity','R56_capacity']
for md in (0,1):
 a=pd.read_csv(root/'original_v10'/f'expanded_calibration_{md}.csv');m=9
 o.nth[md,m]=float(a[(a.month==m)&(a.model=='R40_coverage')].threshold.iloc[0])
 o.th[md,m]=np.r_[cal[(cal.schedule==md)&(cal.month==m)].set_index('model').reindex(names[:5]).event_threshold.to_numpy(),c[(c.schedule==md)&(c.month==m)].set_index('model').reindex(names[5:])[['threshold_extreme','threshold_recovery','threshold_both']].to_numpy().ravel(),c[(c.schedule==md)&(c.month==m)&(c.model=='R56_capacity')].pressure_penalty.to_numpy()]
E=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('reason','<i4'),('native','<i4'),('y','<i4',(2,))],align=True)
s=parent.read_text();s=s[s.index('U=C.CDLL'):];s=s.replace("str(Path(__file__).resolve().parent/'union.so')","str(lib)")
exec(compile(s,str(parent),'exec'),dict(C=C,np=np,Path=Path,lib=lib,o=o,E=E))
