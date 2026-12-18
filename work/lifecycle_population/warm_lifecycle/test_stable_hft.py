import sys,pathlib,numpy as np
D=pathlib.Path.cwd()/'work';sys.path[:0]=[str(D/'runtime/triple_ledger_cumulative'),str(D/'hold_wu01'),str(D/'lifecycle_population/warm_lifecycle')]
from hold_port import A,S,cache_hft
from stable_hft import scoped,matmul,STATS
from collections import Counter
rng=np.random.default_rng(5518)
def compare(a,b):
 assert a.keys()==b.keys()
 counts={}
 for k in a:
  x,y=a[k],b[k];assert x.shape==y.shape and x.dtype==y.dtype
  if not np.array_equal(x,y,equal_nan=True):
   counts[k]=(int(np.count_nonzero(x!=y)),float(np.max(np.abs(x-y),initial=0)))
 return counts
def merge(ps):
 r={}
 for k in ps[0]:
  if k in ('off7','off9','h7off'):
   parts=[p[k][1:] for p in ps];r[k]=np.r_[np.int32(0),np.cumsum(np.concatenate([np.diff(p[k]) for p in ps]),dtype='i4')]
  else:r[k]=np.concatenate([p[k] for p in ps])
 return r
month=int(sys.argv[1]) if len(sys.argv)>1 else 8
n=30000 if month==8 else 35116
q=np.memmap(D/'runtime/tl_range05_scratch/raw'/f'month{month:02}.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:n]
prep=(A.prefix(q),dict(np.load(A.D/f'model_{month}.npz')),dict(np.load(A.D/f'persist_model_{month}.npz')),dict(np.load(A.D.parent/f'HFT09/model_{month}.npz')))
folder=D/'lifecycle_population/native_shared_compute/connected_reference/m08_30000_menus' if month==8 else D/'hold_wu05/m03_35116_menus'
files=sorted(folder.glob('*.npz'));assert files
for p in files:
 with np.load(p) as z:
  f,s=z['fills'],z['side'];q0=q[:int(z['received_cutoff'])+1]
  old=cache_hft(q0,f,s,month,True,prep)
  with scoped(True):
   ref=cache_hft(q0,f,s,month,True,prep)
  print(p.name,'legacy diffs',compare(old,ref),flush=True)
  for maxsize in [2,7,32,91]:
   ps=[];lo=0
   while lo<len(f):
    hi=min(len(f),lo+int(rng.integers(1,maxsize+1)))
    with scoped(True):ps.append(cache_hft(q0,f[lo:hi],s[lo:hi],month,True,prep))
    lo=hi
   dif=compare(ref,merge(ps));assert not dif,dif
  print('exact partitions',len(f),flush=True)
print(STATS)
