"""Offline path evidence for actual matched and unmatched proposal populations."""
from research import *
from path_study import paths

def main():
 rows=[]
 for m in range(5,10):
  q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');t=np.ascontiguousarray(q['t']);b=np.ascontiguousarray(q['b']);a=np.ascontiguousarray(q['a'])
  for model in ['free','econ','cal','trajectory','shadow']:
   p=R/f'proposals_{model}_{m:02}.csv.gz'
   if not p.exists():continue
   d=pd.read_csv(p);ix=np.searchsorted(t,d.fill_time_msc.to_numpy());assert np.array_equal(t[ix],d.fill_time_msc);x=paths(t,b,a,ix,d.side.to_numpy('i1'));valid=np.isfinite(x).all(1);match=d.target_id.to_numpy()>=0
   for g,sel in [('matched',valid&match),('unmatched',valid&~match)]:
    z=x[sel];rows.append(dict(model=model,month=m,group=g,n=len(z),favorable_first=float(np.mean(z[:,3]==1)),adverse_first=float(np.mean(z[:,3]==-1)),ret15_positive=float(np.mean(z[:,6]>0)),mfe_median=float(np.median(z[:,0])),mae_median=float(np.median(z[:,1]))))
  print('matched path',m,flush=True)
 r=pd.DataFrame(rows);r.to_csv(R/'matched_unmatched_path.csv',index=False);print(r.groupby(['model','group']).apply(lambda x:pd.Series({'n':x.n.sum(),**{k:np.average(x[k],weights=x.n) for k in ['favorable_first','adverse_first','ret15_positive']}}),include_groups=False).to_string())
if __name__=='__main__':main()
