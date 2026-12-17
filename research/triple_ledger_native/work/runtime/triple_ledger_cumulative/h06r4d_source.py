"""Original 4D surface reproduction with immutable archived heads, no fitting."""
import os,ctypes as C,json,tempfile,inspect,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np,pandas as pd
from h06r4c_pretraining import W,H as HH,O,lib as grid,A as FOUR_A,K as FOUR_C,CONFIGS as CS,F,S,NA,INF,original_defs,sha,ptr,immutable_npz,freeze,verify_oracle
D=W/'original_h06r_cycle4d';RAW=W.parent/'tl_range05_scratch/raw';P=C.c_void_p
lib=C.CDLL(str(W/'h06r4d_original_surface.so'));lib.labels.argtypes=[P,C.c_int,P,P,P,P,C.c_int,P,P,P];lib.labels.restype=None;lib.mark.argtypes=[P,P,P,P,C.c_int,P];lib.mark.restype=None
HS=np.array([0,250,1000,3000,5000,8000,12000]);LS=[0,1000];H=len(HS);L=len(LS);K=6;STRESSES=[0,250,500,1000];CONFIGS=list(CS);MODES=['tick','structural'];ROLES=['harvest','survive','runner','recover','cooperative']
PINS={Path(n).name:h for h,n in (line.split() for line in (W/'original_hft/HybridGate_ENTRY_FREEZE_V21_20261128/audit/RAW_QUOTES.sha256').read_text().splitlines())}
def raw(m):
 p=RAW/f'month{m:02}.bin';assert sha(p)==PINS[p.name];return np.memmap(p,freeze.Q,'r')
h=SimpleNamespace(grade=HH['grade'],source=HH['source'],raw=raw,sha=sha,load_entries=freeze.load_entries);a=SimpleNamespace(lib=grid,score=O['score'])
# The original sampling uses the 4C reference and excludes the exact original 4A sample.
def sample(m,c):
 z=h.load_entries(m,c);f=z['fill_ordinal'];s=z['side'];r=immutable_npz(FOUR_C/f'decisions_{m}.npz')[c].astype('i4');old=immutable_npz(FOUR_A/f'decisions_{m}.npz')[c+'_sample_index'];pool=np.setdiff1d(np.arange(len(f)),old,assume_unique=True);i=CONFIGS.index(c);idx=np.sort(np.random.default_rng(94000+m+100*i).choice(pool,min(len(pool),3000 if i==0 else 1000),False));return idx,f[idx],s[idx],r[idx]
# Extract the original executable functions verbatim, adapting only source locations.
E=original_defs(D/'run.py',('gapof','data','basis','ridge','fit','predict','policy','metrics','get','train','forecast','qa','main'),(),dict(np=np,pd=pd,json=json,D=D,h=h,a=a,lib=lib,ptr=ptr,sample=sample,F=F,S=S,NA=NA,INF=INF,HS=HS,LS=LS,H=H,L=L,K=K,STRESSES=STRESSES,CONFIGS=CONFIGS,MODES=MODES,ROLES=ROLES))
def fit_counts(q,gap,f,s,r,d,fitmask,mode):
 inspect.signature(E['fit']).bind(q,gap,f,s,r,d,fitmask,mode)
 x,o,g,mark,y,mn,el=d;counts=[];jobs=0;refs=[h.grade(q,gap,f,s,r,lat)[:2] for lat in LS]
 for k in range(6):
  i,j=np.where(fitmask[:,None]&(g==k)&(o>0));i,j=i[::2],j[::2];z=E['basis'](x[i,j],mode);v=mark[i,j];assert np.isfinite(z).all()
  for l,lat in enumerate(LS):
   bv,bk=refs[l];good=(y[i,j,0,l]!=NA)&bk[i];early=np.clip(y[i[good],j[good],0,l]+v[good]-bv[i[good]],-3000,3000).astype('f4');assert len(z[good])==len(early);jobs+=1
   for b in range(H):
    yy=y[i,j,b,l];valid=el[i,j,b,l]>0;good=valid&(yy!=NA);coverage=good[valid].astype('f4');tg=yy[good];target=np.column_stack([np.clip(tg,-3000,3000),tg<-25,tg>25,tg+v[good]>0,np.minimum(3000,np.maximum(0,-mn[i[good],j[good],b,l]))]).astype('f4');assert len(z[valid])==len(coverage) and target.shape==(len(z[good]),5);assert np.isfinite(target).all();counts.append([k,b,lat,int(valid.sum()),int(good.sum())]);jobs+=2
 return counts,jobs

def verify_month(m):
 import types
 verify_oracle(m);frozen=immutable_npz(D/f'models_{m}.npz');jobs=0
 # Source train() remains original, but fit is an immutable bank supplier.
 # No solver or model update is executed.
 def frozen_fit(q,gap,f,s,r,d,mask,mode):
  nonlocal jobs
  counts,n=fit_counts(q,gap,f,s,r,d,mask,mode);jobs+=n
  return frozen[mode+'_surface'],frozen[mode+'_early'],counts
 with tempfile.TemporaryDirectory(prefix='4d_frozen_') as tmp:
  out=Path(tmp);env=dict(E,D=out,fit=frozen_fit,ridge=lambda *args:(_ for _ in ()).throw(AssertionError('training locked')))
  # Bind all original functions to one namespace so train() uses the frozen supplier.
  for k,v in E.items():
   if isinstance(v,types.FunctionType) and v.__globals__ is E and k not in ('fit','ridge'):env[k]=types.FunctionType(v.__code__,env,v.__name__,v.__defaults__,v.__closure__)
  env['main'](m)
  for n in ('score','cal','fit','forecast','atlas'):
   a=D/f'{n}_{m}.csv';b=out/a.name
   if a.stat().st_size<=1:assert a.read_bytes()==b.read_bytes(),n
   else:pd.testing.assert_frame_equal(pd.read_csv(b),pd.read_csv(a),check_dtype=False,check_exact=True)
  for n in ('decisions','models'):
   aa=immutable_npz(D/f'{n}_{m}.npz');bb=immutable_npz(out/f'{n}_{m}.npz');assert set(aa)==set(bb)
   for k in aa:np.testing.assert_array_equal(aa[k],bb[k])
  assert json.loads((out/f'gates_{m}.json').read_text())==json.loads((D/f'gates_{m}.json').read_text())
  old=json.loads((D/f'complete_{m}.json').read_text());new=json.loads((out/f'complete_{m}.json').read_text());assert old['label_checks']==new['label_checks'] and old['prefix_checks']==new['prefix_checks']
  return dict(month=m,schedule_paths=sum(len(v) for k,v in immutable_npz(out/f'decisions_{m}.npz').items() if k.endswith('_sample_index')),source_paths=1000,request_coordinates=sum(len(v) for k,v in immutable_npz(out/f'decisions_{m}.npz').items() if not k.endswith('_sample_index')),label_checks=new['label_checks'],prefix_checks=new['prefix_checks'],fit_argument_groups=jobs,calibration_rows=0 if m==1 else len(pd.read_csv(out/f'cal_{m}.csv')),forecast_rows=0 if m==1 else len(pd.read_csv(out/f'forecast_{m}.csv')),atlas_rows=len(pd.read_csv(out/f'atlas_{m}.csv')),fit_called=False)
