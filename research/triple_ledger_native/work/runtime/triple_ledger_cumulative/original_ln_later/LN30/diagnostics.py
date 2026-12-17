from research import *
from role import roles
@nb.njit(cache=True)
def timing(f,t):
 i=j=n=0
 while i<len(f) and j<len(t):
  if f[i]<t[j]-1000:i+=1
  elif f[i]>t[j]+1000:j+=1
  else:i+=1;j+=1;n+=1
 return n
@nb.njit(cache=True)
def local_rank(f,p,a,u):
 # Offline diagnostic: does exact representative score lead the neighboring risk set?
 n=hits=0;tot=0.
 for i in range(len(f)):
  k=u[i]
  if k<0:continue
  s=0 if a[k,4]>0 else 1;v=p[i,s];lo=np.searchsorted(f,a[k,2]-4000);hi=np.searchsorted(f,a[k,2]+4000,side='right');above=0
  for j in range(lo,hi):
   if p[j,s]>v:above+=1
  n+=1;hits+=above==0;tot+=(above+1)/max(1,hi-lo)
 return n,hits,tot
rows=[];ph=[]
for path in sorted(R.glob('proposals_*.csv.gz')):
 m=int(path.name.split('.')[0].split('_')[-1]);a=ref(m);leg=roles(m);d=pd.read_csv(path);f=d.fill_time_msc.to_numpy('i8');side=d.side.to_numpy('i1');mp=match(f,side,a);hit=np.zeros(len(a),'?');hit[mp[mp>=0]]=True;n=timing(f,a[:,2]);rows.append(dict(policy=path.name.rsplit('_',1)[0],month=m,reference=len(a),proposals=len(d),timing_only=n,correct=int(hit.sum()),first_ref=int((leg==1).sum()),first_hit=int((hit&(leg==1)).sum()),sub_ref=int((leg>1).sum()),sub_hit=int((hit&(leg>1)).sum())))
 for lo,hi in [(0,5),(5,10),(10,20),(20,30),(30,45),(45,60)]:
  target=(a[:,2]%60000>=lo*1000)&(a[:,2]%60000<hi*1000);p=(f%60000>=lo*1000)&(f%60000<hi*1000);ph.append(dict(policy=path.name.rsplit('_',1)[0],month=m,phase=f'{lo}-{hi-1}',reference=int(target.sum()),proposals=int(p.sum()),correct=int((hit&target).sum())))
pd.DataFrame(rows).to_csv(R/'timing_direction_roles.csv',index=False);pd.DataFrame(ph).to_csv(R/'phase.csv',index=False)
print(pd.DataFrame(rows).groupby('policy')[['reference','proposals','timing_only','correct','first_ref','first_hit','sub_ref','sub_hit']].sum().to_string(),flush=True)
# Direction and local ranking at target-assigned times are retrospective diagnostics, NOT autonomous decisions.
rr=[]
for m in M:
 for k in 'abc':
  z=np.load(W/f'score_{k}_1000_{m:02}.npz');a=ref(m);f=z['f'];p=z['p'];u=assign(f,a);j=np.flatnonzero(u>=0);s=np.where(p[:,0]>=p[:,1],1,-1);n,top,r=local_rank(f,p,a,u);rr.append(dict(model=k,month=m,reference=len(a),reachable=n,correct_side_at_assigned=int((s[j]==a[u[j],4]).sum()),local_top_rank=top,mean_relative_rank=r/max(n,1)))
pd.DataFrame(rr).to_csv(R/'oracle_time_direction_and_local_rank.csv',index=False);print(pd.DataFrame(rr).groupby('model')[['reference','reachable','correct_side_at_assigned','local_top_rank']].sum().to_string(),flush=True)
