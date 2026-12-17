"""R43/R44 prequential asymmetric correction. Fit separate BUY->SELL and SELL->BUY
regressors. Intervention thresholds use the preceding month's archived prediction
made before its labels matured, rather than refitted in-sample scores.
"""
from research import *
import lightgbm as lgb
N=['R43_accuracy','R43_cash','R44_joint']
def choose(p,a,parent,base,kind):
 out=np.full(2,np.inf);valid=(a['valid']>0)&(a['t']+32000<a['dt'][-1]);
 for s in (0,1):
  i=np.flatnonzero(valid&(parent==s));v=a['y'][i,s];alt=a['y'][i,1-s];d=(alt>0).astype(int)-(v>0).astype(int);cash=alt-v;pred=p[i];levels=np.unique(np.r_[0.,np.quantile(pred,[.5,.65,.75,.85,.9,.95,.98,.99]),np.inf]);best=(0,0)
  for th in levels[levels>=0]:
   k=pred>th;w=int(d[k].sum());c=int(cash[k].sum(dtype='i8'));score=(w,c) if kind==0 else (c,w)
   if w>=0 and c>=0 and score>best:out[s]=th;best=score
 return out
def flip(base,p,th):return np.where(p>th[base],1-base,base).astype('i1')
def scorepack(a,b,base,z,coef,cov):
 x=scores(a,b,base,z,coef)[1].copy();x[:,:2]*=.8+.2*cov[:,None];return x

def run3(mode):
 rng=np.random.default_rng(4300+mode);X=[[],[]];Y=[[],[]];prev=None;rec=[];cal=[];qa=[];training=[]
 for m in range(1,10):
  a,b,base,z,lab,ct=load(m,mode);parent=b['side'].astype('i1');n=len(a);cont=np.memmap(T/f'm{m}.cont','f4','r').reshape(n,34);x=np.column_stack([z[:,1:1+(z.shape[1]-37)//2],cont]).astype('f4');p=np.zeros(n,'f4');cov=np.fromfile(T/f'm{m}.coverage','f4');f=np.load(O/f'coeff_{mode}_{m}.npz');coef=f['native'],f['actual'],f['perfect'];sc=scorepack(a,b,base,z,coef,cov)
  for s in (0,1):
   if not X[s]:continue
   xx=np.concatenate(X[s][-4:]);yy=np.concatenate(Y[s][-4:]);model=lgb.LGBMRegressor(n_estimators=36,num_leaves=12,max_depth=5,learning_rate=.085,min_child_samples=120,n_jobs=2,verbosity=-1,random_state=4300+s);model.fit(xx,yy);ix=np.flatnonzero(base==s);p[ix]=model.booster_.predict(x[ix]);model.booster_.save_model(str(O/f'correction_{mode}_{m}_{s}.txt'))
  arr={};th0=th1=np.full(2,np.inf);threshold=np.nan
  if prev is None:arr={k:parent.copy() for k in N}
  else:
   pa,pb,ps,pz,pp,pc,oldp=prev
   if m>2:th0=choose(oldp,pa,pp,ps,0);th1=choose(oldp,pa,pp,ps,1)
   s0=flip(base,p,th0);s1=flip(base,p,th1);arr['R43_accuracy']=np.where(parent>=0,s0,-1).astype('i1');arr['R43_cash']=np.where(parent>=0,s1,-1).astype('i1')
   pcs=scorepack(pa,pb,ps,pz,coef,pc);oldside=flip(ps,oldp,th0);threshold=calibrate(pa,oldside,pp,pcs,0,int((pp>=0).sum()));arr['R44_joint']=route(a,s0,parent,sc,threshold,0)
   if m in (2,5,9):
    cap=4000;aa=a[:cap].copy();aa['y'][aa['t']+32000>aa['dt'][-1]]=999999;assert np.array_equal(arr['R44_joint'][:cap],route(aa,s0[:cap],parent[:cap],sc[:cap],threshold,0));qa.append(dict(schedule=mode,month=m,model='R44_joint',prefix_comparisons=cap))
  for nm,o in arr.items():
   r=grade(a,o,lab);r.update(schedule=mode,month=m,model=nm,new=int(((o>=0)&(parent<0)).sum()),removed=int(((parent>=0)&(o<0)).sum()));rec.append(r)
  cal.append(dict(schedule=mode,month=m,accuracy_buy=th0[0],accuracy_sell=th0[1],cash_buy=th1[0],cash_sell=th1[1],admission=threshold))
  out={};
  for nm,o in arr.items():out[nm+'_chosen']=np.packbits(o>=0);out[nm+'_sell']=np.packbits(o==1)
  np.savez_compressed(O/f'corrected_decisions_{mode}_{m}.npz',n=n,**out)
  valid=(a['valid']>0)&(a['t']+32000<a['dt'][-1]);counts=[]
  for s in (0,1):
   i=np.flatnonzero(valid&(parent==s));i=np.sort(rng.choice(i,min(len(i),6000),replace=False));v=a['y'][i,s];alt=a['y'][i,1-s];y=.6*((alt>0).astype(int)-(v>0).astype(int))+.4*np.tanh((alt-v)/100.);X[s].append(x[i]);Y[s].append(y);counts.append(len(i))
  training.append(dict(schedule=mode,month=m,buy_rows=counts[0],sell_rows=counts[1]));prev=(a,b,base,z,parent,cov,p)
  pd.DataFrame(rec).to_csv(O/f'corrected_monthly_{mode}.csv',index=False);pd.DataFrame(cal).to_csv(O/f'corrected_calibration_{mode}.csv',index=False);pd.DataFrame(qa).to_csv(O/f'corrected_qa_{mode}.csv',index=False);pd.DataFrame(training).to_csv(O/f'corrected_training_{mode}.csv',index=False);print('correct',mode,m,th0,th1,flush=True)
if __name__=='__main__':run3(int(sys.argv[1]))
