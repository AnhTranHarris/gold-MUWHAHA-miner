"""Compare policy-only times against actual parent commit/preview kernels.
Supplied static captured fixture; two scenarios: monotonically advancing
probe proposals and stress rewinds to the immediately preceding probe.
This is deliberately not a quote-level end-to-end benchmark.
"""
import ctypes as C,sys,struct,time,json,os
from pathlib import Path
import numpy as np
import test_routes as t
D=Path(__file__).resolve().parent;R=t.R
g=C.CDLL(str(D/'parent_graph.so'),mode=os.RTLD_LAZY);routes=C.CDLL(str(D/'parent_routes.so'));P=C.c_void_p;I=C.c_int
with (D/'parent_thresholds.bin').open('wb') as f:
 f.write(b'TLGRAPH1'+struct.pack('<I',18))
 for m in range(1,10):
  for md in (0,1):
   key=f'9/{m}/{md}/th'.encode();x=np.ascontiguousarray(t.thresholds(R,9,md,m),'f8')
   f.write(struct.pack('<III',len(key),1,len(x))+key+x.tobytes())
g.source_graph_load.argtypes=[C.c_char_p];g.source_graph_load.restype=I;assert g.source_graph_load(str(D/'parent_thresholds.bin').encode())
routes.plane_threshold.argtypes=[I,I,I,P,I]
for v in (10,11):
 for m in range(1,10):
  for md in (0,1):
   x=np.ascontiguousarray(t.thresholds(R,v,md,m),'f8');assert routes.plane_threshold(v,m,md,x.ctypes.data,len(x))
def old(v,m,r,p,s,path):
 f=g.graph9_policy if v==9 else getattr(routes,f'plane{v}')
 f.argtypes=[I,I]+[P]*(5 if v==9 else 4);f.restype=I
 out=np.empty({9:78,10:34,11:18}[v],'f8');a=[np.ascontiguousarray(x) for x in ([r,p,s]+([path] if v==9 else []))]
 assert f(m,len(r),*[x.ctypes.data for x in a],out.ctypes.data)
 return out
z9,z10,z11=[np.load(R/f'v{v}_fixture_capture.npz') for v in (9,10,11)]
rows=z9['r'];n=len(rows);p=[z9['parent'],z10['parent'],z11['parent']];path=z9['path'];v10=z11['V10'];d=rows['dt']
res={}
for scenario in ('monotonic','prior_probe_rewind_stress'):
 report={str(v):dict(parent_s=0.,finite_s=0.,calls=0) for v in (9,10,11)}
 for m in range(2,10):
  raw=[]
  for md in (0,1):
   basis=t.v9['transform'](z9['X'][:,211*md:211*md+187].astype('f4'),z9['geo'])
   raw.append(basis@np.load(R/f'original_v9/coeff_{md}_{m}.npz')['coef'])
  st9=np.ascontiguousarray(np.column_stack(raw),'f8')
  st10=np.ascontiguousarray(np.column_stack([np.column_stack([v10[:,98+563*md+422:98+563*md+542],v10[:,98+563*md+561:98+563*md+563]]) for md in (0,1)]),'f4')
  v11=t.model11.static(m,rows,p[2],v10,z11['geo'])
  st11=np.ascontiguousarray(np.column_stack([np.column_stack([v11[:,881+160*md+148:881+160*md+160],v11[:,877:881]]) for md in (0,1)]),'f4')
  seq=range(n) if scenario=='monotonic' else [i for j in range(1,n) for i in (j,j-1)]
  for i in seq:
   start=int(np.searchsorted(d,d[i]-120000));r=rows[:i+1].copy();r[-1]['t']=d[i];r['valid'][r['t']+32000>d[i]]=0
   for v,pa,s in zip((9,10,11),p,(st9,st10,st11)):
    a=report[str(v)];w=path[:i+1] if v==9 else None
    begin=time.perf_counter();old(v,m,r,pa[:i+1],s[:i+1],w);a['parent_s']+=time.perf_counter()-begin
    begin=time.perf_counter();t.call(v,m,r[start:],pa[start:i+1],s[start:i+1],None if w is None else w[start:]);a['finite_s']+=time.perf_counter()-begin;a['calls']+=1
 res[scenario]=report
 print(scenario,json.dumps(report),flush=True)
(D/'parent_benchmark.json').write_text(json.dumps(res,indent=2)+'\n')
