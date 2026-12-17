"""Fourth cycle: interpretable event-conditioned direction arbitration on frozen timestamps.
Fit no new classifier; use only observed virtual state and fitted economic forecast.
Calibration determines a challenger, diagnostic blocks expose generalization failures.
"""
from develop import *
A=[]
for m in range(5,10):
 z=np.load(U/f'work/meta{m:02}.npz');s=np.load(W/f'scores{m:02}.npz');t,f=z['t'],z['f'];d=pd.read_csv(V/f'results/forward_1_{m:02}.csv.gz');ix=np.searchsorted(t,d.decision_time_msc.to_numpy());assert np.array_equal(t[ix],d.decision_time_msc);assert np.array_equal(f[ix],d.fill_time_msc)
 life=np.memmap(W/f'life{m:02}.bin','f4','r',shape=(len(t),4,2,8))[ix];out=np.memmap(W/f'out{m:02}.bin','f4','r',shape=(len(t),2,8))[ix];v=s['pred'][ix];p=s['p'][ix];c=s['cal'][ix];di=s['diag'][ix];side=d.side.to_numpy('i1');a=old.ref(m)
 # First two bands are developing, last two are observed/mature lifecycle information.
 # Corrected direction advantage (positive for BUY); price location and pullback from best observed exit, directional symmetry.
 w=np.minimum(life[:,:,0,0],life[:,:,1,0]);margin=life[:,:,0,1]-life[:,:,1,1];ret=life[:,:,:,2];gap=life[:,:,:,3];peakage=life[:,:,:,4];exhaust=life[:,:,:,7]
 # Mature and recent state direction. A reversal hypothesis needs mature directional strength and observable retracement.
 recent=np.sum(w[:,:2]*margin[:,:2],1)/(1+np.sum(w[:,:2],1));mature=np.sum(w[:,2:]*margin[:,2:],1)/(1+np.sum(w[:,2:],1));g=np.sum(w[:,2:,None]*gap[:,2:,:],1)/(1+np.sum(w[:,2:],1)[:,None]);e=np.sum(w[:,2:,None]*exhaust[:,2:,:],1)/(1+np.sum(w[:,2:],1)[:,None]);pa=np.sum(w[:,2:,None]*peakage[:,2:,:],1)/(1+np.sum(w[:,2:],1)[:,None]);adv=v[:,0,2]-v[:,1,2];ledger_margin=(p[:,0]-p[:,1])*side
 A.append((m,t[ix],f[ix],side,c,di,a,out,adv,ledger_margin,recent,mature,g,e,pa))
rows=[];streams={};configs={}
# Compare a directional correction only when it is supported by current price-path state, not an unconditional reversal rule.
for mode in ('baseline','economic','continuation','reversal','transition','weak_ledger'):
 for threshold in ((0,) if mode=='baseline' else (.12,.25)):
  n=f'{mode}_{threshold:g}';configs[n]={'mode':mode,'economic_margin':threshold};streams[n]=[]
  for m,t,f,s,c,d,a,o,adv,lm,recent,mature,g,e,pa in A:
   alt=-s;k=(s<0).astype('i4');i=np.arange(len(s));flip=(adv*s < -threshold)
   if mode=='baseline':flip[:]=False
   elif mode=='continuation':flip&=(recent*alt>10)&(mature*alt>10)
   elif mode=='reversal':flip&=(mature*s>15)&(g[i,k]>30)&(e[i,k]>.45)&(pa[i,k]>=1.)
   elif mode=='transition':flip&=(recent*alt>5)&(mature*s>10)
   elif mode=='weak_ledger':flip&=(lm<.08)
   new=np.where(flip,-s,s).astype('i1');streams[n].append((m,t,f,new,a))
   for block,mask in [('all',np.ones(len(t),bool)),('cal',c),('diag',d)]:
    j=np.flatnonzero(mask);aa=a if block=='all' else a[(a[:,2]//DAY%5==(0 if block=='cal' else 1))&(a[:,2]%DAY>=120000)&(a[:,2]%DAY<DAY-32000)];mp=old.match(f[j],new[j],aa);v=o[j,(new[j]<0).astype('i4')];valid=np.isfinite(v).all(1);v=v[valid];rows.append(dict(policy=n,month=m,block=block,proposals=len(j),matches=int((mp>=0).sum()),flips=int(flip[j].sum()),eligible=len(v),sum30=float(v[:,3].sum(dtype='f8')/100),sumbar=float(v[:,5].sum(dtype='f8')/100),win=int((v[:,4]==1).sum()),positive8=int((v[:,1]>0).sum())))
df=pd.DataFrame(rows);df.to_csv(R/'event_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['win_rate']=g.win/g.eligible;g.to_csv(R/'event_summary.csv');cal=g.xs('cal',level='block');feas=cal[cal.matches>=.99*cal.loc['baseline_0','matches']];chosen=str(feas.meanbar.idxmax());(R/'event_settings.json').write_text(json.dumps(dict(configs=configs,selected=chosen,criterion='cal barrier mean subject to >=99% control calibration matches, including no-change control'),indent=2));print(g[['matches','flips','mean30','meanbar']].to_string());print('selected',chosen)
for n in set([chosen,'reversal_0.12','transition_0.12']):
 for m,t,f,s,a in streams[n]:
  mp=old.match(f,s,a);pd.DataFrame(dict(decision_time_msc=t,fill_time_msc=f,side=s,target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'event_{n}_{m:02}.csv.gz',index=False,compression='gzip')
