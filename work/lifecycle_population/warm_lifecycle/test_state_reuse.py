"""All nine frozen folds, boundary vectors and scoped reuse verification."""
import os,sys
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
D=Path(__file__).resolve().parent;L=D.parent;R=L.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(R),str(L/'speed3'),str(L/'speed10'),str(L)]
import numpy as np
from v17_source import OriginalV17
from v15_source import OriginalV15,D as dtype15
from static_exact import install_v17 as parent_v17
from feature_exact import install_v17 as geometry_v17
from warm_lifecycle.state_reuse import install_v17,install_v15,packet,exact,STATS
rng=np.random.default_rng(1705)
v=OriginalV17();parent_v17(v);geometry_v17(v);install_v17(v,True)
w=OriginalV15();install_v15(w,True)
sf=v.r['statefeat']
# signed zeros, subnormal and extreme finite float32 inputs; no approximate math.
for k in range(256):
 b=rng.normal(0,1,(1,211)).astype('f4')
 b[0,1:6]=np.array([-0.,0.,-np.finfo('f4').tiny,np.finfo('f4').tiny,-1e-44],'f4')
 if k%4==0:b[0,7:11]=[np.finfo('f4').max,-np.finfo('f4').max,-1,1]
 rows=packet(b)
 for st in range(7):exact(rows[st:st+1],sf(b,st),'raw state kernel')
for m in range(1,10):
 for k in range(48):
  g=rng.normal(size=72).astype('f4');top=rng.normal(size=84).astype('f4');h=rng.normal(size=84).astype('f4')
  if k%4==0:g[:4]=[0.,-0.,.15,.35];top[:2]=[-.08,.08]
  v.static(m,g,top,h,[k%4])
  if m>1:
   a=np.zeros(1,dtype15);a['pop']=k%4;a['mask']=k%64
   x=g[None];z=top[None];pr=rng.normal(size=(1,2)).astype('f4')
   groups=np.column_stack([w.s['groups'](a,x,z,s) for s in (0,1)])
   for mode in (0,1):w._tl_cohort_adjust(m,mode,a,x,z,pr,groups)
 print('fold',m,'passed',flush=True)
# Replaced model bank must use original adjustment instead of a stale entry.
H=w.cohort[0,8];w.cohort[0,8]=[b.copy() for b in H]
pr=np.array([[0.2,-0.3]],'f4')
exact(w._tl_cohort_adjust(8,0,a,x,z,pr,groups),w.s['adjust'](a,x,z,pr,w.cohort[0,8]),'replacement fallback')
assert STATS['v15_fallback']==1 and STATS['v15_frozen_books']==16
assert STATS['v17_full_packets_verified']==432 and STATS['v15_adjustments_verified']==768
print(dict(STATS))
# Same caller buffers mutated on the following event: no previous state packet
# may survive the scope. A multi-row query must use the original function.
g=np.zeros(72,'f4');top=np.zeros(84,'f4');h=np.zeros(84,'f4')
prior=v.static(8,g,top,h,[1])
for k in range(12):
 g[:]=rng.normal(size=72);top[:]=rng.normal(size=84);h[:]=rng.normal(size=84)
 cur=v.static(8,g,top,h,[k%4])
 assert prior.tobytes()!=cur.tobytes()
 prior=cur
v.static(8,np.stack([g,g[::-1]]),np.stack([top,top[::-1]]),np.stack([h,h[::-1]]),[0,3])
assert STATS['v17_fallback']==4
print('reused caller buffers and multi-row fallback passed',dict(STATS),flush=True)
# Full static float64 offset domain (not merely rounded downstream float32).
from warm_lifecycle.state_reuse import offsets
n=0
for key,H in w.cohort.items():
 d=np.sum(H[-3:],axis=0);full=offsets(H)
 for s in (0,1):
  a0n,win,c,nv,vir,vg=d[s].T
  p0=(win.sum()+1)/(a0n.sum()+2);c0=c.sum()/max(1,a0n.sum());v0=vir.sum()/max(1,nv.sum())
  a0=(win+250*p0)/(a0n+250)-p0;a1=(c+250*c0)/(a0n+250)-c0;b=(vir+500*v0)/(nv+500)-v0
  for i in range(108):
   group=np.array([i],'i4')
   ref=np.clip(.12*a0[group]+.04*np.tanh(a1[group])+.06*b[group],-.045,.045)
   exact(full[s,i:i+1],ref,'float64 cohort offset')
   n+=1
assert n==3456
print('cohort exact float64 offset fields:',n)
