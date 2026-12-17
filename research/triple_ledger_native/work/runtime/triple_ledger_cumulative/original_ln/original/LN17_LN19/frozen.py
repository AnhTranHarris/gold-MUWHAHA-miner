import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,numpy as np,pandas as pd
from grade_base import evalp
m=int(sys.argv[1]); D=np.dtype([('decision','<i8'),('t','<i8'),('p','<f4',(4,))]);a=np.memmap(f'frozen{m:02}.bin',D,mode='r');t=a['t'].copy();tar=np.loadtxt(f'target_{m:02}.txt',dtype='i8');assert np.all(a['decision']<t) and np.isfinite(a['p']).all();settings=[next(s for s in json.load(open('grid_selected.json')) if s['name']=='neutral'),next(s for s in json.load(open('kernel_selected.json')) if s['name']=='event_kernel')];rows=[]
for i,s in enumerate(settings):
 q=np.ascontiguousarray(a['p'][:,i*2:i*2+2]);rows.append(dict(name=s['name'],month=m,ledger=len(tar),hi=s['hi'],lo=s['lo'],mode=s['mode'],**evalp(t,q,tar,s['hi'],s['lo'],s['mode'])))
pd.DataFrame(rows).to_csv(f'frozen_result{m:02}.csv',index=False);print(pd.DataFrame(rows).to_string(index=False))
