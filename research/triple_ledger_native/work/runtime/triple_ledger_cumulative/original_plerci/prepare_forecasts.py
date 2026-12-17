"""Frozen source-exact protection forecasts; no refitting or retrospective sides."""
import os,sys,ast,pathlib,ctypes as C,json
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd,lightgbm as lgb
from lightgbm.basic import _LIB,_safe_call
from scipy.stats import t as tdist
R=pathlib.Path(__file__).resolve().parent;W=R.parent
P=C.c_void_p;I=C.c_int;ptr=lambda a:a.ctypes.data
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
def load(p,names):
 tree=ast.parse(p.read_text());nodes=[x for x in tree.body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in names];exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),globals())
load(R/'protected_inference_helpers.py',{'Fast','Protection','original_defs'});load(R/'protected_run_clean.py',{'protective_scores'})
if __name__=="__main__":
 for m in map(int,sys.argv[1:] or [2,3]):
  q=np.fromfile(W.parent/'work_route/raw'/f'month{m:02}.bin',Q,count=35116);z=dict(np.load(W/'original_hft'/f'forecast_fixture_{m}.npz'));f=z['f'];s=z['s'];a=Protection(q,f,s,m);p=protective_scores(a,q,f,s,f[::2]);assert np.isfinite(p).all() and np.isfinite(a.ep).all();np.savez_compressed(R/f'forecast_{m}.npz',off=a.off,j=a.j,kind=a.typ,p=p,ep=a.ep,weight=a.weight,buffer=a.buffer,chain=a.chain);print(m,len(f),len(a.j),a.weight,a.buffer,p.shape,flush=True)
