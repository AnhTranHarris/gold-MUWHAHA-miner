"""Retrospective same monthly counts. Diagnostic only, never a deployed threshold policy."""
from research import *
from sequence import OLD

def main():
 rows=[]
 for m in range(5,10):
  z=np.load(W/f'score_m_1000_{m:02}.npz');t=z['t'];f=z['f'];p=z['p'];e=np.load(W/f'economic{m:02}.npz')['p'];a=ref(m);o=np.fromfile(P.parent/'LN29/work'/f'expert{m:02}.bin',OLD);ix=np.searchsorted(t,o['t']);assert np.array_equal(t[ix],o['t']);old=np.zeros_like(p);old[ix]=o['q'];cp=np.load(W/f'calibrated{m:02}.npz')['p'];cap=int(pd.read_csv(P.parent/'LN29/results'/f'credit_primary_{m:02}.csv.gz').shape[0]);pol={'free':old,'mil':p,'economic':np.maximum(p,old)*np.sqrt(np.maximum(e,1e-5)/.2),'cal_no_phase':cp[:,:,0],'cal_phase':cp[:,:,1]}
  if (W/f'trajectory{m:02}.npz').exists():
   q=np.load(W/f'trajectory{m:02}.npz')['p'];pol['trajectory_global']=q[:,:,0];pol['trajectory_coop']=cp[:,:,1]*np.exp(.25*np.clip(q[:,:,1],-3,3))
  for name,v in pol.items():
   s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');q=v.max(1);lo=0.;hi=10.;cd=1500
   for _ in range(28):
    th=(lo+hi)/2;count=len(admit(t,q,th,cd));
    if count>cap:lo=th
    else:hi=th
   j=admit(t,q,hi,cd);mp=match(f[j],s[j],a);tm=np.sort(f[j]);# independent one-to-one timing (all sides mapped to +1)
   aa=a.copy();aa[:,4]=1;tmh=match(tm,np.ones(len(tm),'i1'),aa);rows.append(dict(month=m,policy=name,reference=len(a),target_proposals=cap,proposals=len(j),correct=int((mp>=0).sum()),timing_only=int((tmh>=0).sum()),threshold=hi))
  print('equal volume',m,cap,flush=True)
 df=pd.DataFrame(rows);df.to_csv(R/'equal_volume_comparison.csv',index=False);print(df.groupby('policy')[['reference','target_proposals','proposals','correct','timing_only']].sum().to_string())
if __name__=='__main__':main()
