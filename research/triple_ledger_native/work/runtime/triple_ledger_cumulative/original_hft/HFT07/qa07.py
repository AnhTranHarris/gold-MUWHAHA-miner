import run07 as A,numpy as np,pandas as pd,sys,json
D,R,V=A.D,A.R,A.V
for m in map(int,sys.argv[1:]):
 q=R.raw(m);g=V.gap(q);f,s,r=V.read(m,R.CF[0],q,g);pre=A.prefix(q);ix=A.alloc(q,f,m,0,2);rng=np.random.default_rng(7700+m);ix=np.sort(rng.choice(ix,min(16,len(ix)),False));z=A.prepare(q,f,s,r,ix,pre);checks=0;geom=0;prefix=0
 for i in range(len(ix)):
  lo,hi=z['off'][i:i+2]
  if hi<=lo:continue
  h=int(rng.integers(lo,hi));j=int(z['ord'][h]);ff=int(z['f'][i]);sg=int(z['s'][i]);t0=int(q['t'][ff]);now=int(q['t'][j]);e=ff
  while e+1<len(q) and q['t'][e+1]-t0<30000 and q['t'][e+1]-q['t'][e]<=2000:e+=1
  cash=lambda u:int(q['b'][ff]-q['a'][u]-2 if sg else q['b'][u]-q['a'][ff]-2)
  # exact independent scalar tick travel from causal quote prefix, reset at last large gap
  for w,win in enumerate([7000,14000,45000,180000]):
   l=int(np.searchsorted(q['t'][:j+1],now-win));l=max(l,int(pre[2][j]));mid=(q['b'][l:j+1].astype('f8')+q['a'][l:j+1])*.005;d=np.diff(mid);disp=(mid[-1]-mid[0])*(-1 if sg else 1);path=np.abs(d).sum();v=[disp,disp/max(.01,path),path,np.sqrt((d*d).sum()),(now-int(q['t'][l]))/win];np.testing.assert_allclose(z['geo7'][h,w*5:w*5+5],v,rtol=3e-5,atol=2e-6);geom+=5
  # independent scalar fill/first crossing check and witness semantics
  for ac in range(A.A):
   req=j;cross=False;due=0;cap=30000;tar=int(A.tar[ac]);
   if ac:
    due=min(26500,now-t0+int(A.hz[ac]));cap=30000 if A.hz[ac]==30000 else min(30000,now-t0+int(A.hz[ac])+1);req=-due-1
    for u in range(j,e+1):
     if q['t'][u]-t0>=due:break
     if cash(u)>=tar+int(A.cush[ac]):req=u;cross=True;break
   assert req==z['req7'][h,ac] and cross==bool(z['cross7'][h,ac]);
   for li,lat in enumerate(A.LAT):
    rt=int(q['t'][req]) if req>=0 else t0-req-1;u=req+1 if req>=0 else ff+1
    if req<0:
     while u<=e and q['t'][u]<=rt:u+=1
    while u<=e and q['t'][u]<rt+lat:u+=1
    known=u<=e;assert known==bool(z['k7'][h,ac,li]);assert z['fo7'][h,ac,li]==(u if known else -1)
    if known:assert z['val7'][h,ac,li]==cash(u);assert bool(z['hit7'][h,ac,li])==bool(ac and cross and cash(u)>=tar and q['t'][u]-t0<cap)
    checks+=1
 # all saved request streams: check late fills outside strict window independently; coverage censor separately.
 late=[];parity=0
 for path in sorted(D.glob(f'*req_{m}_0_*.npz')):
  a=np.load(path);ii=a['ix'];ff=f[ii];ss=s[ii];stage=int(path.stem.rsplit('_',1)[1]);sc=pd.read_csv(D/path.name.replace('req_','score_').replace('.npz','.csv'))
  for nm in sc.policy.unique():
   req=a[nm];tr=req>=0;rt=np.where(tr,q['t'][np.maximum(req,0)],q['t'][ff]-req-1);st=np.where(tr,req+1,np.searchsorted(q['t'],rt,side='right'));assert np.all(rt-q['t'][ff]<=26500)
   for li,lat in enumerate(A.LAT):
    e=np.maximum(st,np.searchsorted(q['t'],rt+lat));ee=np.minimum(e,len(q)-1);age=q['t'][ee]-q['t'][ff];covered=(e<len(q))&(g[ee]==g[ff]);ok=covered&(age<30000);v=np.where(ss==0,q['b'][ee]-q['a'][ff]-2,q['b'][ff]-q['a'][ee]-2);x=sc[(sc.policy==nm)&(sc.lat==lat)].iloc[0];assert int(x.known)==ok.sum() and int(x.cash)==v[ok].sum();parity+=len(ii);late.append(dict(batch=path.stem,policy=nm,lat=lat,n=len(ii),known=int(ok.sum()),late=int((covered&~ok).sum()),unresolved=int((~covered).sum()),maxfill=int(age[ok].max()) if ok.any() else 0))
 pd.DataFrame(late).to_csv(D/f'deadline_qa_{m}.csv',index=False);(D/f'scalar_qa_{m}.json').write_text(json.dumps(dict(month=m,geometry=geom,labels=checks,independent_request_checks=parity)));print('QA',m,geom,checks,parity,flush=True)
