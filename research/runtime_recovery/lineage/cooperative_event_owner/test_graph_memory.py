"""Independent old/new graph ABI equivalence on a deterministic causal stream.
The synthetic input is solely a structural regression oracle, never a trading grade.
"""
from pathlib import Path
import ctypes as C,sys
from collections import deque
import numpy as np
P=C.c_void_p;I=C.c_int;L=C.c_int64
def ptr(a):return a.ctypes.data
def init(path,bank):
 lib=C.CDLL(str(Path(path).resolve()))
 lib.source_graph_load.argtypes=[C.c_char_p];lib.source_graph_load.restype=I
 assert lib.source_graph_load(str(Path(bank).resolve()).encode())
 for name,args in [('graph17_policy',[I,I,L,L,I,P,P,P]),('graph17_teach',[I,I,I,P,P]),('graph18',[I,I,L,L,I,P,P,P,P,P]),('graph18_teach',[I,P])]:
  f=getattr(lib,name);f.argtypes=args;f.restype=I
 return lib
def main():
 a,b=[init(p,sys.argv[3]) for p in sys.argv[1:3]]
 rng=np.random.default_rng(63897);labels=deque();finals=deque()
 t=1788998400000;d=0;checks=0
 for j in range(2200):
  # Dense, irregular time including a genuine discontinuity of received quotes.
  dt=t;t+=int(rng.integers(120,800))+(180000 if j==1100 else 0)
  p=rng.choice(np.arange(-1,2,dtype='i4'),2).astype('i4')
  g=rng.normal(0,.4,1340).astype('f8');x=rng.normal(0,.4,96).astype('f4')
  # Force all population keys to valid inherited domains.
  pop=int(rng.integers(0,4));pa=np.zeros(34,'i4');pb=np.zeros_like(pa);za=np.zeros(654,'f8');zb=np.zeros_like(za);oa=np.zeros(46,'i4');ob=np.zeros_like(oa)
  for lib,out,z,o in [(a,pa,za,oa),(b,pb,zb,ob)]:
   assert lib.graph17_policy(9,d,dt,t,pop,ptr(p),ptr(g),ptr(out))
   assert lib.graph18(9,d,dt,t,pop,ptr(p),ptr(g),ptr(x),ptr(z),ptr(o))
  assert pa.tobytes()==pb.tobytes()
  assert za.tobytes()==zb.tobytes() and oa.tobytes()==ob.tobytes()
  y=np.array([int(t-dt<=2000),int(rng.integers(-400,800)),int(rng.integers(-400,800))],'i4')
  labels.append((t+32000,d,y));finals.append((max(t+32000,dt+125001),d,y))
  while labels and labels[0][0]<=t:
   _,k,y=labels.popleft()
   for lib in (a,b):
    r=np.zeros(12,'f8');assert lib.graph17_teach(9,k,0,ptr(y),ptr(r));assert lib.graph18_teach(k,ptr(y))
  while finals and finals[0][0]<=t:
   _,k,y=finals.popleft();r=np.zeros(12,'f8');s=np.zeros_like(r)
   assert a.graph17_teach(9,k,1,ptr(y),ptr(r));assert b.graph17_teach(9,k,1,ptr(y),ptr(s));assert r.tobytes()==s.tobytes();checks+=1
  d+=1
 print('PASS exact V17 policy, V18 feature/policy packets:',d,'each; exact V17 final branch packets:',checks)
if __name__=='__main__':main()
