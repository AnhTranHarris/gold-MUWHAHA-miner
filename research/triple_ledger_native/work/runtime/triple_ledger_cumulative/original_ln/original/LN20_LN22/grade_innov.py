import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd,json,sys,pathlib
from grade_base import emit,evalp,match
P=pathlib.Path(__file__).parent
m=int(sys.argv[1]);names=sys.argv[2:];D=np.dtype([('decision','<i8'),('t','<i8'),('p','<f4',(2*len(names),))]);a=np.memmap(P/f'innov_score{m:02}.bin',D,mode='r');t=a['t'].copy();assert (a['decision']<t).all() and np.isfinite(a['p']).all();tar=np.loadtxt(P/f'target_{m:02}.txt',dtype='i8');rows=[]
for i,name in enumerate(names):
 p=np.ascontiguousarray(a['p'][:,2*i:2*i+2]);
 if m==5:
  hgrid=np.unique(np.quantile(p.max(1),[.94,.96,.975,.98,.984,.988,.99,.992,.994,.995,.996,.997,.998]));settings=[(float(h),float(h*r),mode) for h in hgrid for mode,r in [(0,1),(1,1),(1,.9),(2,.9)]]
 else:settings=[(r['hi'],r['lo'],r['mode']) for r in json.loads((P/'innov_selected.json').read_text()) if r['name']==name]
 for h,l,mode in settings: rows.append(dict(name=name,hi=h,lo=l,mode=mode,month=m,ledger=len(tar),**evalp(t,p,tar,h,l,mode)))
 print(name,'done',flush=True)
d=pd.DataFrame(rows);d.to_csv(P/('innov_calibration.csv' if m==5 else f'innov_result{m:02}.csv'),index=False)
if m==5:
 g=d[(d.proposals>=.95*len(tar))&(d.proposals<=1.15*len(tar))];best=g.sort_values(['joint','unmatched'],ascending=[False,True]).groupby('name').head(1);best.to_json(P/'innov_selected.json',orient='records');print(best.to_string(index=False))
else:print(d.to_string(index=False))
