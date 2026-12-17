from study import *
r=[]
for m in range(1,10):
 a=old.ref(m);g=a[1:,2]-a[:-1,3];s=a[1:,4]!=a[:-1,4]
 for label,l,h in [('overlap',-10**15,0),('0–1s',0,1000),('1–2s',1000,2000),('2–5s',2000,5000),('5–15s',5000,15000),('15–30s',15000,30000),('30–60s',30000,60000),('60s+',60000,10**15)]:
  z=(g>=l)&(g<h);r.append(dict(month=m,interval=label,n=int(z.sum()),opposite=int((s&z).sum())))
pd.DataFrame(r).to_csv(R/'post_exit_gap.csv',index=False)
