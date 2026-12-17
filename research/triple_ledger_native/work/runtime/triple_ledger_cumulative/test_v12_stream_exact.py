"""All selected original V12 source rows Jan-Sep; check incremental R62 against
original compiled full-batch adaptive router, without fitting any weights."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from v12_source_population_windows import ArchivePopulation
from v12_stream_exact import Stream
from v12_source import OriginalV12
from r66_r68_connection import QT
from pathlib import Path
import numpy as np,json,sys
W=Path(__file__).resolve().parent;src=W.parent/'tl_r66_scratch';raw=W.parent/'tl_range05_scratch/raw';derived=Path(sys.argv[1]);a=ArchivePopulation(src,raw,derived,W.parent/'AOVL30_v11_trajectory_opportunity_research.zip');o=OriginalV12();results=[]
for m in range(1,10):
 z=a.load_month(m)
 if m<3:continue
 n=z.native_n;dc0=np.memmap(src/f'dc{m}.native','f4','r').reshape(-1,2,80);dc1=np.memmap(src/f'dc{m}.event','f4','r').reshape(-1,2,80);x0=np.memmap(src/f'e{m}.native','f4','r').reshape(-1,60);x1=np.memmap(src/f'e{m}.features','f4','r').reshape(-1,60)
 for mode in (0,1):
  ids=np.flatnonzero(z.parents[mode]>=0);ids=ids[np.argsort(z.f[ids],kind='stable')];base=z.parents[mode][ids].astype('i1');N=len(ids);scores=np.empty((N,4),'f4');prob=np.empty((N,2),'f4')
  for lo in range(0,N,4096):
   sl=slice(lo,min(lo+4096,N));j=ids[sl];k=j<n;dc=np.empty((len(j),2,80),'f4');x=np.empty((len(j),60),'f4');dc[k]=dc0[j[k]];dc[~k]=dc1[j[~k]-n];x[k]=x0[j[k]];x[~k]=x1[j[~k]-n];g=z.g[j];H=o.head[mode,m];pred=[]
   for s in (0,1):
    b=o.r['basis'](dc,x,g,s);pr=b@H[f'{s}_probe'];local=pr.copy()
    for k in range(4):
     i=g==k;local[i]=.45*pr[i]+.55*(b[i]@H[f'{s}_local'][k])
    ap=b@H[f'{s}_actual'];vp=np.clip(b@H[f'{s}_virtual'],0,1);pred.append((pr,local,ap,vp))
   scores[sl],prob[sl]=o.r['scorepack'](pred)
  g=z.g[ids];dt=z.dt[ids];t=z.t[ids];y=z.y[ids];v=z.valid[ids];f=z.f[ids];tb=o.cal[mode,m]['R61_competing'];ref=o.r['adaptive'](base,scores,g,tb,prob,y,v,dt,t,f,[]);s=Stream();got=np.empty(N,'i1')
  for i in range(N):
   # Source truth assigned to a row solely at its original maturity; the
   # incremental stream reads this value only when t+32000 <= decision_ms.
   row=dict(t=int(t[i]),g=int(g[i]),decision=int(f[i]-1),teacher=int(z.ready[ids[i]]),label=np.r_[v[i],y[i]])
   j=int(tb[g[i],base[i],0]);got[i]=s.step(int(dt[i]),int(g[i]),int(base[i]),scores[i,j],tb[g[i],base[i],1],prob[i],row)
  np.testing.assert_array_equal(got,ref);s.close();results.append(dict(month=m,mode=mode,rows=N,disagreements=0,corrections=int((got!=base).sum())));print(results[-1],flush=True)
(W/'v12_stream_full_source_receipt.json').write_text(json.dumps(dict(status='PASS',rows=sum(r['rows'] for r in results),results=results,fit_called=False),indent=2)+'\n')
