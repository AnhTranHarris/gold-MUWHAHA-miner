"""Independent Python admission parity for retained R40; causal density prefix QA."""
from research import *
from expand import pack
import time
rows=[];densityqa=[]
for m in range(1,10):
 a=np.fromfile(P/f'input{m}.bin',R);n=min(4000,len(a));d,_=neighbors(a['dt'].copy(),a['y'].copy(),a['valid'].copy());v=a['y'][:n].copy();v[:]=999999;short,_=neighbors(a['dt'][:n].copy(),v,a['valid'][:n].copy());assert np.array_equal(d[:n],short);densityqa.append(dict(month=m,comparisons=n*4))
for mode in (0,1):
 cal=pd.read_csv(O/f'expanded_calibration_{mode}.csv');
 for m in (2,6,9):
  a,b,base,z,lab,ct=load(m,mode);p=b['side'].astype('i1');f=np.load(O/f'coeff_{mode}_{m}.npz');coef=f['native'],f['actual'],f['perfect'];rank=np.load(O/f'rank_{mode}_{m}.npz')['rank'];cov=np.fromfile(T/f'm{m}.coverage','f4');x=pack(a,b,base,z,coef,rank,cov)[0];th=float(cal[(cal.month==m)&(cal.model=='R40_coverage')].threshold.iloc[0]);o=np.full(len(a),-1,'i1');slots=[-1]*3;dt=a['dt'];t=a['t'];start=time.perf_counter();cpp=route(a,base,p,x,th,0);elapsed=time.perf_counter()-start
  for i in range(len(a)):
   free=next((k for k in range(3) if slots[k]<dt[i]),-1);s=base[i]
   if free<0 or float(x[i,s])<th:continue
   if t[i]-dt[i]>2000:slots[free]=int(dt[i])+2000;continue
   slots[free]=int(t[i])+30000;o[i]=s
  with np.load(O/f'expanded_decisions_{mode}_{m}.npz',allow_pickle=False) as ff:saved=unpack(ff,'R40_coverage')
  assert np.array_equal(o,cpp) and np.array_equal(cpp,saved);rows.append(dict(schedule=mode,month=m,decisions=len(a),cpp_wrapper_ms=elapsed*1000,matched=len(a)));print(mode,m,len(a),elapsed,flush=True)
pd.DataFrame(rows).to_csv(O/'independent_router_qa.csv',index=False);pd.DataFrame(densityqa).to_csv(O/'density_prefix_qa.csv',index=False)
