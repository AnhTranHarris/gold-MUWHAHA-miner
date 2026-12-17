import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import research as R
import numpy as np,pandas as pd
D=R.D;U=R.U;r=U.r;M=R.M

def replay(q,g,f,s,req):
 t=q['t'];tm=req<0;rt=np.where(tm,t[f]-req-1,t[np.maximum(req,0)]);assert np.all((rt>=t[f])&(rt-t[f]<=26500));e0=np.where(tm,np.searchsorted(t,rt,side='right'),req+1);v=[];k=[];late=[];end=[]
 for lat in [0,250,1000]:
  e=np.maximum(e0,np.searchsorted(t,rt+lat,side='left'));ee=e.clip(0,len(t)-1);cov=(e<len(t))&(g[ee]==g[f]);age=t[ee]-t[f];ok=cov&(age<30000);cash=np.where(s==0,q['b'][ee]-q['a'][f]-2,q['b'][f]-q['a'][ee]-2);v.append(cash);k.append(ok);late.append(cov&~ok);end.append(age)
 return tuple(np.stack(x,1) for x in [v,k,late,end])
rows=[];sub=[];diagnostic=[];opportunity=[]
tests=[(D,'strict'),(D,'range04'),(D,'bilateral_cash'),(D/'hierarchy','hier_current_value'),(D/'proposals','proposal_nonlinear_cash')]
for m in range(1,10):
 a=U.load(m);q=r.raw(m);g=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];n=len(a['s']);f=a['f'];rv,rk,rl,ra=replay(q,g,f,a['s'],a['rq']);np.testing.assert_array_equal(rv,a['ref']);np.testing.assert_array_equal(rk,a['rk']);blocks=a['ts']//1800000;ds=np.unique(blocks);first=blocks<=ds[max(0,int(len(ds)*.25)-1)];i=np.arange(n);full=a['k'].all((1,2,3))&rk.all(1);best=a['y'].min(3).max(2);vs=best[i,a['s']];vo=best[i,1-a['s']];gap=np.abs(vs-vo);top=best.max(1)
 for gg in range(4):
  k=full&(a['g']==gg);non=k&(gap>0);high=k&(gap>=200)
  opportunity.append(dict(month=m,formation=gg,n=int(k.sum()),both_positive=int((k&(vs>0)&(vo>0)).sum()),selected_only=int((k&(vs>0)&(vo<=0)).sum()),opposite_only=int((k&(vs<=0)&(vo>0)).sum()),neither_positive=int((k&(vs<=0)&(vo<=0)).sum()),non_tie=int(non.sum()),selected_superior=int((non&(vs>vo)).sum()),high_stakes=int(high.sum()),high_stakes_correct=int((high&(vs>vo)).sum()),opportunity_regret_cents=int((top[k]-vs[k]).sum(dtype='i8')),high_stakes_regret_cents=int((top[high]-vs[high]).sum(dtype='i8'))))
 for folder,name in tests:
  z=np.load(folder/'menu'/f'decisions_{m}.npz');np.testing.assert_array_equal(z['f'],f);side=z[name+'_side'];req=z[name+'_request'];z.close();v,k,l,age=replay(q,g,f,side,req);sc=pd.read_csv(folder/'menu'/f'score_{m}.csv').query('model==@name').sort_values('lat');np.testing.assert_array_equal((v*k).sum(0),sc.net);np.testing.assert_array_equal(k.sum(0),sc.known);np.testing.assert_array_equal(l.sum(0),sc.late)
  for j,lat in enumerate([0,250,1000]):
   pair=k[:,j]&rk[:,j];delta=v[:,j]-rv[:,j];loss=np.minimum(v[:,j],0)-np.minimum(rv[:,j],0);rows.append(dict(month=m,model=name,lat=lat,n=n,known=int(k[:,j].sum()),late=int(l[:,j].sum()),paired=int(delta[pair].sum(dtype='i8')),paired_loss_saving=int(loss[pair].sum(dtype='i8')),latest=int(age[k[:,j],j].max(initial=0))))
   for label,mask in [('initial_quarter',first),('wider_three_quarters',~first)]:
    zz=pair&mask;sub.append(dict(month=m,model=name,lat=lat,population=label,paths=int(mask.sum()),paired=int(delta[zz].sum(dtype='i8')),paired_loss_saving=int(loss[zz].sum(dtype='i8')),known=int((k[:,j]&mask).sum()),net=int(v[k[:,j]&mask,j].sum(dtype='i8'))))
  for gg in range(4):
   for label,mask in [('all',full&(a['g']==gg)&(gap>0)),('material_2plus',full&(a['g']==gg)&(gap>=200))]:
    own=best[i,side];diagnostic.append(dict(month=m,model=name,formation=gg,population=label,n=int(mask.sum()),correct=int((mask&(own==top)).sum()),regret_cents=int((top[mask]-own[mask]).sum(dtype='i8'))))
 pd.DataFrame(rows).to_csv(D/'verified_challengers.csv',index=False);pd.DataFrame(sub).to_csv(D/'chronological_subsets.csv',index=False);pd.DataFrame(opportunity).to_csv(D/'formation_opportunity.csv',index=False);pd.DataFrame(diagnostic).to_csv(D/'directional_stakes.csv',index=False);print('verified',m,n*len(tests)*3,flush=True)
print(pd.DataFrame(sub).groupby(['model','population','lat'])[['paths','paired','paired_loss_saving']].sum().to_string());print(pd.DataFrame(opportunity).groupby('formation').sum(numeric_only=True).to_string());print(pd.DataFrame(diagnostic).groupby(['model','population'])[['n','correct','regret_cents']].sum().to_string())
