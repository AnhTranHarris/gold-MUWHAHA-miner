import os,sys,json
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='4'
from pathlib import Path
P=Path(__file__).resolve().parent;R=P/'results';W=Path('/tmp/ln39');sys.path.insert(0,str(P.parent/'LN36'))
from research import match,DAY,U
import numpy as np,pandas as pd
A=np.dtype([('t','<i8'),('ord','<i8'),('fill','<i8'),('side','<i4'),('score','<f4')]);names=['ln36','seek5','seek10','seek20','adaptive','both_sides','delay750'];rows=[]
for m in range(1,10):
 r=pd.read_csv(U/f'ref{m:02}.csv').sort_values('entry_time_msc',kind='stable');rt=r.entry_time_msc.to_numpy('i8');rs=np.where(r.side=='BUY',1,-1).astype('i1');ids=r.original_row.to_numpy('i8');a0=np.fromfile(f'/tmp/ln36/ord{m:02}.bin',A);q=np.memmap(U/f'month{m:02}.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r');
 for k,n in enumerate(names):
  a=a0 if k==0 else np.fromfile(W/f'seek{k}_{m:02}.bin',A);y=np.fromfile(f'/tmp/ln36/ordy{m:02}.bin' if k==0 else W/f'seeky{k}_{m:02}.bin','f4').reshape(len(a),2,8);v=y[np.arange(len(a)),(a['side']<0).astype('i4')];assert np.all(q['t'][a['ord']]==a['fill']) and np.all(q['t'][a['ord']-1]==a['t']);t=a['t'];fill=a['fill'];ok=(t%DAY>=120000)&(fill%DAY<DAY-32000)&(fill-t<=2000);mk=v[:,3]/100.;bar=v[:,5]/100.;side=a['side'];p=np.where(side>0,q['a'][a['ord']],-q['b'][a['ord']]);close=np.r_[False,np.diff(t)<1500];
  for bn,b in [('all',np.ones(len(a),bool)),('cal',ok&(t//DAY%5==0)),('diag',ok&(t//DAY%5==1))]:
   j=np.flatnonzero(b);eligible=b&np.isfinite(mk)&np.isfinite(bar);br=0 if bn=='cal' else 1;rm=np.ones(len(rt),bool) if bn=='all' else ((rt//DAY%5==br)&(rt%DAY>=120000)&(rt%DAY<DAY-32000));mm=match(fill[j],side[j],rt[rm],rs[rm]);rows.append(dict(month=m,policy=n,block=bn,proposals=len(j),eligible=int(eligible.sum()),matches=int((mm>=0).sum()),sum30=float(mk[eligible].sum(dtype='f8')),sumbar=float(bar[eligible].sum(dtype='f8')),short_spacing=int((b&close).sum())))
 print('grade',m,flush=True)
df=pd.DataFrame(rows);df.to_csv(R/'seek_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['combined']=.6*g.mean30+.4*g.meanbar;g.to_csv(R/'seek_summary.csv');sel=g.xs('cal',level='block').drop('ln36').combined.idxmax();(R/'seek_settings.json').write_text(json.dumps(dict(selected=sel,mode=names.index(sel)),indent=2));print(g[['proposals','matches','mean30','meanbar','combined','short_spacing']].to_string(),flush=True)
