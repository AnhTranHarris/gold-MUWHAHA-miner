import prepare as P,models as M
import numpy as np,pandas as pd,pathlib,sys
D=M.D
rows=[];sub=[]
for m in range(1,10):
 a=M.load(m);q=P.r.raw(m);g=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];n=len(a['s']);s=a['s'];i=np.arange(n);timer=np.full(n,-26501,'i4');rv,rk,re,rl=P.r.grade(q,g,a['f'],s,a['rq']);np.testing.assert_array_equal(rv,a['ref']);np.testing.assert_array_equal(rk,a['rk']);
 with np.load(D/'online'/f'decisions_{m}.npz') as z:
  side=z['ledger_tail_hybrid'];req=np.where(side==s,a['rq'],timer).astype('i4')
  tests=[('online','ledger_tail_hybrid',side.copy(),req)]
 with np.load(D/'menu'/f'decisions_{m}.npz') as z:
  for name in ['menu3_cash','menu3_preserve','menu3_ledger','menu3_conversion']:
   tests.append(('menu',name,z[name+'_side'].copy(),z[name+'_request'].copy()))
 blocks=a['ts']//1800000;days=np.unique(blocks);first=blocks<=days[max(0,int(len(days)*.25)-1)]
 for folder,name,side,req in tests:
  v,k,e,l=P.r.grade(q,g,a['f'],side,req);scores=pd.read_csv(D/folder/f'score_{m}.csv');scores=scores[scores.model==name].sort_values('lat');assert np.array_equal((v*k).sum(0),scores.net) and np.array_equal(k.sum(0),scores.known) and np.array_equal(l.sum(0),scores.late)
  for j,lat in enumerate(M.LAT):
   pair=k[:,j]&rk[:,j];b=rv[:,j];vv=v[:,j];rows.append(dict(month=m,model=name,lat=lat,known=int(k[:,j].sum()),late=int(l[:,j].sum()),unknown=int((~k[:,j]).sum()),net=int(vv[k[:,j]].sum()),paired_vs_strict=int((vv[pair]-b[pair]).sum()),new_known=int((k[:,j]&~rk[:,j]).sum()),lost_known=int((~k[:,j]&rk[:,j]).sum()),tail_gain=int((pair&(b<500)&(vv>=500)).sum()),tail_loss=int((pair&(b>=500)&(vv<500)).sum()),latest=int((q['t'][e[:,j]]-q['t'][a['f']])[k[:,j]].max(initial=0))))
   for label,mask in [('initial_quarter',first),('wider_three_quarters',~first)]:
    z=pair&mask;sub.append(dict(month=m,model=name,lat=lat,population=label,paths=int(mask.sum()),paired=int((vv[z]-b[z]).sum()),known=int((k[:,j]&mask).sum()),net=int(vv[k[:,j]&mask].sum())))
 print('verification',m,5*n*3,flush=True)
 pd.DataFrame(rows).to_csv(D/'verified_challengers.csv',index=False);pd.DataFrame(sub).to_csv(D/'chronological_subsets.csv',index=False)
print(pd.DataFrame(rows).groupby(['model','lat'])[['paired_vs_strict','new_known','lost_known','tail_gain','tail_loss']].sum().to_string());print(pd.DataFrame(sub).groupby(['model','population','lat'])[['paths','paired']].sum().to_string());print('latest',max(x['latest'] for x in rows))
