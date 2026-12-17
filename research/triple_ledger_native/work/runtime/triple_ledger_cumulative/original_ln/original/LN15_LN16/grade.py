import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd,pathlib,sys,json
from grade_base import evalp,emit,match
P=pathlib.Path(__file__).parent;D=np.dtype([('decision','<i8'),('t','<i8'),('p','<f4',(8,))]);names=['direct','arrival_direction','barrier_only','specialists','hybrid']
def neural(p,kind):
 a=np.load(P/f'{kind}.npz');out=np.empty((len(p),2),np.float32)
 for i in range(0,len(p),65536):
  q=np.clip(p[i:i+65536,a['ix']],1e-6,1-1e-6);z=(np.log(q/(1-q))-a['mu'])/a['sd'];h=z@a['w0'].T+a['b0'];h=h/(1+np.exp(-h));g=h@a['w1'].T+a['b1'];e=np.exp(g-g.max(1,keepdims=True));out[i:i+len(q)]=(e/e.sum(1,keepdims=True))[:,1:]
 return out
def get(p,n):
 if n=='direct':return np.ascontiguousarray(p[:,:2]);
 if n=='arrival_direction':return np.stack([p[:,2]*p[:,3],p[:,2]*(1-p[:,3])],1)
 if n=='barrier_only':return np.ascontiguousarray(p[:,5:7]);
 return neural(p,n)
if __name__=='__main__':
 m=int(sys.argv[1]);a=np.memmap(P/f'score{m:02}.bin',D,mode='r');t=a['t'].copy();tar=np.loadtxt(P/f'target_{m:02}.txt',dtype='i8');p=np.asarray(a['p']);assert np.isfinite(p).all() and np.all(a['decision']<t);rows=[];selected=json.loads((P/'selected.json').read_text()) if m!=5 else []
 for name in names:
  q=np.ascontiguousarray(get(p,name),dtype='f4')
  if m==5:
   hs=np.unique(np.quantile(q.max(1),[.94,.96,.975,.98,.984,.988,.99,.992,.994,.995,.996,.997,.998]));settings=[(float(h),float(h*r),mode) for h in hs for mode,r in [(0,1),(1,1),(1,.9),(2,.9)]]
  else:settings=[(r['hi'],r['lo'],r['mode']) for r in selected if r['name']==name]
  for h,l,mode in settings:rows.append(dict(name=name,hi=h,lo=l,mode=mode,month=m,ledger=len(tar),**evalp(t,q,tar,h,l,mode)))
  print(name,'done',flush=True)
 d=pd.DataFrame(rows);d.to_csv(P/('calibration.csv' if m==5 else f'result{m:02}.csv'),index=False)
 if m==5:
  g=d[(d.proposals>=.95*len(tar))&(d.proposals<=1.15*len(tar))];best=g.sort_values(['joint','unmatched'],ascending=[False,True]).groupby('name').head(1);best.to_json(P/'selected.json',orient='records');print(best.to_string(index=False))
 else:print(d.to_string(index=False))
