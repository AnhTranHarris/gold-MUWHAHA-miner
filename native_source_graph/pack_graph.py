"""Lossless, immutable original V19/V20/V21 source graph bank, no fitting."""
from pathlib import Path
import sys,struct,json,hashlib
import numpy as np,pandas as pd,joblib
root=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2])
sys.path.insert(0,str(root))
from v19_source import MAIN as M19,PAIR as P19
from v20_source import MAIN as M20,PASS as P20
from v21_source import MAIN as M21,RENEW as R21
arrays={};pins={}
def pin(p):
 p=Path(p);rel=str(p.relative_to(root));h=hashlib.sha256(p.read_bytes()).hexdigest()
 if rel in pins:assert pins[rel]==h
 else:pins[rel]=h
 return p
def add(k,x):
 assert k not in arrays;k0=np.asarray(x)
 # Original coefficients are f32; preserve thresholds/forest splits as f64.
 if k0.dtype.kind=='i':a=np.ascontiguousarray(k0,dtype='<i4');typ=2
 elif k0.dtype.kind=='f' and k0.dtype.itemsize==8:a=np.ascontiguousarray(k0,dtype='<f8');typ=1
 else:a=np.ascontiguousarray(k0,dtype='<f4');typ=0
 arrays[k]=(typ,a)
def npz(p,k):
 with np.load(pin(p),allow_pickle=False) as z:
  for n in z.files:
   if z[n].ndim:add(k+n,z[n])
def table(p,k,names):
 a=pd.read_csv(pin(p))
 for mode in range(2):
  z=a[a.schedule==mode].set_index('model')
  # Parent and fallback rows may have NaN thresholds; preserve.
  add(k+str(mode),z.reindex(names)[['buy','sell']].to_numpy('f8'))
a=root/'original_v9'
for md in range(2):
 c=pd.read_csv(pin(a/f'calibration_{md}.csv'));ad=pd.read_csv(pin(a/f'adaptive_calibration_{md}.csv'))
 for m in range(1,10):
  k=f'9/{m}/{md}/';npz(a/f'coeff_{md}_{m}.npz',k)
  add(k+'th',np.r_[c[c.month==m].threshold.to_numpy(),ad[ad.month==m].threshold.to_numpy()])
from v17_source import NAMES as N17
rng=np.random.default_rng(1701)
add('17/A',rng.normal(0,.22,(156,32)).astype('f4'));add('17/phase',rng.uniform(-np.pi,np.pi,32).astype('f4'))
for m in range(1,10):
 a=root/'original_v17';tag=f'17/{m}/';c=pd.concat([pd.read_csv(pin(a/f'calibration_{m}.csv')),pd.read_csv(pin(a/f'regime_calibration_{m}.csv'))])
 for mode in range(2):
  z=c[c.schedule==mode].set_index('model').loc[N17]
  v=z[['buy','sell']].to_numpy('f8');add(tag+f'c/{mode}',v);add(tag+f'fb/{mode}',z.fallback.to_numpy('i4'))
  # Preserve the effective two adjacent doubles consumed by the original
  # pointer ABI; logical correction heads use their actual row values.
  import ctypes
  add(tag+f'abi/{mode}',np.array([list((ctypes.c_double*2).from_address(v[j].ctypes.data)) for j in range(len(v))],'f8'))
  if m>1:
   npz(a/f'heads_{mode}_{m}.npz',tag+f'h/{mode}/');npz(a/f'regime_heads_{mode}_{m}.npz',tag+f'g/{mode}/')
from v18_source import FIX,PRO,COMP
import torch
a=root/'original_v18';cal=pd.read_csv(pin(a/'probe_calibration.csv'))
for m in range(1,10):
 tag=f'18/{m}/';c=pd.read_csv(pin(a/f'calibration_{m}.csv'));cc=pd.read_csv(pin(a/f'comp_calibration_{m}.csv'))
 for md in range(2):
  v=c[c.schedule==md].set_index('model').loc[FIX][['buy','sell']].to_numpy('f8');add(tag+f'c/{md}',v)
  v=cal[(cal.schedule==md)&(cal.month==m)].set_index('model').loc[PRO][['buy','sell']].to_numpy('f8');add(tag+f'p/{md}',v)
  z=cc[cc.schedule==md].set_index('model').loc[COMP];v=z[['buy','sell']].to_numpy('f8')
  add(tag+f'abi/{md}',np.array([list((ctypes.c_double*2).from_address(v[j].ctypes.data)) for j in range(len(v))],'f8'));add(tag+f'fb/{md}',z.fallback.to_numpy('i4'))
 if m>1:
  for side in range(2):
   d=torch.load(pin(a/f'net_{m}_{side}.pt'),map_location='cpu',weights_only=False)
   k=tag+f'n/{side}/';add(k+'mu',d['mu']);add(k+'sd',d['sd'])
   for name,v in d['state'].items():
    x=v.detach().numpy();add(k+name,x.T.copy() if x.ndim==2 else x)
