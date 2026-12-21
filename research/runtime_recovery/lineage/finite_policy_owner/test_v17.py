"""Compare new chronological branch graph with predecessor's bounded-replay oracle."""
import ctypes as C,sys,random,heapq
from pathlib import Path
import numpy as np
P=C.c_void_p;I=C.c_int;L=C.c_int64
p,q=map(Path,sys.argv[1:3]);libs=[]
for root in (p,q):
 d=root/'lineage/native_source_graph'
 lib=C.CDLL(str((d/'source_graph.so').resolve()))
 lib.source_graph_load.argtypes=[C.c_char_p];lib.source_graph_load.restype=I
 assert lib.source_graph_load(str(d/'source_graph.bin').encode())
 lib.graph17_policy.argtypes=[I,I,L,L,I,P,P,P];lib.graph17_policy.restype=I
 lib.graph17_teach.argtypes=[I,I,I,P,P];lib.graph17_teach.restype=I
 libs.append(lib)
rng=np.random.default_rng(91274);random.seed(773)
ptr=lambda a:a.ctypes.data
now=1789967276000;labels=[];finals=[];payload={};checked=0;out=[np.zeros(12,'f8'),np.zeros(12,'f8')]
def deliver(now):
 global checked
 while labels and labels[0][0]<=now:
  _,d=heapq.heappop(labels)
  for lib,o in zip(libs,out):assert lib.graph17_teach(9,d,0,ptr(payload[d]),ptr(o)),('label',d)
 while finals and finals[0][0]<=now:
  _,d=heapq.heappop(finals)
  for lib,o in zip(libs,out):assert lib.graph17_teach(9,d,1,ptr(payload[d]),ptr(o)),('final',d)
  assert np.array_equal(*out),(d,out)
  del payload[d];checked+=1
for d in range(20000):
 now+=random.choice([0,10,25,50,100,250,1000,3000]) if d%1111 else 170000
 # Include repeated timestamps, dense streams, long gaps, and both sides.
 t=now+random.choice([0,20,40,200,750,3100])
 x=rng.normal(0,1.5,1340).astype('f8');p0=rng.integers(-1,2,2,dtype='i4')
 o=[np.zeros(34,'i4'),np.zeros(34,'i4')]
 for lib,a in zip(libs,o):assert lib.graph17_policy(9,d,now,t,0,ptr(p0),ptr(x),ptr(a)),('policy',d)
 assert np.array_equal(*o),(d,o)
 y=np.array([int(rng.random()>.1),int(rng.integers(-800,2500)),int(rng.integers(-800,2500))],'i4')
 payload[d]=y;heapq.heappush(labels,(t+32000,d));heapq.heappush(finals,(max(t+32000,now+125001),d))
 # In runtime fill times are sorted since the next decision follows fill; use
 # the generated received fill as the frontier for the next decision.
 deliver(t);now=t
deliver(now+500000);assert checked==20000 and not payload
print('V17 oracle parity: 20,000 synthetic chronological reservation/teacher sequences, both modes')
