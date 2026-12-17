"""Check compiled occupancy scheduling prefix invariance and independent score replay."""
from opportunity import *
rows=[]
for mode in (0,1):
 t=pd.read_csv(O/f'opportunity_training_{mode}.csv')
 for m in (2,5,9):
  a,b,s,x=data(m,mode);z=phi(x);w=np.load(O/f'opportunity_{mode}_{m}.npz',allow_pickle=False)['coef'];cap=4000
  for variant,name in [(0,'R31_rank_parent'),(1,'R31_rank_joint')]:
   th=float(t[(t.month==m)&(t.model==name)].threshold.iloc[0]);score,side=calc(a,s,z,w,variant);allout=schedule(a['dt'].copy(),a['t'].copy(),score,side,th);old=np.fromfile(T/f'r{mode}/m{m}_{name}.bin',U)['side'];assert np.array_equal(allout,old);ps,pd0=calc(a[:cap],s[:cap],z[:cap],w,variant);short=schedule(a['dt'][:cap].copy(),a['t'][:cap].copy(),ps,pd0,th);assert np.array_equal(short,old[:cap]);rows.append(dict(mode=mode,month=m,model=name,full_decision_comparisons=len(old),prefix_comparisons=cap))
pd.DataFrame(rows).to_csv(O/'opportunity_qa.csv',index=False);print('QA',sum(x['full_decision_comparisons'] for x in rows),sum(x['prefix_comparisons'] for x in rows))