rng=np.random.default_rng(190121);A=rng.normal(0,.13,(78,24)).astype('f4');phase=rng.uniform(-np.pi,np.pi,24).astype('f4')
add('19/A',A);add('19/phase',phase)
delay=json.loads(pin(root/'r124_recovered_calibration.json').read_text())
assert delay['status']=='PASS_ORIGINAL_ARCHIVED_DECISION_PARITY' and delay['fit_called'] is False
for row in delay['months']:
 for d in row['delays']:add(f"19/{row['month']}/delay/{d['mode']}/{d['stage']}",np.array([np.inf if x is None else x for x in d['threshold']],'f8'))
for m in range(1,10):
 a=root/'original_v19';tag=f'19/{m}/'
 table(a/f'calibration_{m}.csv',tag+'cal/',M19)
 table(a/f'paired_calibration_{m}.csv',tag+'pc/',P19)
 if m>=2:
  for k in range(3):npz(a/f'heads{m}_{k}.npz',tag+f'h/{k}/')
  for k in (1,2):npz(a/f'paired_heads{m}_{k}.npz',tag+f'p/{k}/')
 if m>=3:
  for md in range(2):
   for k in (1,2):
    for it,name in enumerate(('wait','paired_gate')):npz(a/f'{name}{m}_{md}_{k}.npz',tag+f'g/{md}/{k}/{it}/')
 a=root/'original_v20';tag=f'20/{m}/'
 table(a/f'calibration_{m}.csv',tag+'c/',M20);table(a/f'pass_calibration_{m}.csv',tag+'pc/',P20)
 if m>=2:
  npz(a/f'heads{m}.npz',tag+'h/');npz(a/f'pass_heads{m}.npz',tag+'p/')
 if m>=3:npz(a/f'gates{m}.npz',tag+'g/')
 a=root/'original_v21';tag=f'21/{m}/'
 table(a/f'calibration_{m}.csv',tag+'c/',M21);table(a/f'renewal_calibration_{m}.csv',tag+'rc/',R21)
 with np.load(pin(a/f'renewal_pred{m}.npz')) as z:add(tag+'gate_models',z['gate_models'])
 if m>=2:
  with np.load(pin(a/f'renewal_table{m}.npz')) as z:add(tag+'table',z['table'])
  bank=joblib.load(pin(a/f'model{m}.joblib'))
  for k in range(2):
   for name,z in zip(('mu','sd','c','tab'),bank[k]):add(tag+f'mix/{k}/'+name,z)
  for k in range(2,4):
   model,tables=bank[k]
   for i,(t,tab) in enumerate(zip(model.estimators_,tables)):
    tr=t.tree_;base=tag+f'forest/{k}/{i}/'
    for name,z in [('feature',tr.feature),('l',tr.children_left),('r',tr.children_right),('th',tr.threshold),('tab',tab)]:add(base+name,z)
   add(tag+f'forest/{k}/n',np.array([len(tables)],'i4'))
 else:add(tag+'table',np.zeros((2,972,14),'f4'))
# Verify immutable archive manifest if listed. Pins are retained for reproduction.
for d in ('original_v19','original_v20','original_v21'):
 manifests=list((root/d).glob('RECOVERED.sha256'))
 for manifest in manifests:
  for line in manifest.read_text().splitlines():
   parts=line.split(maxsplit=1)
   if len(parts)!=2:continue
   sha,name=parts;name=name.lstrip('*');key=str(Path(d)/Path(name).name)
   if key in pins:assert pins[key]==sha,(key,pins[key],sha)
with out.open('wb') as f:
 f.write(b'TLGRAPH1');f.write(struct.pack('<I',len(arrays)))
 for k,(typ,a) in sorted(arrays.items()):
  b=k.encode();f.write(struct.pack('<III',len(b),typ,a.size));f.write(b);f.write(a.tobytes())
out.with_suffix('.pins.json').write_text(json.dumps({'pins':pins,'bank_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'no_fit':True},indent=2)+'\n')
print(len(arrays),len(pins),out.stat().st_size)
