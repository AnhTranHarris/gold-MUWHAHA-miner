# Evidence-driven admission-only refinement. Estimate score residual by spread/volatility
# from actual parent proposals on calibration subset A; preserve directions, test on B and diagnostic.
from conditional import *
from develop import policy,loadpath

def bins(sp,vol):return np.digitize(sp,[.12,.16,.20,.24,.32])*3+np.digitize(vol,[.6,1.5])
def run():
 sums=np.zeros(18);counts=np.zeros(18);A=[];target=0
 for m in range(1,10):
  a,f=read(m);p=loadpath(m,len(a));z=np.load(f'/tmp/ln36/score{m:02}.npy',mmap_mode='r');t=np.ascontiguousarray(a['t']);_,ca,di=blocks(a);fitA=ca&(t//DAY//5%2==0);calB=ca&~fitA;g=np.load(W/f'score{m:02}.npy',mmap_mode='r');sc,s=policy(t,z[:,2],z[:,3],z[:,4],f[:,59],p,g,0);ix=admit(t,sc,-.15332501384136776,1500);cell=bins(a['x'][:,27],p[:,34]);j=ix[fitA[ix]&np.isfinite(a['y'][ix,0,3])];y=a['y'][j,(s[j]<0).astype('i4')]/100.;reward=.6*y[:,3]+.4*y[:,5];sums+=np.bincount(cell[j],weights=np.clip(reward,-5,5),minlength=18);counts+=np.bincount(cell[j],minlength=18);target+=int(calB[ix].sum());r=pd.read_csv(U/f'ref{m:02}.csv').sort_values('entry_time_msc',kind='stable');rt=r.entry_time_msc.to_numpy('i8');rs=np.where(r.side=='BUY',1,-1).astype('i1');ids=r.original_row.to_numpy('i8');A.append((m,a,t,fitA,calB,di,sc,s,cell,rt,rs,ids))
 prior=sums.sum()/counts.sum();table=(sums+500*prior)/(counts+500)-prior;pd.DataFrame(dict(cell=np.arange(18),n=counts,adjustment=table)).to_csv(R/'cost_table.csv',index=False)
 rows=[];settings={}
 for name,w in [('ln36',0.),('cost25',.25),('cost50',.5),('cost100',1.)]:
  raw=[v[6]+w*table[v[8]] for v in A];lo=-3.;hi=3.
  for _ in range(20):
   th=(lo+hi)/2;n=sum(int(v[4][admit(v[2],sc,th,1500)].sum()) for v,sc in zip(A,raw));lo,hi=(th,hi) if n>target else (lo,th)
  if w==0:hi=-.15332501384136776
  settings[name]=dict(weight=w,threshold=hi)
  for (m,a,t,fa,cb,di,sc,s,cell,rt,rs,ids),scores in zip(A,raw):
   ix=admit(t,scores,hi,1500)
   for bn,b in [('all',None),('fitA',fa),('calB',cb),('diag',di)]:
    j=ix if b is None else ix[b[ix]];rm=np.ones(len(rt),bool) if b is None else (rt%DAY>=120000)&(rt%DAY<DAY-32000)&((rt//DAY%5==1) if bn=='diag' else ((rt//DAY%5==0)&(rt//DAY//5%2==(0 if bn=='fitA' else 1))));rows.append(dict(month=m,policy=name,block=bn,**grade(a,j,s[j],rt[rm],rs[rm],ids[rm])))
 df=pd.DataFrame(rows);df.to_csv(R/'cost_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['combined']=.6*g.mean30+.4*g.meanbar;g.to_csv(R/'cost_summary.csv');(R/'cost_settings.json').write_text(json.dumps(settings,indent=2));print(g[['proposals','matches','mean30','meanbar','combined']].to_string(),flush=True)
if __name__=='__main__':run()
