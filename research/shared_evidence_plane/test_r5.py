"""Reproducible isolated reference-gate against source-exact original R5, real quote prefix."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np, ast, ctypes as C, time, json, types, sys, argparse
from pathlib import Path
from r5_shared import SharedR5
def main():
 p=argparse.ArgumentParser();p.add_argument('runtime',type=Path);p.add_argument('tape',type=Path);p.add_argument('--offset',type=int,default=5015135);p.add_argument('--count',type=int,default=90000);p.add_argument('--events',type=int,default=256);p.add_argument('--receipt',type=Path,required=True);a=p.parse_args()
 R=a.runtime.resolve();q=np.memmap(a.tape,dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[a.offset:a.offset+a.count]
 assert len(q)==a.count
 # Original dependency-free R5 functions; no replacement of any math.
 def original_functions(path,names):
  nodes=[n for n in ast.parse(Path(path).read_text()).body if isinstance(n,ast.FunctionDef) and n.name in names]
  scope={'np':np};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),scope);return scope
 m=types.ModuleType('r34_source');m.original_functions=original_functions;sys.modules['r34_source']=m;sys.path.insert(0,str(R))
 from r5_source import OriginalR5
 r=OriginalR5(R/'original_v3')
 slow=SharedR5(r,False);fast=SharedR5(r,True,True)
 bucket=-1;last=-10**18;mid=0;d=[]
 for j,row in enumerate(q):
  t=int(row['t']);m=int(row['a'])+int(row['b']);b=t//30000!=bucket;e=t-last>=15000 and (last<0 or abs(m-mid)>=200)
  if b:bucket=t//30000
  if e:last=t;mid=m
  if b or e:d.append(j)
 lib=C.CDLL(str(R/'scan_r2_received.so'));fn=lib.aovl_r2_feature;fn.argtypes=[C.c_void_p,C.c_int,C.c_void_p];fn.restype=C.c_int
 sample=np.unique(np.linspace(0,len(d)-1,min(a.events,len(d)),dtype=int))
 # Include actual quote at cold-start as a boundary case.
 times=np.zeros((4,));exact=0;fast_exact=0;maximum=0.;errors=0;fields=0
 for i in sample:
  j=d[i];x=np.zeros((1,234),'f4');assert fn(q.ctypes.data,j+1,x.ctypes.data)==1
  t=time.perf_counter();ref=(r.calculate(x,q[:j+1],[j+1],False),r.calculate(x,q[:j+1],[j+1],True));u=time.perf_counter()
  ss=slow.pair(x,q[:j+1],[j+1]);v=time.perf_counter();ff=fast.pair(x,q[:j+1],[j+1]);w=time.perf_counter()
  times[:3]+=[u-t,v-u,w-v]
  for k in (0,1):
   np.testing.assert_array_equal(ref[k],ss[k]);exact+=ref[k].size
   diff=np.abs(ref[k]-ff[k]);maximum=max(maximum,float(diff.max()))
   fields+=ref[k].size;fast_exact+=int((ref[k]==ff[k]).sum())
   # Exact original side and branch decisions.
   nd=2 if k==0 else 3
   np.testing.assert_array_equal(ref[k][:,-nd:],ff[k][:,-nd:])
   if not np.array_equal(ref[k],ff[k]):errors+=1
 result=dict(quotes=len(q),offset=a.offset,events=len(sample),source_clock_events=len(d),original_pair_seconds=times[0],shared_original_seconds=times[1],shared_vectorized_seconds=times[2],exact_shared_fields=exact,vectorized_fields=fields,exact_vectorized_fields=fast_exact,vectorized_packets_different=errors,max_abs_vectorized=maximum,shared_coordinates_per_event=202,fit_called=False)
 a.receipt.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
