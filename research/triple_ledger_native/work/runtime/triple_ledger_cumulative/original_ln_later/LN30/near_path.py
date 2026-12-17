"""Paired offline price-path study around actual ledger entries. Never an inference feature."""
from research import *
from path_study import paths
from role import roles

def main():
 rows=[]
 for m in M:
  q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');t=np.ascontiguousarray(q['t']);b=np.ascontiguousarray(q['b']);a=np.ascontiguousarray(q['a']);r=ref(m);ix=r[:,1]-1;s=r[:,4].astype('i1');leg=roles(m);assert np.array_equal(t[ix],r[:,2]);base=paths(t,b,a,ix,s)
  for off in (-10000,-5000,-2000,2000,5000,10000):
   sought=r[:,2]+off;ind=np.searchsorted(t,sought,side='left');ind=np.minimum(ind,len(t)-1);ok=(t[ind]>=sought)&(t[ind]-sought<=1000)&(ind!=ix);x=paths(t,b,a,ind,s);ok&=np.isfinite(x).all(1)&np.isfinite(base).all(1)
   for role,z in [('all',ok),('first',ok&(leg==1)),('subsequent',ok&(leg!=1))]:
    y=base[z];v=x[z];assert len(v)>0;rows.append(dict(month=m,role=role,offset_ms=off,paired=len(v),target_favorable=float(np.mean(y[:,3]==1)),offset_favorable=float(np.mean(v[:,3]==1)),target_mfe_median=float(np.median(y[:,0])),offset_mfe_median=float(np.median(v[:,0])),target_better_mfe_fraction=float(np.mean(y[:,0]>v[:,0])),target_better_mae_fraction=float(np.mean(y[:,1]>v[:,1])),target_better_end30_fraction=float(np.mean(y[:,2]>v[:,2]))))
  print('near-path',m,flush=True)
 d=pd.DataFrame(rows);d.to_csv(R/'paired_near_path.csv',index=False);r=d[d.role=='all'];print(r.groupby('offset_ms').apply(lambda x:pd.Series({k:np.average(x[k],weights=x.paired) for k in ['target_favorable','offset_favorable','target_better_mfe_fraction','target_better_mae_fraction','target_better_end30_fraction']}),include_groups=False).to_string())
if __name__=='__main__':main()
