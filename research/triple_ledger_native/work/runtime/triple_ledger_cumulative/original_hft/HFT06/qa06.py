import run06 as A,numpy as np,pandas as pd,json,sys
D,R,V=A.D,A.R,A.V
for m in map(int,sys.argv[1:]):
 q=R.raw(m);gap=V.gap(q);f,s,r=V.read(m,R.CF[0],q,gap);ix=A.alloc(q,f,m,0,2);rng=np.random.default_rng(60690+m);ix=np.sort(rng.choice(ix,min(20,len(ix)),False));z=A.prepare(q,f,s,r,ix);checks=0;prefix=0
 for i in range(len(ix)):
  lo,hi=z['off'][i:i+2];
  if hi<=lo:continue
  h=int(rng.integers(lo,hi));j=int(z['ord'][h]);ff=int(z['f'][i]);sg=int(z['s'][i]);t0=int(q['t'][ff]);e=ff
  while e+1<len(q) and q['t'][e+1]-t0<30000 and q['t'][e+1]-q['t'][e]<=2000:e+=1
  cash=lambda k: int(q['b'][ff]-q['a'][k]-2 if sg else q['b'][k]-q['a'][ff]-2)
  zz=A.prepare(q[:j+1],z['f'][i:i+1],z['s'][i:i+1],z['r'][i:i+1],np.array([0]));where=np.flatnonzero(zz['ord']==j);assert len(where)==1;hh=where[0];np.testing.assert_array_equal(z['x'][h],zz['x'][hh]);np.testing.assert_array_equal(z['geo'][h],zz['geo'][hh]);prefix+=112
  for a in range(13):
   req=j;cross=False;due=0;tar=0
   if a:
    tar=int(A.TAR[a-1]);tar=cash(j)+25 if tar==-1 else tar;due=min(26500,int(q['t'][j]-t0)+(2000 if a<=6 else 30000));req=-due-1
    for u in range(j,e+1):
     if q['t'][u]-t0>=due:break
     if cash(u)>=tar:req=u;cross=True;break
   assert req==z['req'][h,a];assert z['arr'][h,a]==(q['t'][req]-q['t'][j] if cross else -1)
   for l,lat in enumerate(A.LAT):
    rt=int(q['t'][req]) if req>=0 else t0-req-1;u=req+1 if req>=0 else ff+1
    if req<0:
     while u<=e and q['t'][u]<=rt:u+=1
    while u<=e and q['t'][u]<rt+lat:u+=1
    known=u<=e;assert known==bool(z['k'][h,a,l]);assert z['fo'][h,a,l]==(u if known else -1)
    if known:assert z['val'][h,a,l]==cash(u);assert bool(z['hit'][h,a,l])==bool(a and cross and cash(u)>=tar and q['t'][u]-t0<=due)
    checks+=1
 (D/f'prefix_qa_{m}.json').write_text(json.dumps(dict(month=m,prefix=prefix,labels=checks)));print('QA',m,prefix,checks,flush=True)
