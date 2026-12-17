import range04_model as R
import numpy as np,pandas as pd,json,hashlib
D=R.D;M=R.M;U=R.U;r=U.r;P=R.P
F={'formation':D/'menu','confirmation':D/'confirmation','cohort':D/'cohort/menu'}
rows=[];sub=[];formation=[]
# Independent request decoder with scalar semantics applied vectorwise. Separate from parent grade().
def replay(q,g,f,s,req):
 t=q['t'];tm=req<0;rt=np.where(tm,t[f]-req-1,t[np.maximum(req,0)]);assert np.all((rt>=t[f])&(rt-t[f]<=26500));e0=np.where(tm,np.searchsorted(t,rt,side='right'),req+1);v=[];k=[];late=[];end=[]
 for lat in [0,250,1000]:
  e=np.maximum(e0,np.searchsorted(t,rt+lat,side='left'));ee=e.clip(0,len(t)-1);cov=(e<len(t))&(g[ee]==g[f]);age=t[ee]-t[f];ok=cov&(age<30000);cash=np.where(s==0,q['b'][ee]-q['a'][f]-2,q['b'][f]-q['a'][ee]-2);v.append(cash);k.append(ok);late.append(cov&~ok);end.append(age)
 return tuple(np.stack(x,1) for x in [v,k,late,end])
for m in range(1,10):
 a=M.load(m);q=r.raw(m);g=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];n=len(a['s']);f=a['f'];rv,rk,rl,ra=replay(q,g,f,a['s'],a['rq']);np.testing.assert_array_equal(rv,a['ref']);np.testing.assert_array_equal(rk,a['rk']);blocks=a['ts']//1800000;ds=np.unique(blocks);first=blocks<=ds[max(0,int(len(ds)*.25)-1)];
 tests=[('formation','range03_cash'),('formation','ledger_economic_loss_preserve'),('cohort','cohort_ledger_loss_preserve'),('confirmation','confirm250_timer'),('confirmation','confirm750_timer')]
 for fam,name in tests:
  folder=F[fam];z=np.load(folder/f'decisions_{m}.npz');side=z[name+'_side'];req=z[name+'_request'];fill=z[name.split('_')[0].replace('confirm','')+'_f'] if fam=='confirmation' else f;z.close();valid=fill>=0;vv,kk,ll,age=replay(q,g,fill[valid],side[valid],req[valid]);v=np.zeros((n,3),'i4');k=np.zeros((n,3),'?');l=k.copy();ag=np.zeros((n,3),'i8');v[valid]=vv;k[valid]=kk;l[valid]=ll;ag[valid]=age
  score=pd.read_csv(folder/f'score_{m}.csv').query('model==@name').sort_values('lat');np.testing.assert_array_equal((v*k).sum(0),score.net);np.testing.assert_array_equal(k.sum(0),score.known);np.testing.assert_array_equal(l.sum(0),score.late)
  for j,lat in enumerate([0,250,1000]):
   pair=k[:,j]&rk[:,j];delta=v[:,j]-rv[:,j];loss=np.minimum(v[:,j],0)-np.minimum(rv[:,j],0);rows.append(dict(month=m,model=name,lat=lat,n=n,known=int(k[:,j].sum()),late=int(l[:,j].sum()),paired=int(delta[pair].sum(dtype='i8')),paired_loss_saving=int(loss[pair].sum(dtype='i8')),latest=int(ag[k[:,j],j].max(initial=0))))
   for label,mask in [('initial_quarter',first),('wider_three_quarters',~first)]:
    zz=pair&mask;sub.append(dict(month=m,model=name,lat=lat,population=label,paths=int(mask.sum()),paired=int(delta[zz].sum(dtype='i8')),paired_loss_saving=int(loss[zz].sum(dtype='i8')),known=int((k[:,j]&mask).sum()),net=int(v[k[:,j]&mask,j].sum(dtype='i8'))))
 for gg in range(4):
  mask=(a['g']==gg);k=mask&rk[:,0];v=rv[k,0];formation.append(dict(month=m,formation=gg,entries=int(mask.sum()),known=len(v),net=int(v.sum(dtype='i8')),winning=int(v[v>0].sum(dtype='i8')),losing=int(v[v<0].sum(dtype='i8')),wins=int((v>0).sum()),losses=int((v<0).sum())))
 print('verify',m,n*len(tests)*3,flush=True)
 pd.DataFrame(rows).to_csv(D/'verified_challengers.csv',index=False);pd.DataFrame(sub).to_csv(D/'chronological_subsets.csv',index=False);pd.DataFrame(formation).to_csv(D/'formation_economics.csv',index=False)
print(pd.DataFrame(sub).groupby(['model','population','lat'])[['paths','paired','paired_loss_saving']].sum().to_string());print(pd.DataFrame(formation).groupby('formation')[['entries','known','net','winning','losing','wins','losses']].sum().to_string())
