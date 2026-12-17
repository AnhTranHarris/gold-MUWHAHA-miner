import run07 as A,numpy as np,pandas as pd,json,pathlib,hashlib,zipfile,sys
D,R,V=A.D,A.R,A.V
scores=[];fore=[];qa=[]
for pat in ['score_*.csv','persist_score_*.csv','widen_score_*.csv']:
 scores += [pd.read_csv(p) for p in sorted(D.glob(pat))]
z=pd.concat(scores,ignore_index=True);cols={x:('max' if x=='maxfill' else 'sum') for x in z.columns if x not in ['month','ci','stage','policy','lat']};summary=z.groupby(['ci','stage','policy','lat'],as_index=False).agg(cols);summary.to_csv(D/'economic_summary.csv',index=False)
for p in sorted(D.glob('forecast_*.csv')):fore.append(pd.read_csv(p))
f=pd.concat(fore);agg=f.groupby(['kind','target','cushion','horizon'],as_index=False)[['n','hit','pred','brier','obs','cross','cross_brier']].sum();agg['brier_mean']=agg.brier/agg.n;agg['cross_brier_mean']=agg.cross_brier/agg.obs;agg.to_csv(D/'temporal_forecast_summary.csv',index=False)
f=pd.concat([pd.read_csv(p) for p in sorted(D.glob('persist_forecast_*.csv'))]);agg=f.groupby(['target','cushion','horizon','lat'],as_index=False)[['n','hit','pred','brier','cross','known_cross','observed_hit']].sum();agg['p']=agg.pred/agg.n;agg['rate']=agg.hit/agg.n;agg['brier_mean']=agg.brier/agg.n;agg['retention']=agg.observed_hit/agg.known_cross;agg.to_csv(D/'persistence_forecast_summary.csv',index=False)
# Verify saved request digests and block disjointness on R99; independent deadline regrade and high-profit tier attribution.
for p in sorted(D.glob('*qa_*.json')):
 a=json.loads(p.read_text())
 if 'sha' not in a:continue
 req=D/p.name.replace('qa_','req_').replace('.json','.npz');assert req.exists() and R.sha(req)==a['sha'];qa.append(dict(batch=p.stem,n=a['n'],events=a['events'],sha=a['sha']))
pd.DataFrame(qa).to_csv(D/'evaluation_receipts.csv',index=False)
late=[];tier=[];alloc=[]
for m in range(2,10):
 q=R.raw(m);g=V.gap(q)
 for ci in range(4):
  f,s,r=V.read(m,R.CF[ci],q,g);b=q['t'][f]//1800000;seen=[]
  for path in sorted(D.glob(f'*req_{m}_{ci}_*.npz')):
   a=np.load(path);ii=a['ix'];ff=f[ii];ss=s[ii];blocks=np.unique(b[ii]);assert not np.intersect1d(blocks,seen).size;seen.extend(blocks.tolist());assert np.array_equal(ii,np.flatnonzero(np.isin(b,blocks)));alloc.append(dict(month=m,ci=ci,batch=path.stem,n=len(ii),blocks=len(blocks)));sc=pd.read_csv(D/path.name.replace('req_','score_').replace('.npz','.csv'));br=f[ii]+np.maximum(r[ii],0);safe=np.minimum(br,len(q)-1);baseline=np.where((r[ii]>0)&(br<len(q))&(q['t'][safe]-q['t'][ff]<26500),br,-26501)
   def fill(req,lat):
    tr=req>=0;rt=np.where(tr,q['t'][np.maximum(req,0)],q['t'][ff]-req-1);st=np.where(tr,req+1,np.searchsorted(q['t'],rt,side='right'));assert np.all(rt-q['t'][ff]<=26500);e=np.maximum(st,np.searchsorted(q['t'],rt+lat));ee=np.minimum(e,len(q)-1);age=q['t'][ee]-q['t'][ff];covered=(e<len(q))&(g[ee]==g[ff]);ok=covered&(age<30000);v=np.where(ss==0,q['b'][ee]-q['a'][ff]-2,q['b'][ff]-q['a'][ee]-2);return ok,v,age,covered
   for nm in sc.policy.unique():
    for lat in A.LAT:
     ok,v,age,covered=fill(a[nm],lat);bk,bv,ba,bc=fill(baseline,lat);u=ok&bk;x=sc[(sc.policy==nm)&(sc.lat==lat)].iloc[0];assert int(x.known)==ok.sum() and int(x.cash)==v[ok].sum() and int(x.delta)==(v-bv)[u].sum();late.append(dict(month=m,ci=ci,batch=path.stem,policy=nm,lat=lat,n=len(ii),known=int(ok.sum()),late=int((covered&~ok).sum()),unresolved=int((~covered).sum()),maxfill=int(age[ok].max()) if ok.any() else 0));
     if nm=='persist_fixed_profit':
      for t in [100,200,300,500]:tier.append(dict(month=m,ci=ci,batch=path.stem,lat=lat,target=t,base=int((bk&(bv>=t)).sum()),candidate=int((ok&(v>=t)).sum()),lost=int((u&(bv>=t)&(v<t)).sum()),gained=int((u&(bv<t)&(v>=t)).sum())))
   a.close()
 print('FINAL QA',m,flush=True)
pd.DataFrame(late).to_csv(D/'deadline_all.csv',index=False);pd.DataFrame(tier).to_csv(D/'profit_tiers.csv',index=False);pd.DataFrame(alloc).to_csv(D/'allocation_qa.csv',index=False)
