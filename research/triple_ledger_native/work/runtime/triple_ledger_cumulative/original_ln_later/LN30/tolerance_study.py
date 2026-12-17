"""Same proposal ledgers, one-to-one matching at several tolerances. ±1s gate unchanged."""
from research import *
@nb.njit(cache=True)
def hit(f,d,a,tol,ignore_side):
 total=0
 for s in (-1,1):
  if ignore_side and s==-1:continue
  i=j=0
  while i<len(f) and j<len(a):
   if not ignore_side and d[i]!=s:i+=1;continue
   if not ignore_side and a[j,4]!=s:j+=1;continue
   if f[i]<a[j,2]-tol:i+=1
   elif f[i]>a[j,2]+tol:j+=1
   else:total+=1;i+=1;j+=1
 return total
rows=[]
for p in sorted(R.glob('proposals_*.csv.gz')):
 m=int(p.name.split('.')[0].split('_')[-1]);a=ref(m);d=pd.read_csv(p);f=d.fill_time_msc.to_numpy('i8');s=d.side.to_numpy('i1');
 for tol in (1000,2000,5000,10000,15000,30000):
  rows.append(dict(policy=p.name.rsplit('_',1)[0],month=m,tolerance_ms=tol,reference=len(a),proposals=len(d),timing_only=hit(f,s,a,tol,True),correct=hit(f,s,a,tol,False)))
x=pd.DataFrame(rows);x.to_csv(R/'tolerance_study.csv',index=False);print(x[x.policy.isin(['proposals_free','proposals_cal','proposals_econ'])].groupby(['policy','tolerance_ms'])[['reference','proposals','timing_only','correct']].sum().to_string())
