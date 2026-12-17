"""Larger original predicted-side schedule fixture; no historical outcome side.
Load only frozen inference functions, no fitting or original file mutation.
"""
import os,sys,ast,pathlib,ctypes as C,json,hashlib
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd,lightgbm as lgb
from lightgbm.basic import _LIB,_safe_call
from scipy.stats import t as tdist
W=pathlib.Path(__file__).resolve().parent;D=W/'original_hft';R=W/'original_plerci';RAW=W.parent/'tl_range05_scratch/raw'
os.environ.update(DDEI_WORK=str(D),H06_WORK=str(D),H06_RAW=str(RAW),DDEI_RAW=str(RAW))
sys.path.insert(0,str(D/'HFT09'));import run09 as M
A=M.A7;S=M.U.S7
from load_entries import load_entries,Q
P=C.c_void_p;I=C.c_int;ptr=lambda a:a.ctypes.data
def original_defs(path,names,env):
 t=ast.parse(path.read_text());nodes=[x for x in t.body if (isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in names) or (isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id in names for y in x.targets))];exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),env)
original_defs(D/'native/reference_precompute.py',{'TARGET','HORIZON','geometry','predict7'},globals());original_defs(D/'r03/fast_cache.py',{'cache_hft'},globals());original_defs(R/'protected_inference_helpers.py',{'Fast','Protection'},globals());original_defs(R/'protected_run_clean.py',{'protective_scores'},globals())
for m,n in [(5,35116),(4,100000)]:
 q=np.memmap(RAW/f'month{m:02}.bin',Q,'r')[:n];a=load_entries(m);a=a[a['fill_ordinal']<len(q)];f=np.ascontiguousarray(a['fill_ordinal'],'i4');s=np.ascontiguousarray(a['side'],'i1');assert np.array_equal(a['fill_ms'],q['t'][f]);ff=np.repeat(f,2);ss=np.tile(np.array([0,1],'i1'),len(f));z=cache_hft(q,ff,ss,m,True);print('HFT',m,len(f),len(z['j7']),flush=True);a=Protection(q,ff,ss,m);p=protective_scores(a,q,ff,ss,f);assert np.isfinite(p).all();np.savez_compressed(W/f'plerci_veto_hft_m{m}_{n}.npz',f=ff,s=ss,chosen=s,**z);np.savez_compressed(W/f'plerci_veto_protection_m{m}_{n}.npz',off=a.off,j=a.j,kind=a.typ,p=p,ep=a.ep,weight=a.weight,buffer=a.buffer,chain=a.chain);print('DONE',m,n,len(f),len(a.j),flush=True)
