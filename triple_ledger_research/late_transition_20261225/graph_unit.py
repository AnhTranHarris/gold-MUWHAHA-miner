"""Compare reference and redesigned graph with complete and demand outputs."""
import ctypes as C
from pathlib import Path
import numpy as np
import sys
rng=np.random.default_rng(1005); I=C.c_int32; L=C.c_int64; V=C.c_void_p
libs=[]
for folder in sys.argv[1:3]:
 p=Path(folder).resolve();l=C.CDLL(str(p/'source_graph.so'));l.source_graph_load.argtypes=[C.c_char_p];l.source_graph_load.restype=I
 assert l.source_graph_load(str(p/'source_graph.bin').encode())==1
 for name,sig in {'graph19':[I,I,I,I,L,L,L,I,I,V,V,V,V,V], 'graph20':[I,I,I,I,L,L,L,I,I,V,V,V,V,V,V,V],'graph21':[I,I,I,I,I,I,V,V,V,V,V,V,V,V],'graph21_operational':[I,I,I,I,I,I,V,V,V,V,V,V,V,V]}.items():
  f=getattr(l,name);f.argtypes=sig;f.restype=I
 libs.append(l)
def ptr(a):return a.ctypes.data if a is not None else None
def check(name,args,policies,width,full,score_basis=False):
 results=[]
 for l in libs:
  out=np.zeros(width,np.float64) if full or score_basis else None
  o=np.zeros(policies,np.int32);p=np.zeros(policies,np.float32)
  assert getattr(l,name)(*args,ptr(out),ptr(o),ptr(p))==1,(name,args[:6])
  results.append((None if out is None else out.tobytes(),o.tobytes(),p.tobytes()))
 assert results[0]==results[1],(name,args[:6],full)
n=0
for full in (False,True):
 for m in (2,5,9):
  for j in range(600):
   origin=m*100000+int(full)*10000+j*4; t=1789967276548+j*1000
   p=np.array([rng.integers(-1,2),rng.integers(-1,2)],np.int32)
   if j%3==0:p[:]=-1
   pop=int(rng.integers(0,4));el=int(j%2)
   reg=rng.normal(size=84).astype(np.float32);du=rng.normal(size=60).astype(np.float32);morph=rng.normal(size=96).astype(np.float32);px=rng.normal(size=104).astype(np.float32);r131=np.array([0,1],np.int32)
   for k in range(3):
    x=rng.normal(size=72).astype(np.float32);d=origin+k;tt=t+k*100
    check('graph19',[m,origin,d,k,t,tt,tt+10,pop,el,ptr(p),ptr(x)],48,854,full)
    check('graph20',[m,origin,d,k,t,tt,tt+10,pop,el,ptr(p),ptr(x),ptr(reg),ptr(px)],40,696,full)
    if k==0 or k==1 and max(p)>=0:
     name='graph21' if full else 'graph21_operational'
     check(name,[m,origin,k,int(rng.integers(0,972)),el,pop,ptr(p),ptr(r131),ptr(du),ptr(reg),ptr(morph)],38,593,full,True)
    n+=1
print(f'PASS: {n} chronological V19/V20 stages across 3 families, V21 eligible/ineligible/parentless and parented modes, complete training and operational frames byte identical')
