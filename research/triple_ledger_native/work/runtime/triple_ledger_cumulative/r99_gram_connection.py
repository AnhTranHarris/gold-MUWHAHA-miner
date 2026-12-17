"""Read-only original R99 historical dependency and native recipient binding.
No training, residual update, coefficient substitution, or order authority.
"""
import ast, ctypes as C, hashlib, inspect, json
from functools import lru_cache
from pathlib import Path
from dataclasses import dataclass
import numpy as np
ROOT=Path(__file__).resolve().parent

def digest(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

@dataclass(frozen=True)
class Prior:
    mode:int
    month:int
    role:str
    side:int
    training_end_ms:int
    weights:np.ndarray
    inverse:np.ndarray

class HistoricalGram:
    def __init__(self,root=ROOT):
        self.root=Path(root); self.receipts={}
        for mode in (0,1):
            z=json.loads((self.root/f'r99_gram_receipt_{mode}.json').read_text())
            if z['status']!='COMPLETE' or z['fit_executed'] or z['update_executed'] or z['authority_changed']: raise ValueError('unqualified recovery receipt')
            self.receipts[mode]={r['month']:r for r in z['months']}
        # Bind the original Woodbury callable's interface; never execute it here.
        src=self.root/'original_r99/run.py'
        node=next(n for n in ast.parse(src.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='residual')
        e={'np':np}; exec(compile(ast.Module(body=[node],type_ignores=[]),str(src),'exec'),e)
        self._update_signature=inspect.signature(e['residual'])
    @lru_cache(maxsize=32)
    def _bank(self,mode,month):
        if mode not in (0,1) or not 2<=month<=9: raise ValueError('no original prior for schedule/month')
        r=self.receipts[mode][month]
        p=self.root/'original_r99/historical_gram'/f'geometry_r99_{mode}_{month}.npz'
        w=self.root/'original_v16'/f'policy_heads_{mode}_{month}.npz'
        keys={f'{k}{s}' for k in ('actual','virtual','direct') for s in (0,1)}
        if (not r['archived_parent_and_counter_receipt_match'] or set(r['qualified'])!=keys or not all(r['qualified'].values()) or max(r['frozen_coefficient_residual'].values())>=2e-4 or digest(p)!=r['geometry_sha256'] or digest(w)!=r['head_sha256']): raise ValueError('historical Gram qualification/hash failure')
        with np.load(p,allow_pickle=False) as a,np.load(w,allow_pickle=False) as b:
            if set(a.files)!=keys or not keys<=set(b.files): raise ValueError('prior roles incomplete')
            result={}
            for key in keys:
                role=key[:-1];side=int(key[-1]);n=318 if role=='direct' else 239; width={'direct':4,'actual':2,'virtual':1}[role]
                G=a[key];W=b[key]
                if G.shape!=(n,n) or W.shape!=(n,width) or not np.isfinite(G).all() or not np.isfinite(W).all() or not np.allclose(G,G.T,rtol=0,atol=1e-8): raise ValueError('historical matrix dimensions or symmetry')
                np.linalg.cholesky(G)
                # Byte-backed arrays cannot be made writeable by a consumer.
                G=np.frombuffer(G.tobytes(),dtype=G.dtype).reshape(G.shape);W=np.frombuffer(W.tobytes(),dtype=W.dtype).reshape(W.shape)
                result[key]=Prior(mode,month,role,side,int(r['training_end_ms']),W,G)
        return result
    def prior(self,mode,month,role,side,decision_ms):
        if role not in ('actual','virtual','direct') or side not in (0,1): raise ValueError('no original prior for this role/side')
        p=self._bank(mode,month)[role+str(side)]
        stamp=np.datetime64(int(decision_ms),'ms').astype('datetime64[M]')
        if stamp!=np.datetime64(f'2026-{month:02d}','M') or p.training_end_ms>=decision_ms: raise ValueError('prior unavailable at decision clock')
        return p
    def bind_update_arguments(self,prior,X,x,targets):
        """Shape-check the original future update's arguments only; never invoke it."""
        if X.ndim!=2 or x.shape!=(X.shape[1],) or targets.shape!=(len(X),prior.weights.shape[1]) or X.shape[1]!=len(prior.weights) or not all(np.isfinite(a).all() for a in (X,x,targets)): raise ValueError('incompatible original residual inputs')
        return self._update_signature.bind(X,prior.weights,x,np.arange(len(X)),targets,prior.inverse)

class NativeRecipient:
    """Reads the existing native strict R99 own/peer endpoint; no new route callback."""
    def __init__(self,library,history):
        self.history=history;self.read=library.hg_aovl_r99_evidence;self.count=library.hg_aovl_lane_count
        p=C.c_void_p;i=C.c_int;l=C.c_int64
        self.read.argtypes=[p,i,i,i,i,i,l,p,p,p,p];self.read.restype=i
        self.count.argtypes=[p,i,i,i,i];self.count.restype=i
    def lane(self,handle,q,mode,month,recipient,side,teacher,teacher_side,frontier):
        if not (0<=frontier<len(q)) or mode not in (0,1) or not 1<=month<=9 or recipient not in (0,1,2) or side not in (0,1) or teacher not in (-1,0,1,2) or teacher==recipient or teacher_side not in (0,1):raise ValueError('invalid received quote frontier or lane')
        now=int(q['t'][frontier]);prior=None if recipient==2 or month==1 else self.history.prior(mode,month,('actual','virtual')[recipient],side,now)
        result=[];m=np.zeros(13,'i8');x=np.zeros(239,'f4');y=np.zeros(2,'f4');peer=np.zeros(2,'f4')
        for k in range(self.count(handle,recipient,side,teacher,teacher_side)):
            if not self.read(handle,recipient,side,teacher,teacher_side,k,frontier,*[a.ctypes.data for a in (m,x,y,peer)]):continue
            if not (tuple(m[5:9])==(recipient,side,teacher,teacher_side) and m[2]<m[1]<frontier and m[3]<frontier and (teacher<0 or m[4]<frontier) and m[9]>now-120000 and m[10]==now and m[11]==(2 if recipient==0 else 1) and np.isfinite(x).all() and np.isfinite(y[:m[11]]).all() and m[12]==(0 if teacher<0 else 2 if teacher==0 else 1) and np.isfinite(peer[:m[12]]).all()):raise ValueError('native maturity or domain mismatch')
            result.append((m.copy(),x.copy(),y[:m[11]].copy(),peer[:m[12]].copy()))
        return prior,result # Loss evidence is preserved with no fabricated historical prior.
