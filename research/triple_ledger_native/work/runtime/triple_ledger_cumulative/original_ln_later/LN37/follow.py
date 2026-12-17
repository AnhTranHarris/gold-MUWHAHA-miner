from develop import *
import subprocess
S=np.dtype([('t','<i8'),('side','<i4'),('score','<f4')]);D=np.dtype([('t','<i8'),('ord','<i8'),('fill','<i8'),('side','<i4'),('score','<f4'),('kind','<i4')]);A=np.dtype(D.descr[:-1]);rr=[];sets={}
for m in range(1,10):
 a,f,i,z=data(m);sc,s=policy(np.ascontiguousarray(a['t']),z[:,2],z[:,3],z[:,4],f[:,59],i,0);v=np.empty(len(a),S);v['t']=a['t'];v['side']=s;v['score']=sc;v.tofile(W/f'signal{m:02}.bin');subprocess.run([str(W/'follow_scan'),str(U/f'month{m:02}.bin'),str(W/f'signal{m:02}.bin'),str(W/f'follow{m:02}.bin')],check=True)
# Threshold chosen only from pooled calibration proposal count; no outcome use.
B=[]
for m in range(1,10):
 a=np.memmap(W/f'follow{m:02}.bin',D,'r');valid=(a['t']%DAY>=120000)&(a['fill']%DAY<DAY-32000)&(a['fill']-a['t']<=2000);B.append((m,a,valid&(a['t']//DAY%5==0)))
for name,kind in [('follow',1),('failure_flip',-1),('both',0)]:
 C=[]
 for m,a,ca in B:
  ix=np.flatnonzero(a['kind']==kind) if kind else np.arange(len(a));C.append((m,a,ix,np.ascontiguousarray(a['t'][ix]),np.ascontiguousarray(a['score'][ix]),ca[ix]))
 lo=-3.;hi=3.
 for _ in range(18):
  th=(lo+hi)/2;n=sum(int(ca[admit(t,s,th,1500)].sum()) for m,a,ix,t,s,ca in C);lo,hi=(th,hi) if n>55635 else (lo,th)
 sets[name]={'threshold':hi,'calibration_target':55635,'kind':kind}
 for m,a,ix,t,s,ca in C:
  j=ix[admit(t,s,hi,1500)];p=np.empty(len(j),A)
  for k in A.names:p[k]=a[k][j]
  p.tofile(W/'follow_admit.bin');subprocess.run([str(W/'grade'),str(U/f'month{m:02}.bin'),str(W/'follow_admit.bin'),str(W/'follow_y.bin')],check=True);y=np.fromfile(W/'follow_y.bin','f4').reshape(len(p),2,8);v=y[np.arange(len(p)),(p['side']<0).astype('i4')]/100.;r=pd.read_csv(U/f'ref{m:02}.csv').sort_values('entry_time_msc',kind='stable');rt=r.entry_time_msc.to_numpy('i8');rs=np.where(r.side=='BUY',1,-1).astype('i1');ids=r.original_row.to_numpy('i8');valid=(p['t']%DAY>=120000)&(p['fill']%DAY<DAY-32000)&(p['fill']-p['t']<=2000);mp=match(p['fill'],p['side'],rt,rs)
  for block,b,br in [('all',np.ones(len(p),bool),-1),('cal',valid&(p['t']//DAY%5==0),0),('diag',valid&(p['t']//DAY%5==1),1)]:
   k=np.flatnonzero(b);eligible=b&np.isfinite(v).all(1);rm=np.ones(len(rt),bool) if br<0 else ((rt//DAY%5==br)&(rt%DAY>=120000)&(rt%DAY<DAY-32000));mm=match(p['fill'][k],p['side'][k],rt[rm],rs[rm]);rr.append(dict(month=m,policy=name,block=block,proposals=len(k),eligible=int(eligible.sum()),matches=int((mm>=0).sum()),sum30=float(v[eligible,3].sum(dtype='f8')),sumbar=float(v[eligible,5].sum(dtype='f8'))))
  pd.DataFrame(dict(decision_time_msc=p['t'],fill_quote_ordinal_zero_based=p['ord'],fill_time_msc=p['fill'],side=p['side'],score=p['score'],target_id=np.where(mp>=0,ids[np.maximum(mp,0)],-1),mark30_cents=v[:,3]*100,barrier_cents=v[:,5]*100)).to_csv(R/f'{name}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':1})
 print('EVAL',name,hi,flush=True)
df=pd.DataFrame(rr);df.to_csv(R/'follow_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['combined']=.6*g.mean30+.4*g.meanbar;g.to_csv(R/'follow_summary.csv');sets['selected']=g.xs('cal',level='block').combined.idxmax();(R/'follow_settings.json').write_text(json.dumps(sets,indent=2));print(g.to_string(),flush=True)
