from research import *
# Disjoint trigger cohorts: earliest set scale per side, confirmed takes precedence.
# This is diagnostic, not an execution filter. Unknowns remain in denominator.
rows=[]
for m in range(1,10):
 a,x,ps,prior=load(m);n=a['pop']==3
 for s in (0,1):
  bits=(a['mask']>>(6*s))&63
  i=np.flatnonzero(n&(bits>0));b=bits[i];confirm=(b&56)>0;scale=np.where(confirm,np.where(b&8,0,np.where(b&16,1,2)),np.where(b&1,0,np.where(b&2,1,2)));# spread feature in causal log units
  sp=np.expm1(x[i,68]*5);bucket=np.digitize(sp,[10,20,35]);y=a['y'][i,s];v=a['valid'][i]>0
  for st in (0,1):
   for k in range(3):
    for j in range(4):
     f=(confirm==st)&(scale==k)&(bucket==j);g=f&v;Y=y[g];rows.append(dict(month=m,side=s,confirmed=st,scale=k,spread_bucket=j,probes=int(f.sum()),strict=int(g.sum()),wins=int((Y>0).sum()),net=int(Y.sum(dtype='i8'))))
d=pd.DataFrame(rows);d.to_csv(O/'reversal_context_monthly.csv',index=False);g=d.groupby(['side','confirmed','scale','spread_bucket']).sum(numeric_only=True).drop(columns='month').reset_index();g['accuracy']=g.wins/g.probes;g['net_per_probe']=g.net/g.probes/100;g.to_csv(O/'reversal_context_all.csv',index=False);print(g[g.probes>=5000].sort_values('accuracy',ascending=False).head(10).to_string(index=False))
