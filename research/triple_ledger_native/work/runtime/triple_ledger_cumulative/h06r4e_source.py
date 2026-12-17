"""Exact original 4E source functions and pinned populations, no training."""
import ast,ctypes as C,hashlib,importlib.util,itertools,json,types,zipfile
from pathlib import Path
from functools import lru_cache
import numpy as np,pandas as pd
W=Path(__file__).resolve().parent;D=W/'original_h06r_cycle4e';RAW=W.parent/'tl_range05_scratch/raw';ORACLES=W.parent/'TL_V16_MASK_REPAIR_WORK/archives'
FZ=W/'original_hft/HybridGate_ENTRY_FREEZE_V21_20261128';PINS={Path(n).name:h for h,n in (l.split() for l in (FZ/'audit/RAW_QUOTES.sha256').read_text().splitlines())}
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
spec=importlib.util.spec_from_file_location('_4e_frozen_entries',FZ/'load_entries.py');freeze=importlib.util.module_from_spec(spec);spec.loader.exec_module(freeze)
Q=freeze.Q
CONFIGS=['R99 broad','R64 balanced','R61 broad','R120 volume broad','source']
AGES=[1000,3000,5000,10000,15000,20000];HS=[1000,3000,5000,8000];LS=[0,1000]
KEYS=list(itertools.product(AGES,range(2),range(3),range(2),range(3),range(2),range(2),HS,LS));COL=['eligible','known','delta_sum','delta_sq','positive','gain25','loss25','immediate_positive'];IDX=['age_ms','side','state','adverse100','renewal','fib_state','spread_expansion','horizon_ms','latency_ms'];BASE=pd.DataFrame(KEYS,columns=IDX)
P=C.c_void_p;lib=C.CDLL(str(W/'h06r4e_original_atlas.so'));lib.atlas.argtypes=[P,C.c_int,P,P,P,C.c_int,P,P];lib.atlas.restype=None;ptr=lambda x:x.ctypes.data

def funcs(path,names,env):
 tree=ast.parse(path.read_text());body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names];assert {n.name for n in body}==set(names);exec(compile(ast.Module(body=body,type_ignores=[]),str(path),'exec'),env);return env
@lru_cache(maxsize=2)
def raw(m):
 p=RAW/f'month{m:02}.bin';assert sha(p)==PINS[p.name];return np.memmap(p,Q,'r')
@lru_cache(maxsize=2)
def oracle_pin(m):
 pins=json.loads((D/'dependencies.json').read_text());n=next(k for k in pins if k.startswith('R9_JAN' if m==1 else 'R9_FEB'));assert sha(ORACLES/n)==pins[n]['sha256'];return n
R=next((W/'original_h06r_dependencies').glob('*CYCLE1*'))/'H06R/research.py'
H=funcs(R,['source'],dict(np=np,pd=pd,zipfile=zipfile,B=ORACLES))
def source(m,q):oracle_pin(m);return H['source'](m,q)
h=types.SimpleNamespace(raw=raw,source=source,load_entries=freeze.load_entries,sha=sha)
A=funcs(D/'run.py',['native','independent','main'],dict(np=np,pd=pd,json=json,D=D,h=h,ptr=ptr,lib=lib,AGES=AGES,HS=HS,LS=LS,CONFIGS=CONFIGS,KEYS=KEYS,COL=COL,IDX=IDX,BASE=BASE))
T=funcs(D/'transfer.py',['group','predict','main'],dict(np=np,pd=pd,json=json,D=D,IDX=['age_ms','side','state','horizon_ms','latency_ms'],FULL=['age_ms','side','state','horizon_ms','latency_ms','adverse100','renewal','fib_state','spread_expansion'],CNT=COL,TARGETS=['cash','positive','gain','loss','coverage'],NUM=['delta_sum','positive','gain25','loss25','known'],DEN=['known']*4+['eligible']))
def population(m,c,q):
 if c=='source':return source(m,q)
 z=freeze.load_entries(m,c);f,s=z['fill_ordinal'],z['side'];assert np.array_equal(q['t'][f],z['fill_ms']) and np.array_equal(q['b'][f],z['fill_bid_cents']) and np.array_equal(q['a'][f],z['fill_ask_cents']);return f,s
def gaps(q):return np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4')
def frame(a):
 x=pd.concat([BASE,pd.DataFrame(a,columns=COL)],axis=1);return x[x.eligible>0].copy()
