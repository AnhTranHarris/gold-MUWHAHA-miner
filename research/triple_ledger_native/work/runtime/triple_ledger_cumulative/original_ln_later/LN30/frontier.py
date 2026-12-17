"""Diagnostic only: retrospective per-month count calibration. No trading policy promotion."""
from research import *
from sequence import OLD

def main():
 rows=[]
 for m in range(5,10):
  z=np.load(W/f'score_m_1000_{m:02}.npz');t=z['t'];f=z['f'];p=z['p'];e=np.load(W/f'economic{m:02}.npz')['p'];a=ref(m);old=np.zeros_like(p);o=np.fromfile(P.parent/'LN29/work'/f'expert{m:02}.bin',OLD);ix=np.searchsorted(t,o['t']);assert np.array_equal(t[ix],o['t']);old[ix]=o['q'];v=np.maximum(p,old)*np.sqrt(np.maximum(e,1e-5)/.2);s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');q=v.max(1)
  for factor in (1.,1.15,1.5,2.,3.,4.,5.,8.):
   # Exact target capacity is diagnostic only; varying it is not a deployable policy.
   cap=int(len(a)*factor);lo=0.;hi=10.;cd=1500
   for _ in range(24):
    th=(lo+hi)/2;count=len(admit(t,q,th,cd));
    if count>cap:lo=th
    else:hi=th
   j=admit(t,q,hi,cd);mp=match(f[j],s[j],a);rows.append(dict(month=m,volume_multiple=factor,reference=len(a),proposals=len(j),correct=int((mp>=0).sum()),threshold=hi))
  print('frontier',m,rows[-1],flush=True)
 df=pd.DataFrame(rows);df.to_csv(R/'volume_frontier_diagnostic.csv',index=False);print(df.groupby('volume_multiple')[['reference','proposals','correct']].sum().to_string())
if __name__=='__main__':main()
