import os,argparse,ctypes as C,math,json
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--receipt',type=Path,required=True);a=p.parse_args()
lib=C.CDLL(os.environ.get('TL_EVIDENCE_LIB',str(Path(__file__).with_name('density.so'))));fn=lib.density_tail;fn.argtypes=[C.c_void_p,C.c_int64,C.c_int,C.c_void_p];fn.restype=C.c_int
report={}
for m in range(1,10):
 path=a.raw/f'month{m:02}.bin'
 if not path.exists():continue
 qq=np.memmap(path,dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r');off=min(5015135,len(qq)-90000);q=qq[off:off+90000]
 bucket=-1;last=-10**18;mid=0;ts=[]
 for r in q:
  t=int(r['t']);v=int(r['b'])+int(r['a']);b=t//30000!=bucket;e=t-last>=15000 and (last<0 or abs(v-mid)>=200)
  if b:bucket=t//30000
  if e:last=t;mid=v
  if b or e:ts.append(t)
 # The original neighbors() density-only loop; retain exact two-pointer
 # strict time comparison and 32-bit output. No teacher code.
 x=np.zeros(len(ts),dtype=[('dt','<i8'),('rest','V104')]);x['dt']=ts;dt=x['dt']
 ref=np.empty((len(ts),4),'f4');lo=lo2=0
 for i,t in enumerate(ts):
  while lo<i and ts[lo]<t-30000:lo+=1
  while lo2<i and ts[lo2]<t-5000:lo2+=1
  ref[i]=[math.log1p(i-lo)/5,math.log1p(i-lo2)/4,math.log1p(t-ts[i-1])/10 if i else 0,math.log1p(t-ts[lo])/12]
 out=np.empty(4,'f4')
 # V9-V11 rewinds can arrive out of order; the native query is stateless.
 for i in np.random.default_rng(9).permutation(len(ts)):
  assert fn(dt.ctypes.data,dt.strides[0],int(i)+1,out.ctypes.data)
  np.testing.assert_array_equal(out,ref[i])
 report[str(m)]=dict(quotes=len(q),offset=off,events=len(ts),reference_rows=len(ts)*(len(ts)+1)//2,native_rows=len(ts),exact_fields=ref.size)
a.receipt.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
