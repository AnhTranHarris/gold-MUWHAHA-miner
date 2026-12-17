"""Offline reach diagnostic for independent archived V15F signals, not runtime labels."""
from research import *
import zipfile
from role import roles
with zipfile.ZipFile(P.parent/'R9_HYBRIDGATE_ENTRY_ONLY_V14_V15F_SOURCE_20261123.zip') as z:d=pd.read_csv(z.open('V15_RESEARCH/V15F_INDEPENDENT_SOURCE_REPLAY.csv'))
rows=[]
for m in M:
 a=ref(m);v=d[d.month==m].sort_values('entry_time_msc');t=v.entry_time_msc.to_numpy('i8');side=v.side.to_numpy();i=np.searchsorted(t,a[:,2],side='right')-1;j=np.maximum(i,0);age=np.where(i>=0,a[:,2]-t[j],10**15);s=side[j]==a[:,4];l=roles(m)
 for name,sel in [('all',np.ones(len(a),bool)),('first',l==1),('sub',l!=1)]:
  r=dict(month=m,role=name,n=int(sel.sum()))
  for k in [1,2,5,10,20,30]:r[f'timing_{k}']=int(np.sum(sel&(age<=1000*k)));r[f'side_{k}']=int(np.sum(sel&(age<=1000*k)&s))
  rows.append(r)
r=pd.DataFrame(rows);r.to_csv(R/'source_antecedent_reach.csv',index=False)
